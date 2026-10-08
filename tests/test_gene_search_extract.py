#!/usr/bin/env python3
"""Regression test (offline) for MyGene `ensembl` field shapes (BUG-X).

MyGene returns the per-hit `ensembl` field as a string, a dict, a LIST of
dicts (multiple mappings), or None. The search path previously assumed a dict
and crashed with `'list' object has no attribute 'get'` (seen for
lookup_gene(search_term='INS', species='mus_musculus')).

This test stubs the HTTP session (no network) and asserts the search path
handles every shape.
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import gene_lookup as gl  # noqa: E402

PAYLOAD = {
    "hits": [
        {"symbol": "DICT", "ensembl": {"gene": "ENSG_DICT"}},
        {"symbol": "LIST", "ensembl": [{"gene": "ENSMUSG_LIST"}, {"gene": "ENSG_SECOND"}]},
        {"symbol": "NONE", "ensembl": None},
        {"symbol": "MISSING", "entrezgene": 3630},
        {"symbol": "STR", "ensembl": "ENSG_STR"},
    ]
}


class FakeResponse:
    def raise_for_status(self):
        return None

    def json(self):
        return PAYLOAD


class FakeSession:
    def get(self, url, params=None, timeout=None):
        return FakeResponse()


def test_search_handles_all_ensembl_shapes():
    out = gl._search_genes(FakeSession(), "INS", "mus_musculus", 25, gl.DEFAULT_CONFIG)
    by_symbol = {r["symbol"]: r for r in out["search_results"]}
    assert by_symbol["DICT"]["ensembl_gene_id"] == "ENSG_DICT", by_symbol["DICT"]
    assert by_symbol["LIST"]["ensembl_gene_id"] == "ENSMUSG_LIST", by_symbol["LIST"]
    assert by_symbol["STR"]["ensembl_gene_id"] == "ENSG_STR", by_symbol["STR"]
    assert by_symbol["NONE"]["ensembl_gene_id"] is None, by_symbol["NONE"]
    # falls back to entrezgene when no ensembl id
    assert by_symbol["MISSING"]["ensembl_gene_id"] is None
    assert by_symbol["MISSING"]["primary_id"] == 3630, by_symbol["MISSING"]
    print("PASS all ensembl shapes handled (dict/list/None/str)")


if __name__ == "__main__":
    test_search_handles_all_ensembl_shapes()
    print("All gene-search extraction tests passed")
