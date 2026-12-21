# OpenAPI 3.1 validation scanner

This script scans an Apigee organization's API proxies and shared flows for
OpenAPI 3.1 and later specification issues using Apigee's `action=validate`
endpoint. It checks the latest revision and any currently deployed revisions
without creating or modifying revisions.

For details on Apigee's OpenAPI 3.1 validation behavior and error fields, see
[OpenAPI 3.1 validation][oas-validation-docs].

## Prerequisites

- Python 3 (standard library only, no third-party packages required)
- `gcloud` authenticated with access to the target Apigee organization, or an
  OAuth access token passed in the `APIGEE_TOKEN` environment variable

The caller needs permission to list and read API proxies, shared flows, and
deployments in the source organization, plus create permission on API proxies
and shared flows in the target validation organization (required by
`action=validate`, even though nothing is saved).

## Usage

Scan an organization on the default global host:

```bash
python3 scan_oas31.py YOUR_ORG
```

Scan an organization using a regional data residency endpoint (for example, US
data residency):

```bash
python3 scan_oas31.py YOUR_ORG --host us-apigee.googleapis.com
```

Validate bundles against a separate test organization:

```bash
python3 scan_oas31.py YOUR_ORG \
  --validate-org YOUR_TEST_ORG \
  --validate-host apigee.googleapis.com
```

Pass an OAuth access token directly instead of using `gcloud`:

```bash
APIGEE_TOKEN="YOUR_TOKEN" python3 scan_oas31.py YOUR_ORG
```

## Output and exit codes

The script skips revisions that have no OpenAPI resource files before
downloading bundles, and skips OpenAPI 3.0 and Swagger 2.0 files. For each
revision with OpenAPI 3.1+ validation findings, it prints the revision status,
total finding count, and each finding's severity, reason, file path, JSON
Pointer location, and message:

```text
FINDINGS apis/my-proxy rev 4 (deployed, latest): 1 total
    [ERROR] UNRESOLVED_REF file=openapi.yaml location=/paths/~1pets/get - Unresolved reference
Done. Checked 3 revision(s) with OpenAPI 3.1+ files; 1 had findings or errors.
```

Exit codes:

- `0`: All checked OpenAPI 3.1+ revisions passed without findings or errors.
- `1`: One or more revisions returned validation findings or API errors.

## Running unit tests

```bash
./pipeline.sh
```

## Disclaimer

This tool is provided as is and is not an official Google product. Test it
against a non-production organization before running it in production.

[oas-validation-docs]:
  https://cloud.google.com/apigee/docs/api-platform/develop/resource-files#oas-validation
