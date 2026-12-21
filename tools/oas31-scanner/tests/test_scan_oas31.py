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
"""Unit tests for scan_oas31.py."""

import io
import json
import os
import sys
import unittest
import zipfile
from unittest import mock

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

import scan_oas31  # pylint: disable=import-error,wrong-import-position


def make_bundle(files):
    """Build an in-memory zip archive mapping filenames to bytes."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return buf.getvalue()


class ScanOas31Tests(unittest.TestCase):
    """Tests for OpenAPI 3.1 detection, formatting, and scanning."""

    def test_normalize_host(self):
        """normalize_host strips https:// and trailing slashes."""
        self.assertEqual(
            scan_oas31.normalize_host("https://us-apigee.googleapis.com/"),
            "us-apigee.googleapis.com",
        )
        self.assertEqual(
            scan_oas31.normalize_host("apigee.googleapis.com"),
            "apigee.googleapis.com",
        )
        for invalid in (
            "",
            "http://apigee.googleapis.com",
            "apigee.googleapis.com/v1",
            "user@apigee.googleapis.com",
            "apigee.googleapis.com?x=1",
            "apigee.googleapis.com#frag",
            "apigee.googleapis.com extra",
        ):
            with self.assertRaises(ValueError):
                scan_oas31.normalize_host(invalid)

    def test_revision_has_oas(self):
        """revision_has_oas handles resources and resourceFiles shapes."""
        self.assertTrue(
            scan_oas31.revision_has_oas({"resources": ["oas://spec.yaml"]})
        )
        self.assertTrue(
            scan_oas31.revision_has_oas(
                {
                    "resourceFiles": {
                        "resourceFile": [
                            {"type": "oas", "name": "spec.yaml"}
                        ]
                    }
                }
            )
        )
        self.assertFalse(
            scan_oas31.revision_has_oas(
                {
                    "resources": ["jsc://policy.js"],
                    "resourceFiles": {
                        "resourceFile": [
                            {"type": "jsc", "name": "policy.js"}
                        ]
                    },
                }
            )
        )
        self.assertFalse(scan_oas31.revision_has_oas({}))

    def test_request_rejects_non_https(self):
        """request refuses non-HTTPS URLs."""
        with self.assertRaises(ValueError):
            scan_oas31.request("http://example.com/v1", "tok")

    def test_find_oas31_files(self):
        """find_oas31_files detects 3.1+ YAML/JSON specs and skips others."""
        bundle = make_bundle(
            {
                "apiproxy/resources/oas/valid31.yaml": (
                    b"\xef\xbb\xbfopenapi: 3.1.0\ninfo:\n  title: Pets\n"
                ),
                "apiproxy/resources/oas/spec32.json": (
                    b'{"openapi": "3.2.0", "info": {"title": "Next"}}'
                ),
                "apiproxy/resources/oas/old30.yaml": b"openapi: 3.0.3\n",
                "apiproxy/resources/oas/swagger20.json": b'{"swagger": "2.0"}',
                "apiproxy/resources/oas/notes.txt": b"openapi: 3.1.0\n",
                "apiproxy/other/spec.yaml": b"openapi: 3.1.0\n",
            }
        )
        found = scan_oas31.find_oas31_files(bundle)
        self.assertEqual(
            found,
            [
                "apiproxy/resources/oas/valid31.yaml",
                "apiproxy/resources/oas/spec32.json",
            ],
        )

    def test_format_findings(self):
        """format_findings extracts ErrorInfo metadata cleanly."""
        resp = {
            "resourceFileValidationErrors": [
                {
                    "message": "Unresolved reference",
                    "details": [
                        {
                            "@type": (
                                "type.googleapis.com/google.rpc.ErrorInfo"
                            ),
                            "reason": "UNRESOLVED_REF",
                            "metadata": {
                                "severity": "ERROR",
                                "file": "spec.yaml",
                                "location": "/paths/~1pets/get",
                            },
                        }
                    ],
                }
            ]
        }
        lines = scan_oas31.format_findings(resp)
        self.assertEqual(
            lines,
            [
                "    [ERROR] UNRESOLVED_REF file=spec.yaml "
                "location=/paths/~1pets/get - Unresolved reference"
            ],
        )

    def test_get_token_prefers_env(self):
        """get_token returns APIGEE_TOKEN without invoking gcloud."""
        with mock.patch.dict(os.environ, {"APIGEE_TOKEN": "  my-token  "}):
            self.assertEqual(scan_oas31.get_token(), "my-token")

    def test_scan_kind_checks_deployed_and_latest_only(self):
        """scan_kind validates 3.1 revisions and skips 3.0 and non-OAS ones."""
        bundle_31 = make_bundle(
            {"apiproxy/resources/oas/bad.yaml": b"openapi: 3.1.0\n"}
        )
        bundle_30 = make_bundle(
            {"apiproxy/resources/oas/ok.yaml": b"openapi: 3.0.1\n"}
        )
        calls = []

        def fake_request(url, _token, method="GET", data=None, **_kwargs):
            calls.append((method, url))
            if url.endswith("/apis?includeRevisions=true"):
                payload = {
                    "proxies": [
                        {
                            "name": "pets",
                            "latestRevisionId": "3",
                            "space": "team-a",
                        },
                        {"name": "no-oas", "latestRevisionId": "1"},
                    ]
                }
                return 200, json.dumps(payload).encode()
            if url.endswith("/deployments"):
                payload = {
                    "deployments": [{"apiProxy": "pets", "revision": "1"}]
                }
                return 200, json.dumps(payload).encode()
            if url.endswith("/apis/pets/revisions/1"):
                body = json.dumps({"resources": ["oas://bad.yaml"]}).encode()
                return 200, body
            if url.endswith("/apis/pets/revisions/3"):
                body = json.dumps({"resources": ["oas://ok.yaml"]}).encode()
                return 200, body
            if url.endswith("/apis/no-oas/revisions/1"):
                return 200, json.dumps({"resources": []}).encode()
            if url.endswith("/apis/pets/revisions/1?format=bundle"):
                return 200, bundle_31
            if url.endswith("/apis/pets/revisions/3?format=bundle"):
                return 200, bundle_30
            if method == "POST" and "action=validate" in url:
                self.assertEqual(data, bundle_31)
                self.assertIn("space=team-a", url)
                self.assertIn(
                    "treatResourceFileValidationErrorsAsWarnings=true", url
                )
                return (
                    200,
                    json.dumps(
                        {
                            "resourceFileValidationErrorCount": 1,
                            "resourceFileValidationErrors": [
                                {
                                    "message": "Invalid schema",
                                    "details": [
                                        {
                                            "@type": (
                                                "type.googleapis.com/"
                                                "google.rpc.ErrorInfo"
                                            ),
                                            "reason": "SCHEMA_ERROR",
                                            "metadata": {
                                                "severity": "ERROR",
                                                "file": "bad.yaml",
                                                "location": "/info",
                                            },
                                        }
                                    ],
                                }
                            ],
                        }
                    ).encode(),
                )
            raise AssertionError(f"Unexpected call: {method} {url}")

        config = scan_oas31.ScanConfig(
            org="my-org",
            host="apigee.googleapis.com",
            validate_org="my-org",
            validate_host="apigee.googleapis.com",
            token="tok",
        )
        with mock.patch.object(
            scan_oas31, "request", side_effect=fake_request
        ):
            checked, flagged = scan_oas31.scan_kind("apis", "proxies", config)

        self.assertEqual((checked, flagged), (1, 1))
        self.assertFalse(
            any("no-oas/revisions/1?format=bundle" in url for _, url in calls)
        )

    def test_validate_bundle_cross_org_omits_space(self):
        """Validating against a separate org omits space and uses oas-check."""
        config = scan_oas31.ScanConfig(
            org="prod-org",
            host="us-apigee.googleapis.com",
            validate_org="test-org",
            validate_host="apigee.googleapis.com",
            token="tok",
        )
        with mock.patch.object(
            scan_oas31, "request", return_value=(200, b"{}")
        ) as mock_req:
            scan_oas31.validate_bundle(
                "apis", "pets", "team-a", b"zip", config
            )
        called_url = mock_req.call_args[0][0]
        self.assertTrue(
            called_url.startswith(
                "https://apigee.googleapis.com/v1/organizations/test-org/apis?"
            )
        )
        self.assertIn("name=oas-check", called_url)
        self.assertNotIn("space=", called_url)

    def test_scan_revision_clean_oas31(self):
        """scan_revision returns (1, 0) for a clean OpenAPI 3.1+ revision."""
        bundle_31 = make_bundle(
            {"apiproxy/resources/oas/ok.yaml": b"openapi: 3.1.0\n"}
        )
        config = scan_oas31.ScanConfig(
            org="my-org",
            host="apigee.googleapis.com",
            validate_org="my-org",
            validate_host="apigee.googleapis.com",
            token="tok",
        )
        responses = [
            (200, json.dumps({"resources": ["oas://ok.yaml"]}).encode()),
            (200, bundle_31),
            (
                200,
                json.dumps({"resourceFileValidationErrorCount": 0}).encode(),
            ),
        ]
        with mock.patch.object(scan_oas31, "request", side_effect=responses):
            result = scan_oas31.scan_revision(
                "apis", {"name": "pets"}, "2", ({"2"}, "2"), config
            )
        self.assertEqual(result, (1, 0))

    def test_scan_revision_api_errors(self):
        """scan_revision flags metadata, download, and validate HTTP errors."""
        bundle_31 = make_bundle(
            {"apiproxy/resources/oas/bad.yaml": b"openapi: 3.1.0\n"}
        )
        config = scan_oas31.ScanConfig(
            org="my-org",
            host="apigee.googleapis.com",
            validate_org="my-org",
            validate_host="apigee.googleapis.com",
            token="tok",
        )
        oas_meta = json.dumps({"resources": ["oas://bad.yaml"]}).encode()

        with mock.patch.object(
            scan_oas31, "request", return_value=(500, b"metadata error")
        ):
            self.assertEqual(
                scan_oas31.scan_revision(
                    "apis", {"name": "pets"}, "1", (set(), "1"), config
                ),
                (0, 1),
            )

        with mock.patch.object(
            scan_oas31,
            "request",
            side_effect=[(200, oas_meta), (404, b"bundle missing")],
        ):
            self.assertEqual(
                scan_oas31.scan_revision(
                    "apis", {"name": "pets"}, "1", (set(), "1"), config
                ),
                (0, 1),
            )

        with mock.patch.object(
            scan_oas31,
            "request",
            side_effect=[
                (200, oas_meta),
                (200, bundle_31),
                (403, b"permission denied"),
            ],
        ):
            self.assertEqual(
                scan_oas31.scan_revision(
                    "apis", {"name": "pets"}, "1", (set(), "1"), config
                ),
                (1, 1),
            )

    def test_scan_kind_shared_flows(self):
        """scan_kind scans shared flows with ?sharedFlows=true."""
        sf_bundle = make_bundle(
            {
                "sharedflowbundle/resources/oas/common.yaml": (
                    b"openapi: 3.1.0\n"
                )
            }
        )
        calls = []

        def fake_request(url, _token, method="GET", data=None, **_kwargs):
            calls.append((method, url))
            if url.endswith("/sharedflows?includeRevisions=true"):
                payload = {
                    "sharedFlows": [
                        {"name": "common-oas", "latestRevisionId": "2"}
                    ]
                }
                return 200, json.dumps(payload).encode()
            if url.endswith("/deployments?sharedFlows=true"):
                payload = {
                    "deployments": [
                        {"apiProxy": "common-oas", "revision": "2"}
                    ]
                }
                return 200, json.dumps(payload).encode()
            if url.endswith("/sharedflows/common-oas/revisions/2"):
                meta = {
                    "resourceFiles": {
                        "resourceFile": [
                            {"type": "oas", "name": "common.yaml"}
                        ]
                    }
                }
                return 200, json.dumps(meta).encode()
            if url.endswith(
                "/sharedflows/common-oas/revisions/2?format=bundle"
            ):
                return 200, sf_bundle
            if method == "POST" and "/sharedflows?" in url:
                self.assertEqual(data, sf_bundle)
                self.assertIn("action=validate", url)
                return (
                    200,
                    json.dumps(
                        {"resourceFileValidationErrorCount": 0}
                    ).encode(),
                )
            raise AssertionError(f"Unexpected call: {method} {url}")

        config = scan_oas31.ScanConfig(
            org="my-org",
            host="apigee.googleapis.com",
            validate_org="my-org",
            validate_host="apigee.googleapis.com",
            token="tok",
        )
        with mock.patch.object(
            scan_oas31, "request", side_effect=fake_request
        ):
            checked, flagged = scan_oas31.scan_kind(
                "sharedflows", "sharedFlows", config
            )

        self.assertEqual((checked, flagged), (1, 0))
        self.assertTrue(
            any(
                url.endswith("/deployments?sharedFlows=true")
                for _, url in calls
            )
        )

    def test_scan_kind_deployments_error_falls_back_to_latest(self):
        """scan_kind still checks latest revisions if deployments fails."""
        bundle_31 = make_bundle(
            {"apiproxy/resources/oas/ok.yaml": b"openapi: 3.1.0\n"}
        )

        def fake_request(url, _token, method="GET", **_kwargs):
            if url.endswith("/apis?includeRevisions=true"):
                payload = {
                    "proxies": [{"name": "pets", "revision": ["1", "2"]}]
                }
                return 200, json.dumps(payload).encode()
            if url.endswith("/deployments"):
                return 500, b"backend error"
            if url.endswith("/apis/pets/revisions/2"):
                body = json.dumps({"resources": ["oas://ok.yaml"]}).encode()
                return 200, body
            if url.endswith("/apis/pets/revisions/2?format=bundle"):
                return 200, bundle_31
            if method == "POST" and "action=validate" in url:
                return (
                    200,
                    json.dumps(
                        {"resourceFileValidationErrorCount": 0}
                    ).encode(),
                )
            raise AssertionError(f"Unexpected call: {method} {url}")

        config = scan_oas31.ScanConfig(
            org="my-org",
            host="apigee.googleapis.com",
            validate_org="my-org",
            validate_host="apigee.googleapis.com",
            token="tok",
        )
        with mock.patch.object(
            scan_oas31, "request", side_effect=fake_request
        ):
            checked, flagged = scan_oas31.scan_kind("apis", "proxies", config)

        self.assertEqual((checked, flagged), (1, 0))

    def test_main_exit_codes(self):
        """main returns 0 when clean and 1 when findings exist."""
        with mock.patch.object(scan_oas31, "get_token", return_value="tok"):
            with mock.patch.object(
                scan_oas31, "scan_kind", side_effect=[(2, 0), (1, 0)]
            ):
                self.assertEqual(scan_oas31.main(["my-org"]), 0)

        with mock.patch.object(scan_oas31, "get_token", return_value="tok"):
            with mock.patch.object(
                scan_oas31, "scan_kind", side_effect=[(2, 1), (0, 0)]
            ):
                self.assertEqual(scan_oas31.main(["my-org"]), 1)


if __name__ == "__main__":
    unittest.main()
