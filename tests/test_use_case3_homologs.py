#!/usr/bin/env python3
"""Regression test (offline) for unknown-gene handling in use_case_3 (BUG-AI).

Ensembl answers `/homology/id/:species/:id` with 200 and `{"data": []}` for an
unknown gene id. use_case_3 previously treated that as "0 homologies" and exited
0. It must now raise (bad input -> non-zero).
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "examples"))

import use_case_3_comparative_genomics as uc3  # noqa: E402


class FakeResponse:
    status_code = 200

    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, payload):
        self._payload = payload

    def get(self, url, params=None, **kwargs):
        return FakeResponse(self._payload)


def _client_with(payload):
    client = uc3.EnsemblComparativeGenomics()
    client.session = FakeSession(payload)
    return client


def test_unknown_gene_raises():
    client = _client_with({"data": []})
    try:
        client.get_homologs("NOPE", "homo_sapiens", homolog_type="orthologues")
    except ValueError as e:
        assert "not found" in str(e), e
        print("PASS unknown gene -> ValueError:", str(e))
        return
    raise AssertionError("expected ValueError for unknown gene")


def test_known_gene_returns_homologies():
    payload = {"data": [{"id": "ENSG00000012048", "homologies": [
        {"type": "ortholog_one2one", "target": {"id": "ENSPTRG1", "species": "pan_troglodytes"}},
    ]}]}
    client = _client_with(payload)
    out = client.get_homologs("ENSG00000012048", "homo_sapiens", homolog_type="orthologues")
    assert len(out["homologies"]) == 1, out
    assert out["homologies"][0]["target_species"] == "pan_troglodytes"
    print("PASS known gene -> 1 homology")


def test_known_gene_with_zero_homologies_is_ok():
    payload = {"data": [{"id": "ENSG00000012048", "homologies": []}]}
    client = _client_with(payload)
    out = client.get_homologs("ENSG00000012048", "homo_sapiens", homolog_type="orthologues")
    assert out["homologies"] == [], out
    print("PASS known gene with no homologs -> empty (not an error)")


def test_compare_species_unknown_gene_raises():
    client = _client_with({"data": []})
    try:
        client.compare_species_orthologs("NOPE", target_species_list=["mus_musculus", "rattus_norvegicus"])
    except ValueError as e:
        assert "not found" in str(e), e
        print("PASS compare_species unknown gene -> ValueError")
        return
    raise AssertionError("compare_species_orthologs silently succeeded for unknown gene")


if __name__ == "__main__":
    test_unknown_gene_raises()
    test_known_gene_returns_homologies()
    test_known_gene_with_zero_homologies_is_ok()
    test_compare_species_unknown_gene_raises()
    print("All use_case_3 homolog tests passed")
