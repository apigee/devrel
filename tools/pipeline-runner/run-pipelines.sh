#!/bin/bash

# Copyright 2020 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# Main Pipeline runner wrapper delegating execution to orchestrator.py

set -euo pipefail

DIRS="${1:-}"
DEVREL_ROOT="$PWD"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

export PATH="$PATH:$DEVREL_ROOT/tools/apigee-sackmesser/bin"

if [ -z "${APIGEE_USER:-}" ] && [ -z "${APIGEE_PASS:-}" ] && [ -z "${APIGEE_X_ORG:-}" ]; then
  echo "[WARN] NO CREDENTIALS - SKIPPING PIPELINES"
  exit 0
fi

if [ -n "${APIGEE_X_ORG:-}" ] && { [ -z "${APIGEE_USER:-}" ] || [ -z "${APIGEE_PASS:-}" ]; }; then
  echo "[WARN] APIGEE_X_ORG is set without APIGEE_USER/APIGEE_PASS - Apigee Edge steps may be skipped"
fi

if [ -f "$SCRIPT_DIR/orchestrator.py" ]; then
  ORCHESTRATOR_PY="$SCRIPT_DIR/orchestrator.py"
  MANIFEST_JSON="$SCRIPT_DIR/concurrency.json"
elif [ -f "$DEVREL_ROOT/tools/pipeline-runner/orchestrator.py" ]; then
  ORCHESTRATOR_PY="$DEVREL_ROOT/tools/pipeline-runner/orchestrator.py"
  MANIFEST_JSON="$DEVREL_ROOT/tools/pipeline-runner/concurrency.json"
else
  echo "[ERROR] orchestrator.py not found in $SCRIPT_DIR or $DEVREL_ROOT/tools/pipeline-runner" >&2
  exit 1
fi

CONCURRENCY="${PIPELINE_CONCURRENCY:-1}"
SYNC_TIMEOUT="${PROJECT_TIMEOUT:-1800}"

exec python3 "$ORCHESTRATOR_PY" \
  --dirs "$DIRS" \
  --concurrency "$CONCURRENCY" \
  --sync-timeout "$SYNC_TIMEOUT" \
  --manifest "$MANIFEST_JSON"
