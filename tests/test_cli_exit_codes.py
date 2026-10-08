#!/usr/bin/env python3
"""R17 exit-code contract tests (offline, deterministic).

Exit codes are a machine contract. These tests assert:

1. Every CLI script (`scripts/*.py`) exits non-zero on bad input
   (argparse-level rejection).
2. Every CLI script exits non-zero when the upstream API is unreachable
   (upstream pointed at 127.0.0.1:9 via --config; no real network used).
3. The integration aggregator (`tests/run_integration_tests.py`) exits
   non-zero when every step fails, instead of reporting success.

Run: ./env/bin/python tests/test_cli_exit_codes.py
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable

# (script, valid args for the unreachable-upstream case)
SCRIPTS = [
    ("scripts/gene_lookup.py", ["--gene", "BRCA1"]),
    ("scripts/sequence_retrieval.py", ["--region", "chr17:43044295-43125364"]),
    ("scripts/variant_annotation.py", ["--analyze", "rs2234693"]),
    ("scripts/batch_analysis.py", ["--gene-list", "BRCA1"]),
]

_failures = []


def _run(args, timeout=90):
    return subprocess.run(
        [PY, *args], cwd=str(ROOT), capture_output=True, text=True, timeout=timeout
    )


def _check(label, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{(' :: ' + detail) if detail else ''}")
    if not ok:
        _failures.append(label)


def test_bad_input_exit_nonzero():
    """No arguments -> argparse must fail (exit 2)."""
    print("[1] bad input (no args) -> exit != 0")
    for script, _ in SCRIPTS:
        r = _run([script])
        _check(f"{script} (no args)", r.returncode != 0, f"exit={r.returncode}")


def test_unreachable_upstream_exit_nonzero():
    """Upstream unreachable -> script must fail, never a fake success."""
    print("[2] unreachable upstream -> exit != 0")
    tmpdir = Path(tempfile.mkdtemp(prefix="ensembl_exit_"))
    cfg = tmpdir / "unreachable.json"
    cfg.write_text(json.dumps({
        "base_url": "http://127.0.0.1:9",
        "search_url": "http://127.0.0.1:9",
        "timeout": 3,
    }))
    for script, args in SCRIPTS:
        r = _run([script, *args, "--config", str(cfg)])
        _check(f"{script} (unreachable)", r.returncode != 0, f"exit={r.returncode}")


def test_aggregator_all_fail_exit_nonzero():
    """Aggregator with every step failing must exit non-zero (not report success)."""
    print("[3] aggregator, all steps fail -> exit != 0")
    sys.path.insert(0, str(ROOT / "tests"))
    import run_integration_tests as rit

    methods = (
        "test_server_startup", "test_gene_lookup", "test_sequence_retrieval",
        "test_variant_annotation", "test_batch_analysis", "test_job_management",
    )
    saved = {m: getattr(rit.MCPTestRunner, m) for m in methods}
    saved_save = rit.MCPTestRunner.save_results
    for m in methods:
        setattr(rit.MCPTestRunner, m, lambda self: False)
    rit.MCPTestRunner.save_results = lambda self, output_file=None: None
    try:
        try:
            rit.main()
            _check("aggregator main() nonzero on all-fail", False, "did not raise SystemExit")
        except SystemExit as e:
            _check("aggregator main() nonzero on all-fail", bool(e.code), f"exit={e.code}")
    finally:
        for m, fn in saved.items():
            setattr(rit.MCPTestRunner, m, fn)
        rit.MCPTestRunner.save_results = saved_save


if __name__ == "__main__":
    test_bad_input_exit_nonzero()
    test_unreachable_upstream_exit_nonzero()
    test_aggregator_all_fail_exit_nonzero()
    print()
    if _failures:
        print(f"❌ {len(_failures)} exit-code contract check(s) failed")
        sys.exit(1)
    print("✅ All exit-code contract checks passed")
