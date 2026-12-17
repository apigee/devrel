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
# GitHub issues (failed nightly) or comment (PR).

set -euo pipefail

PIPELINE_RESULT_JSON="${PIPELINE_RESULT_JSON:-./pipeline-result.json}"
BUILD_ID="${BUILD_ID:-}"
PROJECT_ID="${PROJECT_ID:-}"
PR_NUMBER="${PR_NUMBER:-}"
SHORT_SHA="${SHORT_SHA:-}"
REPO_GH_ISSUE="${REPO_GH_ISSUE:-apigee/devrel}"
CREATE_GH_ISSUE="${CREATE_GH_ISSUE:-false}"
GH_BOT_NAME="${GH_BOT_NAME:-apigee-devrel-bot}"
GITHUB_TOKEN="${GITHUB_TOKEN:-}"

if [ ! -f "$PIPELINE_RESULT_JSON" ]; then
  echo "[ERROR] Result file not found: $PIPELINE_RESULT_JSON" >&2
  exit 1
fi

REPORT_BODY=$(jq -r '
  def fail_badge:
    if .status == "timeout" then "⏱️ timeout"
    elif .status == "cancelled" then "🚫 cancelled"
    else "❌ " + .status
    end
    + (if .exit_code != null then " (exit " + (.exit_code | tostring) + ")" else "" end);

  def pass_badge:
    if .status == "na" then "⏭️ N/A"
    else "✅ pass"
    end;

  def siblings_str:
    if (.concurrent_siblings // []) | length == 0 then "none"
    else (.concurrent_siblings | join(", "))
    end;

  def fmt_dur:
    (. // 0 | floor) as $total |
    ($total / 3600 | floor) as $h |
    (($total % 3600) / 60 | floor) as $m |
    ($total % 60) as $s |
    [
      (if $h > 0 then ($h | tostring) + "h" else empty end),
      (if $m > 0 then ($m | tostring) + "m" else empty end),
      (($s | tostring) + "s")
    ] | join(" ");

  (.projects // []) as $projects |
  ($projects | length) as $total |
  ([$projects[] | select(.status != "pass" and .status != "na")]) as $failures |
  ([$projects[] | select(.status == "pass" or .status == "na")]) as $passes |

  "### Pipeline Report\n\n"
  + "**Total Wall Time:** " + ((.wall_duration_s // 0) | fmt_dur)
  + " | **Cumulative Project Time:** " + ((.sum_project_duration_s // 0) | fmt_dur)
  + " | **Concurrency:** " + ((.concurrency // 1) | tostring) + "\n"
  + (
    if $total == 0 then
      "\nNo sub-project changes detected (`TOTAL PIPELINE (no change)`: ✅ pass, 0s)."
    else
      (
        if ($failures | length) > 0 then
          "\n#### Failures & Timeouts\n\n"
          + "| Pipeline | Result | Duration | Concurrent Siblings |\n"
          + "|----------|--------|----------|---------------------|\n"
          + ($failures | map("| " + .dir + " | " + fail_badge + " | " + ((.duration_s // 0) | fmt_dur) + " | " + siblings_str + " |") | join("\n"))
          + "\n"
        else ""
        end
      )
      + (
        if ($passes | length) > 0 then
          (
            "| Pipeline | Result | Duration |\n"
            + "|----------|--------|----------|\n"
            + ($passes | map("| " + .dir + " | " + pass_badge + " | " + ((.duration_s // 0) | fmt_dur) + " |") | join("\n"))
          ) as $pass_table |
          if $total > 10 then
            "\n<details>\n<summary>Passing Projects (" + (($passes | length) | tostring) + ")</summary>\n\n"
            + $pass_table + "\n\n</details>"
          elif ($failures | length) > 0 then
            "\n#### Passing Projects\n\n" + $pass_table
          else
            "\n" + $pass_table
          end
        else ""
        end
      )
    end
  )
' "$PIPELINE_RESULT_JSON")

REPORT=$(cat <<EOF
$REPORT_BODY

[View details in Cloud Build (permission required)](https://console.cloud.google.com/cloud-build/builds/$BUILD_ID?project=$PROJECT_ID)

Commit version: $SHORT_SHA
EOF
)

REPO_API="https://api.github.com/repos/$REPO_GH_ISSUE"

createIssueComment() {
  local comments_url="$1"
  local report="$2"

  curl -fsS \
    -X POST \
    -u "$GH_BOT_NAME:$GITHUB_TOKEN" \
    -H "Accept: application/vnd.github.v3+json" \
    "$comments_url" \
    -d "$(jq -n --arg body "$report" '{body: $body}')"
}

previousIssueComments() {
  curl -fsS \
    -X GET \
    -u "$GH_BOT_NAME:$GITHUB_TOKEN" \
    -H "Accept: application/vnd.github.v3+json" \
    "$REPO_API/issues?state=open&creator=$GH_BOT_NAME" \
    | jq -r '.[] | select(.title == "Nightly build failure") | .comments_url' \
    | head -n 1
}

createIssue() {
  local title="$1"
  local report="$2"

  curl -fsS \
    -X POST \
    -u "$GH_BOT_NAME:$GITHUB_TOKEN" \
    -H "Accept: application/vnd.github.v3+json" \
    "$REPO_API/issues" \
    -d "$(jq -n --arg title "$title" --arg body "$report" '{title: $title, body: $body}')"
}

if [ -n "$PR_NUMBER" ]; then
  # Always comment on PR builds
  createIssueComment "$REPO_API/issues/$PR_NUMBER/comments" "$REPORT"
elif jq -e '.overall_success == false' "$PIPELINE_RESULT_JSON" >/dev/null && [ "$CREATE_GH_ISSUE" = "true" ]; then
  PREVIOUS_ISSUE_COMMENTS=$(previousIssueComments)
  if [ -n "$PREVIOUS_ISSUE_COMMENTS" ]; then
    # There is already an issue for a failing build
    createIssueComment "$PREVIOUS_ISSUE_COMMENTS" "$REPORT"
  else
    # Create a new issue
    createIssue "Nightly build failure" "$REPORT"
  fi
else
  echo "[INFO] No issue created"
  echo "$REPORT"
fi
