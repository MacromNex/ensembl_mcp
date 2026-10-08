#!/usr/bin/env python3
"""Regression test (offline) for cancel_job on orphaned jobs (BUG-W).

A job started by a previous process (e.g. before a server restart) is not in
the in-memory _running_jobs map, yet its metadata still says pending/running.
Previously get_job_status reported "running" while cancel_job answered
"not running" — a self-contradiction. cancel_job must now resolve it.
"""

import json
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from jobs.manager import JobManager  # noqa: E402


def _write(jobs_dir: Path, job_id: str, status: str):
    d = jobs_dir / job_id
    d.mkdir(parents=True, exist_ok=True)
    (d / "metadata.json").write_text(json.dumps({
        "job_id": job_id, "job_name": f"job_{job_id}", "script": "x.py", "args": {},
        "status": status, "submitted_at": "2026-01-01T00:00:00",
        "started_at": "2026-01-01T00:00:00", "completed_at": None, "error": None,
    }))


def test_orphaned_running_job_is_cancellable():
    with tempfile.TemporaryDirectory() as tmp:
        jm = JobManager(jobs_dir=Path(tmp))
        _write(Path(tmp), "orphan1", "running")
        assert jm.get_job_status("orphan1")["status"] == "running"
        out = jm.cancel_job("orphan1")
        assert out["status"] == "success", out
        assert jm.get_job_status("orphan1")["status"] == "cancelled"
        print("PASS orphaned running job -> cancelled")


def test_orphaned_pending_job_is_cancellable():
    with tempfile.TemporaryDirectory() as tmp:
        jm = JobManager(jobs_dir=Path(tmp))
        _write(Path(tmp), "orphan2", "pending")
        assert jm.cancel_job("orphan2")["status"] == "success"
        assert jm.get_job_status("orphan2")["status"] == "cancelled"
        print("PASS orphaned pending job -> cancelled")


def test_unknown_job_reports_not_found():
    with tempfile.TemporaryDirectory() as tmp:
        jm = JobManager(jobs_dir=Path(tmp))
        out = jm.cancel_job("nope")
        assert out["status"] == "error" and "not found" in out["error"], out
        print("PASS unknown job -> error not found")


def test_terminal_job_reports_not_running_with_status():
    with tempfile.TemporaryDirectory() as tmp:
        jm = JobManager(jobs_dir=Path(tmp))
        _write(Path(tmp), "done1", "completed")
        out = jm.cancel_job("done1")
        assert out["status"] == "error" and "not running" in out["error"], out
        assert "completed" in out["error"], out
        print("PASS terminal job -> error not running (status shown)")


if __name__ == "__main__":
    test_orphaned_running_job_is_cancellable()
    test_orphaned_pending_job_is_cancellable()
    test_unknown_job_reports_not_found()
    test_terminal_job_reports_not_running_with_status()
    print("All job cancel tests passed")
