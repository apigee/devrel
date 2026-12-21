#!/usr/bin/env python3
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
"""Unit tests for tools/pipeline-runner/orchestrator.py."""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest

RUNNER_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RUNNER_DIR))

import orchestrator  # noqa: E402


MANIFEST_PATH = RUNNER_DIR / "concurrency.json"


def _make_stub_pipeline(project_dir: Path, body: str) -> None:
    project_dir.mkdir(parents=True, exist_ok=True)
    script = project_dir / "pipeline.sh"
    script.write_text(f"#!/bin/bash\nset -euo pipefail\n{body}\n", encoding="utf-8")
    script.chmod(0o755)


class OrchestratorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.logs_dir = self.root / ".pipeline-logs"
        self.results_txt = self.root / "pipeline-result.txt"
        self.results_json = self.root / "pipeline-result.json"
        self.manifest = orchestrator.load_manifest(MANIFEST_PATH)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _run_orchestrator(
        self,
        dirs: str = "",
        concurrency: int = 1,
        sync_timeout: int = 10,
        async_timeout: int = 10,
    ) -> tuple[int, dict]:
        argv = [
            "--root",
            str(self.root),
            "--manifest",
            str(MANIFEST_PATH),
            "--dirs",
            dirs,
            "--concurrency",
            str(concurrency),
            "--sync-timeout",
            str(sync_timeout),
            "--async-timeout",
            str(async_timeout),
            "--logs-dir",
            str(self.logs_dir),
            "--results-txt",
            str(self.results_txt),
            "--results-json",
            str(self.results_json),
        ]
        rc = orchestrator.main(argv)
        data = json.loads(self.results_json.read_text(encoding="utf-8"))
        return rc, data

    def test_discovery_path_normalization_and_na(self) -> None:
        _make_stub_pipeline(self.root / "references" / "js-callout", "echo ok")
        _make_stub_pipeline(self.root / "labs" / "lab-one", "echo ok")
        (self.root / "tools" / "no-pipeline").mkdir(parents=True, exist_ok=True)

        # Default discovery (empty --dirs)
        rc, data = self._run_orchestrator(dirs="", concurrency=2)
        self.assertEqual(rc, 0)
        self.assertTrue(data["overall_success"])
        by_dir = {p["dir"]: p for p in data["projects"]}
        self.assertEqual(
            set(by_dir.keys()),
            {"references/js-callout", "labs/lab-one", "tools/no-pipeline"},
        )
        self.assertEqual(by_dir["tools/no-pipeline"]["status"], "na")

        txt = self.results_txt.read_text(encoding="utf-8")
        self.assertIn("[N/A] tools/no-pipeline;pass;0s", txt)
        self.assertIn("TOTAL PIPELINE;pass;", txt)

        # Explicit absolute + relative + trailing-slash normalization
        abs_js = str(self.root / "references" / "js-callout") + "/"
        rel_lab = "./labs/lab-one/"
        rc2, data2 = self._run_orchestrator(dirs=f"{abs_js},{rel_lab}", concurrency=1)
        self.assertEqual(rc2, 0)
        self.assertEqual(
            [p["dir"] for p in data2["projects"]],
            ["references/js-callout", "labs/lab-one"],
        )

    def test_wave_ordering_async_and_exclusive_barrier(self) -> None:
        events_file = self.root / "events.log"
        # Wave 0 sleeps 0.4s so it overlaps Wave 1 and Wave 2.
        _make_stub_pipeline(
            self.root / "tools" / "hybrid-quickstart",
            f'echo "w0_start $(date +%s.%N)" >> "{events_file}"\n'
            f'sleep 0.4\n'
            f'echo "w0_end $(date +%s.%N)" >> "{events_file}"',
        )
        # Wave 1 exclusive barrier sleeps 0.2s.
        _make_stub_pipeline(
            self.root / "tools" / "apigee-sackmesser",
            f'echo "w1_start $(date +%s.%N)" >> "{events_file}"\n'
            f'sleep 0.2\n'
            f'echo "w1_end $(date +%s.%N)" >> "{events_file}"',
        )
        # Wave 2 project.
        _make_stub_pipeline(
            self.root / "references" / "js-callout",
            f'echo "w2_start $(date +%s.%N)" >> "{events_file}"\n'
            f'echo "w2_end $(date +%s.%N)" >> "{events_file}"',
        )

        rc, data = self._run_orchestrator(dirs="ALL", concurrency=2)
        self.assertEqual(rc, 0)
        self.assertTrue(data["overall_success"])

        events = [
            line.split()[0]
            for line in events_file.read_text(encoding="utf-8").splitlines()
        ]
        # Wave 1 must finish before Wave 2 starts.
        self.assertLess(events.index("w1_end"), events.index("w2_start"))
        # Wave 0 must have started before Wave 2 ended (overlapping waves).
        self.assertLess(events.index("w0_start"), events.index("w2_end"))

        by_dir = {p["dir"]: p for p in data["projects"]}
        self.assertEqual(by_dir["tools/hybrid-quickstart"]["wave"], "wave0")
        self.assertEqual(by_dir["tools/apigee-sackmesser"]["wave"], "wave1")
        self.assertEqual(by_dir["references/js-callout"]["wave"], "wave2")

    def test_serial_group_mutual_exclusion_and_dispatch_order(self) -> None:
        trace_file = self.root / "serial_trace.log"
        # Two projects in common-sf, two in oidc-janedoe, plus one ungrouped.
        projects = [
            ("references/common-shared-flows", "common-sf"),
            ("references/dutch-healthcare", "common-sf"),
            ("references/identity-facade", "oidc-janedoe"),
            ("references/oidc-mock", "oidc-janedoe"),
            ("references/js-callout", "ungrouped"),
        ]
        for rel_dir, grp in projects:
            _make_stub_pipeline(
                self.root / rel_dir,
                f'echo "START {rel_dir} {grp}" >> "{trace_file}"\n'
                f'sleep 0.15\n'
                f'echo "END {rel_dir} {grp}" >> "{trace_file}"',
            )

        rc, data = self._run_orchestrator(dirs="ALL", concurrency=4)
        self.assertEqual(rc, 0)

        # Verify mutual exclusion within each serial group.
        active_by_group: dict[str, set[str]] = {}
        start_order: list[str] = []
        for line in trace_file.read_text(encoding="utf-8").splitlines():
            action, rel_dir, grp = line.split()
            if action == "START":
                start_order.append(rel_dir)
                if grp != "ungrouped":
                    active = active_by_group.setdefault(grp, set())
                    self.assertEqual(
                        len(active),
                        0,
                        f"Serial group {grp} had concurrent members: {active} and {rel_dir}",
                    )
                    active.add(rel_dir)
            else:
                if grp != "ungrouped":
                    active_by_group[grp].discard(rel_dir)

        # Serial-groups-first dispatch: common-sf & oidc-janedoe heads start before ungrouped.
        self.assertLess(
            start_order.index("references/common-shared-flows"),
            start_order.index("references/js-callout"),
        )
        self.assertLess(
            start_order.index("references/identity-facade"),
            start_order.index("references/js-callout"),
        )

        # Verify concurrent_siblings recorded overlap between common-sf and oidc-janedoe.
        by_dir = {p["dir"]: p for p in data["projects"]}
        self.assertTrue(
            len(by_dir["references/common-shared-flows"]["concurrent_siblings"]) >= 1
        )

    def test_worker_env_isolation_and_cleanup(self) -> None:
        seed_gcloud = self.root / "seed-gcloud"
        seed_gcloud.mkdir()
        (seed_gcloud / "properties").write_text("[core]\nproject = seed\n", encoding="utf-8")

        out_a = self.root / "env_a.txt"
        out_b = self.root / "env_b.txt"
        _make_stub_pipeline(
            self.root / "references" / "proj-a",
            f'printf "%s\\n%s\\n%s\\n" "$CLOUDSDK_CONFIG" "$TMPDIR" "$MAVEN_OPTS" > "{out_a}"\n'
            'echo "mutated-a" > "$CLOUDSDK_CONFIG/properties"\n'
            'sleep 0.1',
        )
        _make_stub_pipeline(
            self.root / "references" / "proj-b",
            f'printf "%s\\n%s\\n%s\\n" "$CLOUDSDK_CONFIG" "$TMPDIR" "$MAVEN_OPTS" > "{out_b}"\n'
            'sleep 0.1',
        )

        prev_cfg = os.environ.get("CLOUDSDK_CONFIG")
        os.environ["CLOUDSDK_CONFIG"] = str(seed_gcloud)
        try:
            rc, _ = self._run_orchestrator(dirs="ALL", concurrency=2)
        finally:
            if prev_cfg is None:
                os.environ.pop("CLOUDSDK_CONFIG", None)
            else:
                os.environ["CLOUDSDK_CONFIG"] = prev_cfg

        self.assertEqual(rc, 0)
        cfg_a, tmp_a, mvn_a = out_a.read_text(encoding="utf-8").splitlines()
        cfg_b, tmp_b, mvn_b = out_b.read_text(encoding="utf-8").splitlines()

        self.assertNotEqual(cfg_a, cfg_b)
        self.assertNotEqual(tmp_a, tmp_b)
        self.assertEqual(mvn_a, "-Xmx512m")
        self.assertEqual(mvn_b, "-Xmx512m")
        # Seed gcloud config must not be mutated.
        self.assertIn("project = seed", (seed_gcloud / "properties").read_text(encoding="utf-8"))
        # Temporary worker directories must be cleaned up.
        self.assertFalse(Path(cfg_a).exists())
        self.assertFalse(Path(tmp_a).exists())

    def test_timeout_killpg_and_log_timestamping(self) -> None:
        child_pid_file = self.root / "grandchild.pid"
        _make_stub_pipeline(
            self.root / "references" / "slow-proj",
            f'echo "starting slow job"\n'
            f'sleep 60 &\n'
            f'echo $! > "{child_pid_file}"\n'
            f'wait',
        )
        _make_stub_pipeline(
            self.root / "references" / "fail-proj",
            'echo "line one"\necho "line two" >&2\nexit 7',
        )

        rc, data = self._run_orchestrator(dirs="ALL", concurrency=2, sync_timeout=1)
        self.assertEqual(rc, 1)
        self.assertFalse(data["overall_success"])

        by_dir = {p["dir"]: p for p in data["projects"]}
        self.assertEqual(by_dir["references/slow-proj"]["status"], "timeout")
        self.assertEqual(by_dir["references/fail-proj"]["status"], "fail")
        self.assertEqual(by_dir["references/fail-proj"]["exit_code"], 7)

        # Verify grandchild process was terminated by killpg.
        grandchild_pid = int(child_pid_file.read_text(encoding="utf-8").strip())
        # Give OS a brief moment to reap.
        time.sleep(0.1)
        with self.assertRaises(ProcessLookupError):
            os.kill(grandchild_pid, 0)

        # Verify pipeline-result.txt maps timeout -> fail.
        txt = self.results_txt.read_text(encoding="utf-8")
        self.assertIn("references/slow-proj;fail;", txt)
        self.assertIn("references/fail-proj;fail;", txt)

        # Verify per-line HH:MM:SS timestamping in log file.
        fail_log = (self.logs_dir / "references__fail-proj.log").read_text(encoding="utf-8")
        lines = fail_log.splitlines()
        self.assertEqual(len(lines), 2)
        for line in lines:
            self.assertRegex(line, r"^\d{2}:\d{2}:\d{2} ")


if __name__ == "__main__":
    unittest.main()
