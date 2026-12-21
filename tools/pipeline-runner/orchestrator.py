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
"""Pipeline orchestrator for Apigee DevRel sub-project CI checks.

Executes sub-project pipeline.sh scripts across three waves:
- Wave 0 (t=0): Async dedicated-GCP projects in background threads.
- Wave 1 (Barrier): Exclusive shared-org projects sequentially.
- Wave 2 (Pool): Bounded parallel pool with serial-groups-first dispatch.

Uses Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import concurrent.futures
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import queue
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any


DISCOVERY_ROOTS = ("references", "labs", "tools")
FAILED_LOG_TAIL_LINES = 150
TERM_GRACE_SECONDS = 15


@dataclass
class ProjectSpec:
    """Normalized specification for a single sub-project."""

    rel_dir: str
    abs_dir: Path
    wave: str  # "wave0", "wave1", "wave2", or "na"
    serial_group: str | None = None
    has_pipeline: bool = True
    timeout_s: int = 1800


@dataclass
class ProjectResult:
    """Execution result for a single sub-project."""

    dir: str
    wave: str
    status: str  # "pass", "fail", "timeout", "cancelled", "na"
    exit_code: int
    duration_s: int
    reason: str | None = None
    concurrent_siblings: list[str] = field(default_factory=list)
    log_path: Path | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "dir": self.dir,
            "wave": self.wave,
            "status": self.status,
            "exit_code": self.exit_code,
            "duration_s": self.duration_s,
            "reason": self.reason,
            "concurrent_siblings": list(self.concurrent_siblings),
        }

    def to_txt_line(self) -> str:
        if self.status == "na":
            return f"[N/A] {self.dir};pass;0s"
        txt_status = "pass" if self.status == "pass" else "fail"
        return f"{self.dir};{txt_status};{self.duration_s}s"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    default_manifest = Path(__file__).resolve().parent / "concurrency.json"
    parser = argparse.ArgumentParser(
        description="Orchestrate Apigee DevRel sub-project pipelines."
    )
    parser.add_argument(
        "--dirs",
        default="",
        help="Comma-separated sub-project directories, or 'ALL'/empty to discover all.",
    )
    parser.add_argument(
        "--concurrency",
        type=int,
        default=None,
        help="Maximum concurrent Wave 2 workers (overrides manifest default).",
    )
    parser.add_argument(
        "--sync-timeout",
        type=int,
        default=None,
        help="Per-project timeout in seconds for Wave 1/2 projects.",
    )
    parser.add_argument(
        "--async-timeout",
        type=int,
        default=None,
        help="Per-project timeout in seconds for Wave 0 async projects.",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=default_manifest,
        help="Path to concurrency.json manifest.",
    )
    parser.add_argument(
        "--results-txt",
        type=Path,
        default=Path("pipeline-result.txt"),
        help="Path to write backward-compatible pipeline-result.txt.",
    )
    parser.add_argument(
        "--results-json",
        type=Path,
        default=Path("pipeline-result.json"),
        help="Path to write canonical pipeline-result.json.",
    )
    parser.add_argument(
        "--logs-dir",
        type=Path,
        default=Path(".pipeline-logs"),
        help="Directory for per-project timestamped logs and atomic results.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Repository root directory (defaults to current working directory).",
    )
    return parser.parse_args(argv)


def load_manifest(manifest_path: Path) -> dict[str, Any]:
    """Load concurrency.json manifest, returning defaults if missing."""
    if not manifest_path.is_file():
        return {
            "defaults": {
                "concurrency": 1,
                "sync_timeout_s": 1800,
                "async_timeout_s": 3600,
            },
            "async_projects": [],
            "exclusive_projects": [],
            "serial_groups": {},
        }
    with manifest_path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    return data


def normalize_project_dir(raw_dir: str, root: Path) -> str:
    """Normalize an absolute or relative path into a repo-relative POSIX path."""
    cleaned = raw_dir.strip()
    if not cleaned:
        return ""
    candidate = Path(cleaned)
    if candidate.is_absolute():
        resolved = candidate.resolve()
        try:
            rel = resolved.relative_to(root.resolve())
            return rel.as_posix()
        except ValueError:
            return os.path.relpath(resolved, root.resolve()).replace(os.sep, "/")
    resolved = (root / candidate).resolve()
    try:
        rel = resolved.relative_to(root.resolve())
        return rel.as_posix()
    except ValueError:
        norm = os.path.normpath(cleaned).replace(os.sep, "/")
        while norm.startswith("./"):
            norm = norm[2:]
        return norm.rstrip("/")


def discover_projects(root: Path) -> list[str]:
    """Discover sub-project directories under references/*, labs/*, tools/*."""
    discovered: list[str] = []
    for category in DISCOVERY_ROOTS:
        cat_dir = root / category
        if not cat_dir.is_dir():
            continue
        for entry in sorted(cat_dir.iterdir(), key=lambda p: p.name):
            if entry.is_dir():
                discovered.append(f"{category}/{entry.name}")
    return discovered


def resolve_target_dirs(dirs_arg: str, root: Path) -> list[str]:
    """Resolve target sub-project directories from CLI --dirs or discovery."""
    stripped = dirs_arg.strip()
    if not stripped or stripped.upper() == "ALL":
        return discover_projects(root)

    seen: set[str] = set()
    targets: list[str] = []
    for token in stripped.split(","):
        norm = normalize_project_dir(token, root)
        if norm and norm not in seen:
            seen.add(norm)
            targets.append(norm)
    return targets


def sanitize_project_name(rel_dir: str) -> str:
    """Convert repo-relative project path to a safe filename stem."""
    return rel_dir.replace("/", "__")


def atomic_write_text(path: Path, content: str) -> None:
    """Atomically write text content via temporary file + os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.tmp.{os.getpid()}.{threading.get_ident()}")
    with tmp_path.open("w", encoding="utf-8") as fh:
        fh.write(content)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp_path, path)


def atomic_write_json(path: Path, payload: Any) -> None:
    """Atomically write JSON payload via temporary file + os.replace."""
    atomic_write_text(path, json.dumps(payload, indent=2) + "\n")


class Orchestrator:
    """Coordinates wave-based execution, isolation, logging, and reporting."""

    def __init__(
        self,
        root: Path,
        manifest: dict[str, Any],
        concurrency: int,
        sync_timeout_s: int,
        async_timeout_s: int,
        logs_dir: Path,
        results_txt: Path,
        results_json: Path,
    ) -> None:
        self.root = root.resolve()
        self.manifest = manifest
        self.concurrency = max(1, concurrency)
        self.sync_timeout_s = max(1, sync_timeout_s)
        self.async_timeout_s = max(1, async_timeout_s)
        self.logs_dir = logs_dir
        self.results_txt = results_txt
        self.results_json = results_json

        self.async_set = set(manifest.get("async_projects", []))
        self.exclusive_set = set(manifest.get("exclusive_projects", []))
        self.project_to_group: dict[str, str] = {}
        for group_name, members in manifest.get("serial_groups", {}).items():
            for member in members:
                self.project_to_group[member] = group_name

        self._print_lock = threading.Lock()
        self._state_lock = threading.Lock()
        self._active_projects: set[str] = set()
        self._siblings_map: dict[str, set[str]] = {}
        self._active_pgids: set[int] = set()
        self._stop_event = threading.Event()
        self._results: dict[str, ProjectResult] = {}

    def _log_stdout(self, message: str) -> None:
        with self._print_lock:
            print(message, flush=True)

    def _classify_project(self, rel_dir: str) -> ProjectSpec:
        abs_dir = self.root / rel_dir
        pipeline_script = abs_dir / "pipeline.sh"
        has_pipeline = pipeline_script.is_file()
        if not has_pipeline:
            return ProjectSpec(
                rel_dir=rel_dir,
                abs_dir=abs_dir,
                wave="na",
                has_pipeline=False,
                timeout_s=0,
            )
        if rel_dir in self.async_set:
            return ProjectSpec(
                rel_dir=rel_dir,
                abs_dir=abs_dir,
                wave="wave0",
                has_pipeline=True,
                timeout_s=self.async_timeout_s,
            )
        if rel_dir in self.exclusive_set:
            return ProjectSpec(
                rel_dir=rel_dir,
                abs_dir=abs_dir,
                wave="wave1",
                has_pipeline=True,
                timeout_s=self.sync_timeout_s,
            )
        return ProjectSpec(
            rel_dir=rel_dir,
            abs_dir=abs_dir,
            wave="wave2",
            serial_group=self.project_to_group.get(rel_dir),
            has_pipeline=True,
            timeout_s=self.sync_timeout_s,
        )

    def _register_start(self, rel_dir: str) -> None:
        with self._state_lock:
            self._siblings_map[rel_dir] = set(self._active_projects)
            for sibling in self._active_projects:
                self._siblings_map.setdefault(sibling, set()).add(rel_dir)
            self._active_projects.add(rel_dir)

    def _register_finish(self, rel_dir: str) -> list[str]:
        with self._state_lock:
            self._active_projects.discard(rel_dir)
            return sorted(self._siblings_map.get(rel_dir, set()))

    def _seed_gcloud_config(self, target_dir: Path) -> None:
        """Seed isolated CLOUDSDK_CONFIG from parent config or /root/.config/gcloud."""
        candidates = []
        parent_cfg = os.environ.get("CLOUDSDK_CONFIG")
        if parent_cfg:
            candidates.append(Path(parent_cfg))
        candidates.append(Path("/root/.config/gcloud"))

        for src in candidates:
            try:
                if src.is_dir():
                    shutil.copytree(src, target_dir, dirs_exist_ok=True)
                    return
            except OSError:
                continue

    def _terminate_process_group(self, pgid: int) -> None:
        """Send SIGTERM, wait up to TERM_GRACE_SECONDS, then SIGKILL process group."""
        try:
            os.killpg(pgid, signal.SIGTERM)
        except ProcessLookupError:
            return
        except PermissionError:
            return

    def _run_project(self, spec: ProjectSpec, slot_id: str) -> ProjectResult:
        if self._stop_event.is_set():
            result = ProjectResult(
                dir=spec.rel_dir,
                wave=spec.wave,
                status="cancelled",
                exit_code=143,
                duration_s=0,
                reason="orchestrator_cancelled",
            )
            self._record_atomic_project_result(result)
            return result

        slug = sanitize_project_name(spec.rel_dir)
        log_path = self.logs_dir / f"{slug}.log"
        tmp_dir = Path(tempfile.mkdtemp(prefix=f"pipeline-tmp-{slot_id}-"))
        gcloud_dir = Path(tempfile.mkdtemp(prefix=f"pipeline-gcloud-{slot_id}-"))

        start_monotonic = time.monotonic()
        self._register_start(spec.rel_dir)
        self._log_stdout(f"[START] {spec.rel_dir} (wave={spec.wave}, slot={slot_id})")

        status = "fail"
        exit_code = 1
        reason: str | None = None
        proc: subprocess.Popen[bytes] | None = None
        pgid: int | None = None

        try:
            self._seed_gcloud_config(gcloud_dir)
            env = os.environ.copy()
            env["MAVEN_OPTS"] = "-Xmx512m"
            env["TMPDIR"] = str(tmp_dir)
            env["CLOUDSDK_CONFIG"] = str(gcloud_dir)

            proc = subprocess.Popen(
                ["./pipeline.sh"],
                cwd=str(spec.abs_dir),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            pgid = proc.pid
            with self._state_lock:
                self._active_pgids.add(pgid)

            # Stream output in a reader thread so timeout/cancellation is responsive.
            def _stream_logs() -> None:
                assert proc is not None and proc.stdout is not None
                with log_path.open("w", encoding="utf-8", errors="replace") as log_fh:
                    for raw_line in iter(proc.stdout.readline, b""):
                        decoded = raw_line.decode("utf-8", errors="replace")
                        ts = time.strftime("%H:%M:%S")
                        log_fh.write(f"{ts} {decoded}")
                        log_fh.flush()

            reader = threading.Thread(target=_stream_logs, daemon=True)
            reader.start()

            deadline = start_monotonic + spec.timeout_s
            timed_out = False
            cancelled = False

            while proc.poll() is None:
                if self._stop_event.is_set():
                    cancelled = True
                    break
                if time.monotonic() >= deadline:
                    timed_out = True
                    break
                time.sleep(0.1)

            if timed_out or cancelled:
                if pgid is not None:
                    self._terminate_process_group(pgid)
                try:
                    proc.wait(timeout=TERM_GRACE_SECONDS)
                except subprocess.TimeoutExpired:
                    if pgid is not None:
                        try:
                            os.killpg(pgid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                    proc.wait()

            reader.join(timeout=5)
            rc = proc.returncode if proc.returncode is not None else 1
            if rc < 0:
                norm_rc = 128 + abs(rc)
            else:
                norm_rc = rc

            if cancelled:
                status = "cancelled"
                exit_code = norm_rc if norm_rc != 0 else 143
                reason = "signal_cancelled"
            elif timed_out:
                status = "timeout"
                exit_code = 124
                reason = f"timeout_after_{spec.timeout_s}s"
            elif norm_rc == 0:
                status = "pass"
                exit_code = 0
                reason = None
            else:
                status = "fail"
                exit_code = norm_rc
                reason = f"exit_code_{norm_rc}"

        except Exception as exc:  # pragma: no cover - defensive fallback
            status = "fail"
            exit_code = 1
            reason = str(exc)
        finally:
            if proc is not None and proc.stdout is not None:
                try:
                    proc.stdout.close()
                except OSError:
                    pass
            if pgid is not None:
                with self._state_lock:
                    self._active_pgids.discard(pgid)
            shutil.rmtree(tmp_dir, ignore_errors=True)
            shutil.rmtree(gcloud_dir, ignore_errors=True)

        duration_s = int(round(max(0.0, time.monotonic() - start_monotonic)))
        siblings = self._register_finish(spec.rel_dir)

        if status == "pass":
            self._log_stdout(f"[PASS] {spec.rel_dir} ({duration_s}s)")
        elif status == "timeout":
            self._log_stdout(f"[TIMEOUT] {spec.rel_dir} ({duration_s}s, exit={exit_code})")
        else:
            self._log_stdout(f"[FAIL] {spec.rel_dir} ({duration_s}s, exit={exit_code})")

        result = ProjectResult(
            dir=spec.rel_dir,
            wave=spec.wave,
            status=status,
            exit_code=exit_code,
            duration_s=duration_s,
            reason=reason,
            concurrent_siblings=siblings,
            log_path=log_path,
        )
        self._record_atomic_project_result(result)
        return result

    def _record_atomic_project_result(self, result: ProjectResult) -> None:
        with self._state_lock:
            self._results[result.dir] = result
        slug = sanitize_project_name(result.dir)
        atomic_write_json(self.logs_dir / f"{slug}.result.json", result.to_dict())

    def _install_signal_handlers(self) -> tuple[Any, Any]:
        prev_term = signal.getsignal(signal.SIGTERM)
        prev_int = signal.getsignal(signal.SIGINT)

        def _handle_signal(signum: int, _frame: Any) -> None:
            self._stop_event.set()
            with self._state_lock:
                pgids = list(self._active_pgids)
            for pgid in pgids:
                self._terminate_process_group(pgid)

        if threading.current_thread() is threading.main_thread():
            signal.signal(signal.SIGTERM, _handle_signal)
            signal.signal(signal.SIGINT, _handle_signal)
        return prev_term, prev_int

    def _restore_signal_handlers(self, prev_term: Any, prev_int: Any) -> None:
        if threading.current_thread() is threading.main_thread():
            signal.signal(signal.SIGTERM, prev_term)
            signal.signal(signal.SIGINT, prev_int)

    def run(self, target_dirs: list[str]) -> dict[str, Any]:
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        total_start = time.monotonic()

        specs = [self._classify_project(d) for d in target_dirs]
        na_specs = [s for s in specs if not s.has_pipeline]
        wave0_specs = [s for s in specs if s.has_pipeline and s.wave == "wave0"]
        wave1_specs = [s for s in specs if s.has_pipeline and s.wave == "wave1"]
        wave2_specs = [s for s in specs if s.has_pipeline and s.wave == "wave2"]

        for spec in na_specs:
            self._log_stdout(f"[WARN] {spec.rel_dir}/pipeline.sh NOT FOUND")
            res = ProjectResult(
                dir=spec.rel_dir,
                wave="na",
                status="na",
                exit_code=0,
                duration_s=0,
                reason="pipeline.sh not found",
                concurrent_siblings=[],
            )
            self._record_atomic_project_result(res)

        prev_term, prev_int = self._install_signal_handlers()
        try:
            # Wave 0 (t=0): Start async dedicated-GCP projects immediately.
            wave0_executor: concurrent.futures.ThreadPoolExecutor | None = None
            wave0_futures: list[concurrent.futures.Future[ProjectResult]] = []
            if wave0_specs:
                wave0_executor = concurrent.futures.ThreadPoolExecutor(
                    max_workers=len(wave0_specs)
                )
                for idx, spec in enumerate(wave0_specs):
                    wave0_futures.append(
                        wave0_executor.submit(self._run_project, spec, f"w0-{idx}")
                    )

            # Wave 1: Exclusive barrier (sequential).
            for idx, spec in enumerate(wave1_specs):
                if self._stop_event.is_set():
                    break
                self._run_project(spec, f"w1-{idx}")

            # Wave 2: Bounded parallel pool, serial-groups-first dispatch.
            if wave2_specs and not self._stop_event.is_set():
                self._run_wave2(wave2_specs)

            # Join Wave 0.
            if wave0_executor is not None:
                for fut in concurrent.futures.as_completed(wave0_futures):
                    fut.result()
                wave0_executor.shutdown(wait=True)
        finally:
            self._restore_signal_handlers(prev_term, prev_int)

        wall_duration_s = int(round(max(0.0, time.monotonic() - total_start)))

        # Build deterministic ordered results list matching target_dirs order.
        ordered_results: list[ProjectResult] = []
        for d in target_dirs:
            if d in self._results:
                ordered_results.append(self._results[d])

        sum_project_duration_s = sum(r.duration_s for r in ordered_results)
        overall_success = (not self._stop_event.is_set()) and all(
            r.status in ("pass", "na") for r in ordered_results
        )

        payload: dict[str, Any] = {
            "overall_success": overall_success,
            "wall_duration_s": wall_duration_s,
            "sum_project_duration_s": sum_project_duration_s,
            "concurrency": self.concurrency,
            "projects": [r.to_dict() for r in ordered_results],
        }

        txt_lines = [r.to_txt_line() for r in ordered_results]
        txt_lines.append(f"TOTAL PIPELINE;pass;{wall_duration_s}s")
        atomic_write_json(self.results_json, payload)
        atomic_write_text(self.results_txt, "\n".join(txt_lines) + "\n")

        self._print_summary(ordered_results, wall_duration_s)
        return payload

    def _run_wave2(self, wave2_specs: list[ProjectSpec]) -> None:
        # Order serial-group projects first, then ungrouped projects.
        grouped = [s for s in wave2_specs if s.serial_group is not None]
        ungrouped = [s for s in wave2_specs if s.serial_group is None]
        pending: list[ProjectSpec] = grouped + ungrouped

        active_groups: set[str] = set()
        in_flight: dict[concurrent.futures.Future[ProjectResult], tuple[ProjectSpec, str]] = {}
        slot_queue: queue.Queue[str] = queue.Queue()
        for i in range(self.concurrency):
            slot_queue.put(f"w2-{i}")

        with concurrent.futures.ThreadPoolExecutor(max_workers=self.concurrency) as pool:
            while (pending and not self._stop_event.is_set()) or in_flight:
                # Dispatch eligible items while free slots exist.
                dispatched = True
                while (
                    dispatched
                    and len(in_flight) < self.concurrency
                    and pending
                    and not self._stop_event.is_set()
                ):
                    dispatched = False
                    for idx, spec in enumerate(pending):
                        grp = spec.serial_group
                        if grp is None or grp not in active_groups:
                            pending.pop(idx)
                            if grp is not None:
                                active_groups.add(grp)
                            slot_id = slot_queue.get_nowait()
                            fut = pool.submit(self._run_project, spec, slot_id)
                            in_flight[fut] = (spec, slot_id)
                            dispatched = True
                            break

                if not in_flight:
                    break

                done, _ = concurrent.futures.wait(
                    in_flight.keys(), return_when=concurrent.futures.FIRST_COMPLETED
                )
                for fut in done:
                    spec, slot_id = in_flight.pop(fut)
                    if spec.serial_group is not None:
                        active_groups.discard(spec.serial_group)
                    slot_queue.put(slot_id)
                    fut.result()

    def _print_summary(self, results: list[ProjectResult], wall_duration_s: int) -> None:
        print("\nFINAL RESULT", flush=True)
        for r in results:
            print(f"{r.dir:<45} {r.status:<10} {r.duration_s}s", flush=True)
        print(f"{'TOTAL PIPELINE':<45} {'pass':<10} {wall_duration_s}s\n", flush=True)

        for r in results:
            if r.status in ("fail", "timeout", "cancelled"):
                print(f"===== BEGIN FAILED LOG: {r.dir} =====", flush=True)
                if r.log_path and r.log_path.is_file():
                    with r.log_path.open("r", encoding="utf-8", errors="replace") as fh:
                        lines = fh.readlines()
                    tail = lines[-FAILED_LOG_TAIL_LINES:]
                    for line in tail:
                        sys.stdout.write(line)
                    if tail and not tail[-1].endswith("\n"):
                        sys.stdout.write("\n")
                else:
                    print(f"(no log file recorded; reason={r.reason})", flush=True)
                print(f"===== END FAILED LOG: {r.dir} =====", flush=True)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = args.root.resolve()
    manifest = load_manifest(args.manifest)
    defaults = manifest.get("defaults", {})

    concurrency = (
        args.concurrency
        if args.concurrency is not None
        else int(defaults.get("concurrency", 1))
    )
    sync_timeout_s = (
        args.sync_timeout
        if args.sync_timeout is not None
        else int(defaults.get("sync_timeout_s", 1800))
    )
    async_timeout_s = (
        args.async_timeout
        if args.async_timeout is not None
        else int(defaults.get("async_timeout_s", 3600))
    )

    target_dirs = resolve_target_dirs(args.dirs, root)
    orchestrator = Orchestrator(
        root=root,
        manifest=manifest,
        concurrency=concurrency,
        sync_timeout_s=sync_timeout_s,
        async_timeout_s=async_timeout_s,
        logs_dir=args.logs_dir,
        results_txt=args.results_txt,
        results_json=args.results_json,
    )
    result = orchestrator.run(target_dirs)
    return 0 if result["overall_success"] else 1


if __name__ == "__main__":
    sys.exit(main())
