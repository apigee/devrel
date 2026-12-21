#!/usr/bin/env python3
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Scan an Apigee org's API proxies and shared flows for OpenAPI 3.1+ issues.

Requires Python 3 and gcloud (or an APIGEE_TOKEN environment variable) with
access to the organization. Checks the latest revision and any currently
deployed revisions using action=validate, which does not create or modify any
revisions.
"""

import argparse
import io
import json
import os
import re
import shutil
import subprocess  # nosec B404
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from dataclasses import dataclass

OAS_31_RE = re.compile(
    rb'(?:^|[\n{,])\s*["\']?openapi["\']?\s*:\s*["\']?3\.([1-9]\d*)(?:\.\d+)?'
)


@dataclass(frozen=True)
class ScanConfig:
    """Configuration for scanning and validating an Apigee organization."""

    org: str
    host: str
    validate_org: str
    validate_host: str
    token: str

    @property
    def source_base_url(self):
        """Return the base API URL for reading bundles."""
        quoted = urllib.parse.quote(self.org, safe="")
        return f"https://{self.host}/v1/organizations/{quoted}"

    @property
    def validate_base_url(self):
        """Return the base API URL for running action=validate."""
        quoted = urllib.parse.quote(self.validate_org, safe="")
        return f"https://{self.validate_host}/v1/organizations/{quoted}"


def normalize_host(host):
    """Validate and normalize an Apigee API hostname."""
    cleaned = host.strip()
    if cleaned.startswith("https://"):
        cleaned = cleaned.replace("https://", "", 1)
    cleaned = cleaned.rstrip("/")
    if (
        not cleaned
        or "://" in cleaned
        or any(ch in cleaned for ch in ("/", "@", "?", "#"))
        or any(ch.isspace() for ch in cleaned)
    ):
        raise ValueError(f"Invalid Apigee API host: {host!r}")
    return cleaned


def get_token():
    """Return an OAuth bearer token from APIGEE_TOKEN or gcloud."""
    token = os.environ.get("APIGEE_TOKEN", "").strip()
    if token:
        return token
    gcloud_bin = shutil.which("gcloud")
    if not gcloud_bin:
        raise RuntimeError(
            "gcloud not found in PATH; install gcloud or set APIGEE_TOKEN."
        )
    out = subprocess.check_output(  # nosec B603
        [gcloud_bin, "auth", "print-access-token"], text=True
    )
    return out.strip()


def request(url, token, method="GET", data=None, content_type=None):
    """Send an HTTPS request to the Apigee API and return (status, body)."""
    if not url.startswith("https://"):
        raise ValueError(f"Refusing non-HTTPS URL: {url}")
    headers = {"Authorization": f"Bearer {token}"}
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(
        url, data=data, headers=headers, method=method
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:  # nosec B310
            return resp.status, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, err.read()


def get_json(url, token):
    """GET a JSON resource from the Apigee API."""
    status, body = request(url, token)
    if status != 200:
        detail = body.decode("utf-8", "replace")
        raise RuntimeError(f"GET {url} returned HTTP {status}: {detail}")
    return json.loads(body) if body else {}


def find_oas31_files(zip_bytes):
    """Return paths of OpenAPI 3.1+ files under resources/oas/ in a bundle."""
    found = []
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            lower = info.filename.lower()
            if "/resources/oas/" not in lower:
                continue
            if not lower.endswith((".yaml", ".yml", ".json")):
                continue
            content = archive.read(info.filename).lstrip(b"\xef\xbb\xbf")
            if OAS_31_RE.search(content):
                found.append(info.filename)
    return found


def format_findings(resp_json):
    """Format resourceFileValidationErrors entries for terminal output."""
    lines = []
    for entry in resp_json.get("resourceFileValidationErrors", []):
        msg = entry.get("message", "")
        reason = ""
        meta = {}
        for detail in entry.get("details", []):
            if detail.get("@type", "").endswith("google.rpc.ErrorInfo"):
                reason = detail.get("reason", "")
                meta = detail.get("metadata", {})
                break
        sev = meta.get("severity", "UNKNOWN")
        file_path = meta.get("file", "")
        loc = meta.get("location", "")
        parts = [f"[{sev}]"]
        if reason:
            parts.append(reason)
        if file_path:
            parts.append(f"file={file_path}")
        if loc:
            parts.append(f"location={loc}")
        if msg:
            parts.append(f"- {msg}")
        lines.append("    " + " ".join(parts))
    return lines


def list_deployed_revisions(kind, config):
    """Return a map of proxy or shared flow name to deployed revision IDs."""
    suffix = "?sharedFlows=true" if kind == "sharedflows" else ""
    dep_url = f"{config.source_base_url}/deployments{suffix}"
    dep_status, dep_body = request(dep_url, config.token)
    deployed = {}
    if dep_status == 200:
        payload = json.loads(dep_body) if dep_body else {}
        for dep in payload.get("deployments", []):
            name = dep.get("apiProxy", "")
            rev = str(dep.get("revision", ""))
            deployed.setdefault(name, set()).add(rev)
    else:
        print(
            f"WARN {kind}: could not list deployments (HTTP {dep_status}); "
            "checking latest revisions only"
        )
    return deployed


def select_revisions(item, deployed_revs):
    """Return (latest_rev, sorted_revs) to scan for an item."""
    revs = set(deployed_revs)
    latest = str(item.get("latestRevisionId") or "")
    if not latest and item.get("revision"):
        latest = str(max(item["revision"], key=int))
    if latest:
        revs.add(latest)
    revs.discard("")
    return latest, sorted(revs, key=int)


def revision_has_oas(meta):
    """Return True if revision metadata lists any OpenAPI resource file."""
    resources = meta.get("resources", [])
    rfiles = meta.get("resourceFiles", {}).get("resourceFile", [])
    return any(r.startswith("oas://") for r in resources) or any(
        rf.get("type") == "oas" for rf in rfiles
    )


def format_revision_tags(rev, deployed_revs, latest):
    """Return a human-readable label for whether a revision is deployed."""
    tags = []
    if rev in deployed_revs:
        tags.append("deployed")
    if rev == latest:
        tags.append("latest")
    return ", ".join(tags) or "checked"


def validate_bundle(kind, name, space, zip_bytes, config):
    """Call action=validate on a bundle and return (status, body)."""
    params = {
        "action": "validate",
        "name": name if config.validate_org == config.org else "oas-check",
        "treatResourceFileValidationErrorsAsWarnings": "true",
    }
    if config.validate_org == config.org and space:
        params["space"] = space
    query = urllib.parse.urlencode(params)
    vurl = f"{config.validate_base_url}/{kind}?{query}"
    return request(
        vurl,
        config.token,
        method="POST",
        data=zip_bytes,
        content_type="application/octet-stream",
    )


def scan_revision(kind, item, rev, rev_context, config):
    """Inspect and validate one revision; return (checked_delta, flagged)."""
    name = item.get("name", "")
    space = item.get("space", "")
    deployed_revs, latest = rev_context
    qname = urllib.parse.quote(name, safe="")
    rev_url = f"{config.source_base_url}/{kind}/{qname}/revisions/{rev}"

    mstatus, mbody = request(rev_url, config.token)
    if mstatus != 200:
        print(
            f"ERROR {kind}/{name} rev {rev}: metadata fetch failed "
            f"(HTTP {mstatus})"
        )
        return 0, 1
    meta = json.loads(mbody) if mbody else {}
    if not revision_has_oas(meta):
        return 0, 0

    status, zip_bytes = request(f"{rev_url}?format=bundle", config.token)
    if status != 200:
        print(
            f"ERROR {kind}/{name} rev {rev}: download failed (HTTP {status})"
        )
        return 0, 1

    if not find_oas31_files(zip_bytes):
        return 0, 0

    vstatus, vbody = validate_bundle(kind, name, space, zip_bytes, config)
    if vstatus != 200:
        print(
            f"ERROR {kind}/{name} rev {rev}: validate returned HTTP {vstatus}"
        )
        print(f"    {vbody.decode('utf-8', 'replace')[:1000]}")
        return 1, 1

    vjson = json.loads(vbody) if vbody else {}
    count = int(vjson.get("resourceFileValidationErrorCount", 0))
    findings = format_findings(vjson)
    if count > 0 or findings:
        tag = format_revision_tags(rev, deployed_revs, latest)
        print(f"FINDINGS {kind}/{name} rev {rev} ({tag}): {count} total")
        for line in findings:
            print(line)
        if count > len(findings):
            omitted = count - len(findings)
            print(f"    ... ({omitted} more not shown; API returns up to 100)")
        return 1, 1
    return 1, 0


def scan_kind(kind, list_key, config):
    """Scan all API proxies or shared flows in an organization."""
    list_url = f"{config.source_base_url}/{kind}?includeRevisions=true"
    items = get_json(list_url, config.token).get(list_key, [])
    deployed = list_deployed_revisions(kind, config)

    checked = 0
    flagged = 0
    for item in items:
        name = item.get("name", "")
        deployed_revs = deployed.get(name, set())
        latest, revs = select_revisions(item, deployed_revs)
        for rev in revs:
            c_delta, f_delta = scan_revision(
                kind, item, rev, (deployed_revs, latest), config
            )
            checked += c_delta
            flagged += f_delta
    return checked, flagged


def parse_args(argv=None):
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("org", help="Apigee organization ID to scan")
    parser.add_argument(
        "--host",
        default="apigee.googleapis.com",
        help=(
            "Apigee API host "
            "(for example, us-apigee.googleapis.com for US data residency)"
        ),
    )
    parser.add_argument(
        "--validate-org",
        default=None,
        help="Optional org to run action=validate against (defaults to org)",
    )
    parser.add_argument(
        "--validate-host",
        default=None,
        help="API host for --validate-org (defaults to --host)",
    )
    return parser.parse_args(argv)


def main(argv=None):
    """Run the OpenAPI 3.1 validation scan and return a process exit code."""
    args = parse_args(argv)
    host = normalize_host(args.host)
    validate_org = args.validate_org or args.org
    validate_host = normalize_host(args.validate_host or host)

    print(
        f"Scanning {args.org} ({host}), validating against "
        f"{validate_org} ({validate_host})..."
    )
    print(
        "Note: this tool calls Apigee's action=validate endpoint and does not "
        "create or modify any revisions."
    )
    config = ScanConfig(
        org=args.org,
        host=host,
        validate_org=validate_org,
        validate_host=validate_host,
        token=get_token(),
    )

    total_checked = 0
    total_flagged = 0
    for kind, list_key in [
        ("apis", "proxies"),
        ("sharedflows", "sharedFlows"),
    ]:
        checked, flagged = scan_kind(kind, list_key, config)
        total_checked += checked
        total_flagged += flagged

    print(
        f"Done. Checked {total_checked} revision(s) with OpenAPI 3.1+ files; "
        f"{total_flagged} had findings or errors."
    )
    return 1 if total_flagged else 0


if __name__ == "__main__":
    sys.exit(main())
