---
name: devrel-pipeline
description: >-
  Explains the Apigee DevRel CI/CD pipeline architecture, Cloud Build setup,
  nightly and PR triggers, execution logic, and Apigee SaaS/GCP run targets.
  Use when debugging pipeline failures, modifying pipeline-runner or sub-project
  pipeline.sh scripts, configuring Cloud Build triggers, or running DevRel
  pipelines locally or on GCP.
---

# Apigee DevRel Pipeline Guide

Each sub-project under `references/*`, `labs/*`, and `tools/*` is required to
provide a `pipeline.sh` script that deploys, tests, and cleans up its assets. The central
orchestrator lives in [tools/pipeline-runner](../../../tools/pipeline-runner) and
runs on Google Cloud Build (separate from GitHub Actions static checks in
[.github/workflows/devrel-static-checks.yml](../../../.github/workflows/devrel-static-checks.yml)).

## Triggers: Nightly vs. Pull Requests

The same Cloud Build definition
([cloudbuild.yaml](../../../tools/pipeline-runner/cloudbuild.yaml)) powers both
triggers, differentiated by substitutions:

### 1. Nightly Trigger

- Runs on a scheduled Cloud Build trigger with `_CI_PROJECT=all`,
  `_CLEAN_ORG=true`, `_CREATE_GH_ISSUE=true`, and `_RUN_TYPE=nightly`.
- Executes `pipeline.sh` for **every** sub-project in `references/*`, `labs/*`,
  and `tools/*`.
- On any failure, [github-api.sh](../../../tools/pipeline-runner/github-api.sh)
  opens a GitHub issue titled `Nightly build failure` (or appends a comment if
  one is already open).

### 2. Pull Request Trigger

- Runs on PRs with `_PR_NUMBER` set by Cloud Build.
- In Step #0, [list-repo-changes.sh](../../../tools/pipeline-runner/list-repo-changes.sh)
  diffs against `origin/main` (excluding `*.md` files) and runs only the changed
  sub-projects under `labs/`, `references/`, or `tools/`.
- PR authors can override the test scope using checkboxes in
  [PULL_REQUEST_TEMPLATE.md](../../../.github/PULL_REQUEST_TEMPLATE.md):
  - `[x] PR requires full pipeline run` → runs all sub-projects.
  - `[x] Test following projects (comma separated list): ...` → runs only the
    specified comma-separated sub-project paths.
- Docs-only or zero-project PRs write `.pipeline-skip` before the turnstile
  check, skip Steps #1–#4, post the PR comment in Step #5, and exit `0` in
  under 1 minute without mutating either Apigee org.
- Always posts a failure-first Markdown summary table as a PR comment via
  [github-api.sh](../../../tools/pipeline-runner/github-api.sh).

## Cloud Build Pipeline Logic

[cloudbuild.yaml](../../../tools/pipeline-runner/cloudbuild.yaml) (tagged with
`tags: ['devrel-pipeline-run']`, no top-level `images:`) executes 7 sequential
steps on an `E2_HIGHCPU_8` worker (`timeout: 9000s` / 150 min). Steps #1–#4
check `.pipeline-skip` so no-op PRs pass through in seconds:

1. **Step #0 — PR Change Detection, Turnstile & Rebuild Marker**
   (`gcr.io/cloud-builders/gcloud`, `secretEnv: ['GITHUB_TOKEN']`):
   - When `_PR_NUMBER` is set, runs
     [list-repo-changes.sh](../../../tools/pipeline-runner/list-repo-changes.sh),
     fetches the PR body from `api.github.com` with `GITHUB_TOKEN` (failing fast
     on HTTP errors), parses checkboxes via Python 3 stdlib `json`, validates
     explicit paths against `^(references|labs|tools)/[a-zA-Z0-9_-]+$`, and
     writes `ALL` or comma-separated paths to `.pipeline-targets.txt`. If empty,
     writes `.pipeline-skip`, `TOTAL PIPELINE (no change);pass;0` to
     `pipeline-result.txt`, and a matching `pipeline-result.json`
     (`overall_success: true`), then exits `0` **before** checking the turnstile.
   - For org-mutating runs, checks
     `gcloud builds list --ongoing --filter="tags:devrel-pipeline-run AND id!=$BUILD_ID"`
     (tag-filtered so nested `gcloud builds submit` calls inside sub-projects do
     not collide), breaking simultaneous-start ties by `createTime` (older build
     wins) and logging blocking build IDs before aborting.
   - Writes `.pipeline-rebuild-image` if `_RUN_TYPE=nightly`,
     `_REBUILD_IMAGE=true`, or `git diff --name-only origin/main` modifies
     `tools/pipeline-runner/Dockerfile`.
2. **Step #1 — Gated Pipeline Runner Image Build**
   (`gcr.io/kaniko-project/executor:debug`, `entrypoint: '/busybox/sh'`):
   - Exits `0` immediately if `.pipeline-skip` exists or `.pipeline-rebuild-image`
     is absent.
   - Otherwise runs Kaniko (`--context=./tools/pipeline-runner`, `--cache=true`,
     `--cache-ttl=48h`) to build
     [Dockerfile](../../../tools/pipeline-runner/Dockerfile) (`alpine:3.21` +
     `google/cloud-sdk:alpine` with `alpha` and `beta` components, `python3`,
     pinned `apigeecli`, Docker CLI, Maven, Node/npm, Go, Chromium/Puppeteer,
     `apigeelint`, `claat`, and runner scripts copied to `/usr/bin/`).
   - Pushes `:latest` to Artifact Registry
     (`${_REGISTRY_LOCATION}-docker.pkg.dev/$PROJECT_ID/devrel/devrel-pipeline:latest`)
     only when `_RUN_TYPE=nightly` or (`_REBUILD_IMAGE=true` and `_PR_NUMBER` is
     empty). On PRs that modify `Dockerfile`, runs with `--no-push` to validate
     the build without overwriting `:latest`.
3. **Step #2 — Cleanup Org**: Exits `0` immediately if `.pipeline-skip` exists
   or `_CLEAN_ORG!=true`. Runs `sackmesser clean all` concurrently against both
   `_APIGEE_X_ORG` (`--googleapi`) and `_APIGEE_ORG` (`--apigeeapi`), waiting on
   both PIDs and failing if either exits non-zero. Uses the `O(Envs)` deployment
   lookup optimization in
   [clean.sh](../../../tools/apigee-sackmesser/cmd/clean/clean.sh).
4. **Step #3 — Run Pipeline**: Exits `0` immediately if `.pipeline-skip`
   exists. Reads `.pipeline-targets.txt` and invokes
   `./tools/pipeline-runner/run-pipelines.sh` directly from the checked-out
   workspace (so PRs modifying runner scripts take effect without an image
   rebuild), wrapped in `timeout -k 30 "$max_duration"` (`max_duration=8100s`),
   forwarding `PIPELINE_CONCURRENCY=$_PIPELINE_CONCURRENCY` and
   `PROJECT_TIMEOUT=$_PROJECT_TIMEOUT`.
   - [run-pipelines.sh](../../../tools/pipeline-runner/run-pipelines.sh) adds
     `tools/apigee-sackmesser/bin` to `PATH` and delegates to
     [orchestrator.py](../../../tools/pipeline-runner/orchestrator.py) and
     [concurrency.json](../../../tools/pipeline-runner/concurrency.json) across
     three waves:
     - **Wave 0 (`t=0`)**: Launches targeted `async_projects`
       (`tools/hybrid-quickstart`, `tools/apigee-x-trial-provision`) in
       background threads.
     - **Wave 1 (Exclusive Barrier)**: Runs targeted `exclusive_projects`
       (`tools/apigee-sackmesser`) sequentially on the clean org before Wave 2
       begins.
     - **Wave 2 (Bounded Worker Pool)**: Dispatches `serial_groups` projects
       first (at most one active project per group: `common-sf`, `oidc-janedoe`,
       `cloudrun-sa`), followed by ungrouped projects, across up to
       `PIPELINE_CONCURRENCY` workers. Each worker receives isolated
       `CLOUDSDK_CONFIG`, `TMPDIR`, `MAVEN_OPTS="-Xmx512m"`, its own process
       group (`start_new_session=True` with `killpg` on timeout/cancellation),
       and per-line `HH:MM:SS` log capture in
       `.pipeline-logs/<sanitized-project>.log`.
   - After Wave 0 and Wave 2 join, prints bounded failure tails (last 150
     lines) inside per-project banners and atomically writes
     `pipeline-result.json` (canonical contract) plus backward-compatible
     `pipeline-result.txt` (mapping `timeout` and `cancelled` to `fail`).
5. **Step #4 — Write pipeline results to cloud logging**: Exits `0` immediately
   if `.pipeline-skip` exists. Receives `PROJECT_ID=$PROJECT_ID`;
   [cloud-logging.sh](../../../tools/pipeline-runner/cloud-logging.sh) reads
   `./pipeline-result.json` and sends a single batched
   `POST https://logging.googleapis.com/v2/entries:write` request
   (`resource: {"type": "global"}`) to
   `projects/$PROJECT_ID/logs/pipeline-results` (`INFO` on pass, `ERROR` on
   fail/timeout/cancelled), preserving `build`, `type`, `solution`, `success`,
   and `duration` while adding `exit_code`, `status`, and (`TOTAL PIPELINE`)
   `wall_duration_s`, `sum_project_duration_s`, and `concurrency`.
6. **Step #5 — Create GH Comment or Issue**:
   [github-api.sh](../../../tools/pipeline-runner/github-api.sh) reads
   `./pipeline-result.json` and posts a failure-first Markdown report (pinning
   failed/timed-out rows at the top with `concurrent_siblings`, collapsing
   passing rows in `<details>` when total rows > 10, and showing Total Wall
   Time and Cumulative Project Time) to the PR or to the
   `Nightly build failure` issue.
7. **Step #6 — Explicitly Fail**: Runs
   `jq -e '.overall_success == true' ./pipeline-result.json` so Cloud Build
   exits non-zero whenever any sub-project failed, timed out, or was cancelled.

## Apigee SaaS & GCP Run Targets

Sub-project `pipeline.sh` scripts receive environment variables mapped from
Cloud Build substitutions and Secret Manager secrets:

| Run Target | API / Auth | Environment Variables | Notes |
| :--- | :--- | :--- | :--- |
| **Apigee Edge (Classic SaaS)** | Apigee Management API (`--apigeeapi`, `api.enterprise.apigee.com`) with Basic Auth | `APIGEE_ORG`, `APIGEE_ENV`, `APIGEE_USER`, `APIGEE_PASS` | `APIGEE_USER` and `APIGEE_PASS` are injected from Secret Manager (`devrel_apigee_user`, `devrel_apigee_pass`). |
| **Apigee X (Google Cloud SaaS)** | Google Apigee API (`--googleapi`, `apigee.googleapis.com`) with OAuth2 Bearer token | `APIGEE_X_ORG`, `APIGEE_X_ENV`, `APIGEE_X_HOSTNAME` | Authenticated via the Cloud Build service account (`gcloud auth print-access-token` / `gcloud config config-helper`), which holds Apigee Admin on `APIGEE_X_ORG`. |
| **Apigee X Eval/Trial Provisioning** | GCP Compute + Apigee APIs via `gcloud` | `X_TRIAL_GCP_PROJECT` | Dedicated GCP project for the async `tools/apigee-x-trial-provision` pipeline. |
| **Apigee hybrid Provisioning** | GCP + Cloud Build via `gcloud` | `HYBRID_GCP_PROJECT` | Dedicated GCP project for the async `tools/hybrid-quickstart` pipeline. |

## Setup & How to Run

### 1. One-Time GCP Project Setup

Run [gcp-setup.sh](../../../tools/pipeline-runner/gcp-setup.sh) in the target
Cloud Build project to enable `cloudbuild.googleapis.com` and
`secretmanager.googleapis.com`, create the three secrets (`devrel_apigee_user`,
`devrel_apigee_pass`, `devrel_github_token`), and grant
`roles/secretmanager.secretAccessor` to the Cloud Build service account:

```sh
export PROJECT_ID="your-ci-project"
export GITHUB_TOKEN="..."
export APIGEE_USER="user@example.com"
export APIGEE_PASS="..."
./tools/pipeline-runner/gcp-setup.sh
```

> **Bootstrap Note (Brand-New GCP Projects):** Because PR runs skip Kaniko
> unless `Dockerfile` changed, a brand-new GCP project where
> `${_REGISTRY_LOCATION}-docker.pkg.dev/$PROJECT_ID/devrel/devrel-pipeline:latest`
> has never been pushed will fail to pull `:latest` in Step #2. Run one initial
> build with `_REBUILD_IMAGE=true` (and `_PR_NUMBER` empty) to seed `:latest`:
>
> ```sh
> gcloud builds submit . \
>   --config=tools/pipeline-runner/cloudbuild.yaml \
>   --substitutions=_REBUILD_IMAGE=true,_CLEAN_ORG=false,_CI_PROJECT=references/js-callout,...
> ```

### 2. Run on Cloud Build (Ad-Hoc)

Submit a single sub-project (or `all`) from the repo root:

```sh
gcloud builds submit . \
  --config=tools/pipeline-runner/cloudbuild.yaml \
  --substitutions=_CLEAN_ORG=false,_CI_PROJECT=references/js-callout,_APIGEE_ORG=...,_APIGEE_ENV=...,_APIGEE_X_ORG=...,_APIGEE_X_ENV=...,_APIGEE_X_HOSTNAME=...
```

Additive Cloud Build substitutions supported by
[cloudbuild.yaml](../../../tools/pipeline-runner/cloudbuild.yaml):

| Substitution | Default | Purpose |
| :--- | :--- | :--- |
| `_PIPELINE_CONCURRENCY` | `'1'` | Wave 2 parallel worker count (`1` for serial rollout/rollback; target `3`–`4` on nightly/PR triggers). |
| `_REBUILD_IMAGE` | `'false'` | Set to `'true'` to force Kaniko to rebuild and push `:latest` (when `_PR_NUMBER` is empty). |
| `_PROJECT_TIMEOUT` | `'1800'` | Per-project timeout in seconds for synchronous sub-projects (async Wave 0 projects use `3600`s). |

### 3. Run Locally with Docker

As documented in [PIPELINES.md](../../../PIPELINES.md), mount the repository,
your local `gcloud` config (for Apigee X), and the Docker socket (for
Docker-in-Docker sub-projects):

```sh
docker run \
  -v "$(pwd):/home" \
  -e APIGEE_USER -e APIGEE_PASS -e APIGEE_ORG -e APIGEE_ENV \
  -e APIGEE_X_ORG -e APIGEE_X_ENV -e APIGEE_X_HOSTNAME \
  -v ~/.config:/root/.config \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -it ghcr.io/apigee/devrel-pipeline-runner:latest \
  run-pipelines.sh references/js-callout
```

To test changes to `tools/pipeline-runner/Dockerfile` locally, build and run
your own image:

```sh
docker build -t devrel-pipeline-runner:local ./tools/pipeline-runner
```

## Debugging Checklist

- **Isolated per-project logs (`.pipeline-logs/`) & `pipeline-result.json`**:
  [orchestrator.py](../../../tools/pipeline-runner/orchestrator.py) streams each
  sub-project's per-line `HH:MM:SS` timestamped output to
  `.pipeline-logs/<sanitized-project>.log` and prints the last 150 lines of any
  failed or timed-out project inside `===== BEGIN/END FAILED LOG: <dir> =====`
  banners. Inspect `pipeline-result.json` for exact `wave`, `status` (`pass`,
  `fail`, `timeout`, `cancelled`, `na`), `exit_code`, and `duration_s`.
- **Cross-project collisions (`concurrent_siblings`)**: When a failure occurs
  with `_PIPELINE_CONCURRENCY > 1`, check `concurrent_siblings` in the GitHub
  report or `pipeline-result.json` to identify which projects ran
  simultaneously. Classify colliding projects in
  [concurrency.json](../../../tools/pipeline-runner/concurrency.json)
  (`serial_groups` or `exclusive_projects`) and/or fix resource naming per
  [PIPELINES.md](../../../PIPELINES.md). To roll back to serial execution without
  a code change, set `_PIPELINE_CONCURRENCY=1` on the Cloud Build trigger.
- **Memory pressure (`exit_code == 137`) & API throttling (`429` / `409`)**:
  During concurrency ramps (`1 -> 2 -> 3 -> 4`), monitor `exit_code` in the
  `pipeline-results` Cloud Logging log:
  - `exit_code == 137` indicates container OOM on `E2_HIGHCPU_8` (8 GB RAM;
    `MAVEN_OPTS="-Xmx512m"` is exported per worker). Upgrade `machineType` in
    [cloudbuild.yaml](../../../tools/pipeline-runner/cloudbuild.yaml) to
    `E2_HIGHCPU_32` if OOMs occur.
  - HTTP `429` (e.g., Edge `login.apigee.com/oauth/token` or Management API
    throttling) or `409` indicates API contention — lower
    `_PIPELINE_CONCURRENCY`.
- **Cloud Build `context deadline exceeded` or project timeouts**: Check whether
  an async Wave 0 project (`tools/apigee-x-trial-provision` or
  `tools/hybrid-quickstart`) hung or hit the `3600`s async timeout, whether a
  sync project hit `_PROJECT_TIMEOUT` (`1800`s), and confirm `max_duration`
  (`8100s`) leaves enough margin below `timeout: 9000s` for Steps #0–#2 and
  #4–#6.
- **No credentials warning**: `run-pipelines.sh` exits `0` immediately with
  `[WARN] NO CREDENTIALS - SKIPPING PIPELINES` if `APIGEE_USER`, `APIGEE_PASS`,
  and `APIGEE_X_ORG` are all empty (or warns that Edge steps may be skipped if
  `APIGEE_X_ORG` is set without `APIGEE_USER`/`APIGEE_PASS`).
- **Sackmesser deploy failures on Apigee X**: Check
  [pom-hybrid.xml](../../../tools/apigee-sackmesser/cmd/deploy/pom-hybrid.xml)
  phase ordering (`verify` for pre-deploy configs + bundle deploy, `install` for
  API products/developers/apps/flowhooks).
- **Interactive `gcloud` prompt errors**: Ensure required `gcloud` components
  (`alpha`, `beta`) are pre-installed in
  [Dockerfile](../../../tools/pipeline-runner/Dockerfile) and commands pass
  `--quiet`.
