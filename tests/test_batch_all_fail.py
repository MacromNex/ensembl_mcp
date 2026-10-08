#!/usr/bin/env python3
"""Regression test (offline) for all-items-failed batches (BUG-AK).

A batch where every item fails must raise (non-zero exit), not report success
(R17). Upstream is pointed at an unreachable local port, so no real network is
used and failures are deterministic.
"""

import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "examples"))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import use_case_2_sequence_retrieval as uc2      # noqa: E402
import use_case_6_batch_analysis as uc6          # noqa: E402
import sequence_retrieval as s2                  # noqa: E402

DEAD = "http://127.0.0.1:9"
REGIONS = ["chr17:1-2", "chr17:3-4"]


def _expect_raise(label, fn):
    try:
        fn()
    except RuntimeError as e:
        print(f"PASS {label} -> RuntimeError: {str(e)[:60]}")
        return
    raise AssertionError(f"{label}: expected RuntimeError for all-failed batch")


def test_uc2_all_fail_raises():
    client = uc2.EnsemblSequenceRetrieval()
    client.base_url = DEAD
    _expect_raise("uc2 batch_sequence_fetch", lambda: client.batch_sequence_fetch(REGIONS))


def test_uc6_all_fail_raises():
    client = uc6.EnsemblBatchAnalysis()
    client.base_url = DEAD
    _expect_raise("uc6 batch_sequence_fetch", lambda: client.batch_sequence_fetch(REGIONS))


def test_scripts_sequence_all_fail_raises():
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write("\n".join(REGIONS) + "\n")
        path = f.name
    cfg = dict(s2.DEFAULT_CONFIG, base_url=DEAD, timeout=2, request_delay=0)
    _expect_raise(
        "scripts/sequence_retrieval _batch_sequence_fetch",
        lambda: s2._batch_sequence_fetch(path, "homo_sapiens", "fasta", cfg),
    )


if __name__ == "__main__":
    test_uc2_all_fail_raises()
    test_uc6_all_fail_raises()
    test_scripts_sequence_all_fail_raises()
    print("All batch all-fail tests passed")
