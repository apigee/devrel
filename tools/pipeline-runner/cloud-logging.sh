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

# Helper utility to publish the pipeline build results as
# batched log entries in Cloud Logging.

set -euo pipefail

PIPELINE_RESULT_JSON="${PIPELINE_RESULT_JSON:-./pipeline-result.json}"
BUILD_ID="${BUILD_ID:-}"
RUN_TYPE="${RUN_TYPE:-unknown}"
PROJECT_ID="${PROJECT_ID:-}"

if [ ! -f "$PIPELINE_RESULT_JSON" ]; then
  echo "[ERROR] Result file not found: $PIPELINE_RESULT_JSON" >&2
  exit 1
fi

if [ -z "$PROJECT_ID" ]; then
  echo "[ERROR] PROJECT_ID is required for Cloud Logging entries:write" >&2
  exit 1
fi

PAYLOAD=$(jq -c \
  --arg build "$BUILD_ID" \
  --arg run_type "$RUN_TYPE" \
  --arg log_name "projects/$PROJECT_ID/logs/pipeline-results" \
  '
  {
    logName: $log_name,
    resource: {
      type: "global"
    },
    entries: (
      [
        .projects[]? | {
          severity: (if (.status == "pass" or .status == "na") then "INFO" else "ERROR" end),
          jsonPayload: {
            build: $build,
            type: $run_type,
            solution: .dir,
            success: (.status == "pass" or .status == "na"),
            duration: (.duration_s // 0),
            exit_code: .exit_code,
            status: .status
          }
        }
      ] + [
        {
          severity: (if .overall_success then "INFO" else "ERROR" end),
          jsonPayload: {
            build: $build,
            type: $run_type,
            solution: "TOTAL PIPELINE",
            success: .overall_success,
            duration: (.wall_duration_s // 0),
            exit_code: (if .overall_success then 0 else 1 end),
            status: (if .overall_success then "pass" else "fail" end),
            wall_duration_s: (.wall_duration_s // 0),
            sum_project_duration_s: (.sum_project_duration_s // 0),
            concurrency: (.concurrency // 1)
          }
        }
      ]
    )
  }
  ' "$PIPELINE_RESULT_JSON")

ACCESS_TOKEN=$(gcloud auth print-access-token)

curl -fsS -X POST \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d "$PAYLOAD" \
  "https://logging.googleapis.com/v2/entries:write" > /dev/null
