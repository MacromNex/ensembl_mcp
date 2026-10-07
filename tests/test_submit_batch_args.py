#!/usr/bin/env python3
"""Regression test: submit_batch_analysis must map gene_list -> --gene-list.

BUG-S: submit_batch_analysis(gene_list="BRCA1,BRCA2") previously emitted
`--genes BRCA1,BRCA2`, which batch_analysis.py rejects because `--genes`
expects an existing FILE (error: `--genes file not found: BRCA1,BRCA2`).
It must emit `--gene-list BRCA1,BRCA2` instead.
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

import server  # noqa: E402


def _call(tool, **kwargs):
    """Call an MCP tool whether it is a plain function or a FunctionTool."""
    fn = getattr(tool, "fn", tool)
    return fn(**kwargs)


class Capture:
    """Stub replacing job_manager.submit_job to capture the built args."""

    def __init__(self):
        self.captured = None

    def submit_job(self, script_path, args, job_name=None):
        self.captured = {"script_path": script_path, "args": args, "job_name": job_name}
        return {"status": "success", "job_id": "TESTJOB"}


def test_gene_list_maps_to_gene_list_flag():
    cap = Capture()
    orig = server.job_manager
    server.job_manager = cap
    try:
        out = _call(server.submit_batch_analysis, gene_list="BRCA1,BRCA2,TP53", comprehensive=True)
    finally:
        server.job_manager = orig

    assert out.get("status") == "success", out
    args = cap.captured["args"]
    assert "gene-list" in args, f"expected 'gene-list' key, got keys={list(args)}"
    assert args["gene-list"] == "BRCA1,BRCA2,TP53"
    assert "genes" not in args, f"must not emit 'genes' for a comma list: {args}"
    print("PASS: gene_list -> --gene-list")


def test_genes_file_still_maps_to_genes_flag():
    cap = Capture()
    orig = server.job_manager
    server.job_manager = cap
    try:
        _call(server.submit_batch_analysis, genes="examples/data/sample_genes.txt")
    finally:
        server.job_manager = orig
    args = cap.captured["args"]
    assert "genes" in args and "gene-list" not in args, args
    print("PASS: genes file -> --genes")


if __name__ == "__main__":
    test_gene_list_maps_to_gene_list_flag()
    test_genes_file_still_maps_to_genes_flag()
    print("All submit_batch_analysis arg-mapping tests passed")
