# Copyright 2026 Google LLC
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

"""Offline unit tests for cloud-logging.sh and github-api.sh."""

import json
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

RUNNER_DIR = Path(__file__).resolve().parent.parent
CLOUD_LOGGING_SH = RUNNER_DIR / "cloud-logging.sh"
GITHUB_API_SH = RUNNER_DIR / "github-api.sh"


def _write_executable(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


class ReportingScriptsTest(unittest.TestCase):
    """Verify batched Cloud Logging and failure-first GitHub reporting."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.tmp = Path(self.tmpdir.name)
        self.bin_dir = self.tmp / "bin"
        self.bin_dir.mkdir()
        self.calls_log = self.tmp / "curl_calls.jsonl"

        _write_executable(
            self.bin_dir / "gcloud",
            """#!/bin/bash
if [ "$1" = "auth" ] && [ "$2" = "print-access-token" ]; then
  echo "fake-access-token"
  exit 0
fi
exit 1
""",
        )

        # Stub curl: records method, url, headers, and data to curl_calls.jsonl
        _write_executable(
            self.bin_dir / "curl",
            f"""#!/usr/bin/env python3
import json, os, sys

if os.environ.get("MOCK_CURL_FAIL") == "1":
    sys.stderr.write("curl: (22) The requested URL returned error: 500\\n")
    sys.exit(22)

args = sys.argv[1:]
method = "GET"
headers = []
data = None
url = None
i = 0
while i < len(args):
    a = args[i]
    if a in ("-f", "-s", "-S", "-fsS"):
        i += 1
    elif a in ("-X", "--request"):
        method = args[i + 1]
        i += 2
    elif a in ("-H", "--header"):
        headers.append(args[i + 1])
        i += 2
    elif a in ("-d", "--data", "--data-raw"):
        data = args[i + 1]
        i += 2
    elif a in ("-u", "--user"):
        i += 2
    elif a.startswith("-"):
        i += 1
    else:
        url = a
        i += 1

with open({str(self.calls_log)!r}, "a", encoding="utf-8") as f:
    f.write(json.dumps({{"method": method, "url": url, "headers": headers, "data": data}}) + "\\n")

if method == "GET" and url and "/issues?" in url:
    print(os.environ.get("MOCK_ISSUES_JSON", "[]"))
else:
    print("{{}}")
""",
        )

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def _base_env(self) -> dict:
        env = os.environ.copy()
        env["PATH"] = f"{self.bin_dir}:{env.get('PATH', '')}"
        return env

    def _read_curl_calls(self) -> list:
        if not self.calls_log.exists():
            return []
        return [
            json.loads(line)
            for line in self.calls_log.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    def _write_result(self, payload: dict) -> Path:
        path = self.tmp / "pipeline-result.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_cloud_logging_pass_batched_payload(self) -> None:
        result_file = self._write_result(
            {
                "overall_success": True,
                "wall_duration_s": 120,
                "sum_project_duration_s": 210,
                "concurrency": 2,
                "projects": [
                    {
                        "dir": "references/js-callout",
                        "wave": "wave2",
                        "status": "pass",
                        "exit_code": 0,
                        "duration_s": 110,
                        "reason": None,
                        "concurrent_siblings": ["labs/mock"],
                    },
                    {
                        "dir": "labs/docs-only",
                        "wave": "wave2",
                        "status": "na",
                        "exit_code": 0,
                        "duration_s": 0,
                        "reason": "no pipeline.sh",
                        "concurrent_siblings": [],
                    },
                ],
            }
        )
        env = self._base_env()
        env.update(
            {
                "PIPELINE_RESULT_JSON": str(result_file),
                "PROJECT_ID": "test-gcp-project",
                "BUILD_ID": "build-123",
                "RUN_TYPE": "nightly",
            }
        )
        proc = subprocess.run(
            ["bash", str(CLOUD_LOGGING_SH)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        calls = self._read_curl_calls()
        self.assertEqual(len(calls), 1)
        call = calls[0]
        self.assertEqual(call["method"], "POST")
        self.assertEqual(call["url"], "https://logging.googleapis.com/v2/entries:write")
        self.assertIn("Authorization: Bearer fake-access-token", call["headers"])

        body = json.loads(call["data"])
        self.assertEqual(body["logName"], "projects/test-gcp-project/logs/pipeline-results")
        self.assertEqual(body["resource"], {"type": "global"})
        self.assertEqual(len(body["entries"]), 3)

        p0 = body["entries"][0]
        self.assertEqual(p0["severity"], "INFO")
        self.assertEqual(
            p0["jsonPayload"],
            {
                "build": "build-123",
                "type": "nightly",
                "solution": "references/js-callout",
                "success": True,
                "duration": 110,
                "exit_code": 0,
                "status": "pass",
            },
        )
        self.assertEqual(body["entries"][1]["severity"], "INFO")

        total = body["entries"][2]
        self.assertEqual(total["severity"], "INFO")
        self.assertEqual(total["jsonPayload"]["solution"], "TOTAL PIPELINE")
        self.assertEqual(total["jsonPayload"]["wall_duration_s"], 120)
        self.assertEqual(total["jsonPayload"]["sum_project_duration_s"], 210)
        self.assertEqual(total["jsonPayload"]["concurrency"], 2)

    def test_cloud_logging_fail_and_timeout_severities(self) -> None:
        result_file = self._write_result(
            {
                "overall_success": False,
                "wall_duration_s": 1805,
                "sum_project_duration_s": 1900,
                "concurrency": 3,
                "projects": [
                    {
                        "dir": "references/cloud-run",
                        "wave": "wave2",
                        "status": "fail",
                        "exit_code": 1,
                        "duration_s": 100,
                        "reason": "exit 1",
                        "concurrent_siblings": ["tools/apigee-sackmesser"],
                    },
                    {
                        "dir": "tools/hybrid-quickstart",
                        "wave": "wave0",
                        "status": "timeout",
                        "exit_code": 124,
                        "duration_s": 1800,
                        "reason": "timeout",
                        "concurrent_siblings": ["references/cloud-run"],
                    },
                ],
            }
        )
        env = self._base_env()
        env.update(
            {
                "PIPELINE_RESULT_JSON": str(result_file),
                "PROJECT_ID": "test-gcp-project",
                "BUILD_ID": "build-456",
                "RUN_TYPE": "pr",
            }
        )
        proc = subprocess.run(
            ["bash", str(CLOUD_LOGGING_SH)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        body = json.loads(self._read_curl_calls()[0]["data"])
        self.assertEqual(body["entries"][0]["severity"], "ERROR")
        self.assertEqual(body["entries"][0]["jsonPayload"]["exit_code"], 1)
        self.assertEqual(body["entries"][0]["jsonPayload"]["status"], "fail")
        self.assertEqual(body["entries"][1]["severity"], "ERROR")
        self.assertEqual(body["entries"][1]["jsonPayload"]["exit_code"], 124)
        self.assertEqual(body["entries"][1]["jsonPayload"]["status"], "timeout")
        self.assertEqual(body["entries"][2]["severity"], "ERROR")
        self.assertFalse(body["entries"][2]["jsonPayload"]["success"])

    def test_cloud_logging_noop_pr_and_http_error(self) -> None:
        result_file = self._write_result(
            {
                "overall_success": True,
                "wall_duration_s": 0,
                "sum_project_duration_s": 0,
                "concurrency": 1,
                "projects": [],
            }
        )
        env = self._base_env()
        env.update(
            {
                "PIPELINE_RESULT_JSON": str(result_file),
                "PROJECT_ID": "test-gcp-project",
                "BUILD_ID": "build-noop",
                "RUN_TYPE": "pr",
            }
        )
        proc = subprocess.run(
            ["bash", str(CLOUD_LOGGING_SH)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        body = json.loads(self._read_curl_calls()[0]["data"])
        self.assertEqual(len(body["entries"]), 1)
        self.assertEqual(body["entries"][0]["jsonPayload"]["solution"], "TOTAL PIPELINE")

        env["MOCK_CURL_FAIL"] = "1"
        fail_proc = subprocess.run(
            ["bash", str(CLOUD_LOGGING_SH)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(fail_proc.returncode, 0)

    def test_github_api_pr_comment_pass_and_noop(self) -> None:
        result_file = self._write_result(
            {
                "overall_success": True,
                "wall_duration_s": 45,
                "sum_project_duration_s": 80,
                "concurrency": 2,
                "projects": [
                    {
                        "dir": "references/js-callout",
                        "wave": "wave2",
                        "status": "pass",
                        "exit_code": 0,
                        "duration_s": 45,
                        "reason": None,
                        "concurrent_siblings": [],
                    }
                ],
            }
        )
        env = self._base_env()
        env.update(
            {
                "PIPELINE_RESULT_JSON": str(result_file),
                "BUILD_ID": "b-1",
                "PROJECT_ID": "p-1",
                "PR_NUMBER": "42",
                "SHORT_SHA": "abc1234",
                "REPO_GH_ISSUE": "apigee/devrel",
                "GH_BOT_NAME": "apigee-devrel-bot",
                "GITHUB_TOKEN": "tok",
            }
        )
        proc = subprocess.run(
            ["bash", str(GITHUB_API_SH)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        calls = self._read_curl_calls()
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["url"], "https://api.github.com/repos/apigee/devrel/issues/42/comments")
        report = json.loads(calls[0]["data"])["body"]
        self.assertIn("**Total Wall Time:** 45s", report)
        self.assertIn("**Cumulative Project Time:** 1m 20s", report)
        self.assertNotIn("<details>", report)
        self.assertIn("references/js-callout", report)

        # No-op PR
        self._write_result(
            {
                "overall_success": True,
                "wall_duration_s": 0,
                "sum_project_duration_s": 0,
                "concurrency": 1,
                "projects": [],
            }
        )
        proc2 = subprocess.run(
            ["bash", str(GITHUB_API_SH)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc2.returncode, 0, proc2.stderr)
        report2 = json.loads(self._read_curl_calls()[1]["data"])["body"]
        self.assertIn("No sub-project changes detected", report2)

    def test_github_api_failures_pinned_details_collapse_and_issue_create(self) -> None:
        projects = [
            {
                "dir": f"references/proj-{i}",
                "wave": "wave2",
                "status": "pass",
                "exit_code": 0,
                "duration_s": 10 + i,
                "reason": None,
                "concurrent_siblings": [],
            }
            for i in range(10)
        ]
        projects.append(
            {
                "dir": "references/broken-proxy",
                "wave": "wave2",
                "status": "fail",
                "exit_code": 1,
                "duration_s": 55,
                "reason": "exit 1",
                "concurrent_siblings": ["references/proj-1", "tools/hybrid-quickstart"],
            }
        )
        projects.append(
            {
                "dir": "tools/slow-tool",
                "wave": "wave0",
                "status": "timeout",
                "exit_code": 124,
                "duration_s": 1800,
                "reason": "timeout",
                "concurrent_siblings": ["references/broken-proxy"],
            }
        )
        result_file = self._write_result(
            {
                "overall_success": False,
                "wall_duration_s": 1800,
                "sum_project_duration_s": 2000,
                "concurrency": 4,
                "projects": projects,
            }
        )
        env = self._base_env()
        env.update(
            {
                "PIPELINE_RESULT_JSON": str(result_file),
                "BUILD_ID": "b-nightly",
                "PROJECT_ID": "p-nightly",
                "PR_NUMBER": "",
                "CREATE_GH_ISSUE": "true",
                "SHORT_SHA": "deadbeef",
                "REPO_GH_ISSUE": "apigee/devrel",
                "GH_BOT_NAME": "apigee-devrel-bot",
                "GITHUB_TOKEN": "tok",
                "MOCK_ISSUES_JSON": "[]",
            }
        )
        proc = subprocess.run(
            ["bash", str(GITHUB_API_SH)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        calls = self._read_curl_calls()
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0]["method"], "GET")
        self.assertEqual(calls[1]["method"], "POST")
        # Verifies fix for "$REPO_API/issues$ISSUE_COMMENTS" -> "$REPO_API/issues"
        self.assertEqual(calls[1]["url"], "https://api.github.com/repos/apigee/devrel/issues")

        body = json.loads(calls[1]["data"])["body"]
        self.assertIn("#### Failures & Timeouts", body)
        self.assertIn("<details>", body)
        self.assertIn("<summary>Passing Projects (10)</summary>", body)
        self.assertIn("references/proj-1, tools/hybrid-quickstart", body)
        self.assertLess(body.index("references/broken-proxy"), body.index("<details>"))
        self.assertLess(body.index("tools/slow-tool"), body.index("<details>"))

    def test_github_api_existing_issue_head_n_1_and_fail_substring_safe(self) -> None:
        result_file = self._write_result(
            {
                "overall_success": False,
                "wall_duration_s": 90,
                "sum_project_duration_s": 90,
                "concurrency": 1,
                "projects": [
                    {
                        "dir": "references/broken",
                        "wave": "wave2",
                        "status": "fail",
                        "exit_code": 2,
                        "duration_s": 90,
                        "reason": "exit 2",
                        "concurrent_siblings": [],
                    }
                ],
            }
        )
        env = self._base_env()
        env.update(
            {
                "PIPELINE_RESULT_JSON": str(result_file),
                "BUILD_ID": "b-2",
                "PROJECT_ID": "p-2",
                "PR_NUMBER": "",
                "CREATE_GH_ISSUE": "true",
                "SHORT_SHA": "cafe000",
                "REPO_GH_ISSUE": "apigee/devrel",
                "GH_BOT_NAME": "apigee-devrel-bot",
                "GITHUB_TOKEN": "tok",
                "MOCK_ISSUES_JSON": json.dumps(
                    [
                        {
                            "title": "Nightly build failure",
                            "comments_url": "https://api.github.com/repos/apigee/devrel/issues/101/comments",
                        },
                        {
                            "title": "Nightly build failure",
                            "comments_url": "https://api.github.com/repos/apigee/devrel/issues/99/comments",
                        },
                    ]
                ),
            }
        )
        proc = subprocess.run(
            ["bash", str(GITHUB_API_SH)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        calls = self._read_curl_calls()
        self.assertEqual(len(calls), 2)
        self.assertEqual(
            calls[1]["url"],
            "https://api.github.com/repos/apigee/devrel/issues/101/comments",
        )

        # Passing nightly with "fail" in project name must NOT create an issue
        self._write_result(
            {
                "overall_success": True,
                "wall_duration_s": 30,
                "sum_project_duration_s": 30,
                "concurrency": 1,
                "projects": [
                    {
                        "dir": "references/failover-proxy",
                        "wave": "wave2",
                        "status": "pass",
                        "exit_code": 0,
                        "duration_s": 30,
                        "reason": None,
                        "concurrent_siblings": [],
                    }
                ],
            }
        )
        proc2 = subprocess.run(
            ["bash", str(GITHUB_API_SH)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc2.returncode, 0, proc2.stderr)
        self.assertEqual(len(self._read_curl_calls()), 2)
        self.assertIn("[INFO] No issue created", proc2.stdout)

    def test_github_api_duration_formatting(self) -> None:
        result_file = self._write_result(
            {
                "overall_success": False,
                "wall_duration_s": 3725,
                "sum_project_duration_s": 7455,
                "concurrency": 2,
                "projects": [
                    {
                        "dir": "references/zero-sec",
                        "wave": "wave2",
                        "status": "pass",
                        "exit_code": 0,
                        "duration_s": 0,
                        "reason": None,
                        "concurrent_siblings": [],
                    },
                    {
                        "dir": "references/sec-only",
                        "wave": "wave2",
                        "status": "pass",
                        "exit_code": 0,
                        "duration_s": 45,
                        "reason": None,
                        "concurrent_siblings": [],
                    },
                    {
                        "dir": "references/min-sec",
                        "wave": "wave2",
                        "status": "pass",
                        "exit_code": 0,
                        "duration_s": 125,
                        "reason": None,
                        "concurrent_siblings": [],
                    },
                    {
                        "dir": "references/hr-sec",
                        "wave": "wave2",
                        "status": "fail",
                        "exit_code": 1,
                        "duration_s": 3605,
                        "reason": "exit 1",
                        "concurrent_siblings": [],
                    },
                    {
                        "dir": "tools/hr-min-sec",
                        "wave": "wave0",
                        "status": "timeout",
                        "exit_code": 124,
                        "duration_s": 3725,
                        "reason": "timeout",
                        "concurrent_siblings": [],
                    },
                ],
            }
        )
        env = self._base_env()
        env.update(
            {
                "PIPELINE_RESULT_JSON": str(result_file),
                "BUILD_ID": "b-dur",
                "PROJECT_ID": "p-dur",
                "PR_NUMBER": "99",
                "SHORT_SHA": "abc1234",
                "REPO_GH_ISSUE": "apigee/devrel",
                "GH_BOT_NAME": "apigee-devrel-bot",
                "GITHUB_TOKEN": "tok",
            }
        )
        proc = subprocess.run(
            ["bash", str(GITHUB_API_SH)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(self._read_curl_calls()[0]["data"])["body"]
        # Header: 3725s = 1h 2m 5s, 7455s = 2h 4m 15s
        self.assertIn("**Total Wall Time:** 1h 2m 5s", report)
        self.assertIn("**Cumulative Project Time:** 2h 4m 15s", report)
        # Per-project rows
        self.assertIn("| references/zero-sec | ✅ pass | 0s |", report)
        self.assertIn("| references/sec-only | ✅ pass | 45s |", report)
        self.assertIn("| references/min-sec | ✅ pass | 2m 5s |", report)
        self.assertIn("| references/hr-sec | ❌ fail (exit 1) | 1h 5s |", report)
        self.assertIn("| tools/hr-min-sec | ⏱️ timeout (exit 124) | 1h 2m 5s |", report)


if __name__ == "__main__":
    unittest.main()
