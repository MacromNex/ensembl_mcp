#!/usr/bin/env python3
"""Regression test (offline) for the variants-in-region endpoint (BUG-V).

The Ensembl endpoint is `/overlap/region/:species/:region?feature=variation`.
The previous code used `/variation/region/:species/:region`, which does not
exist and makes Ensembl answer
`400 {"error":"Can not find internal name for species 'region'"}`.

This test stubs the HTTP session, so it needs no network, and asserts:
  1. the request targets the correct /overlap/region URL with feature=variation;
  2. consequence_filter is applied client-side (no consequence_type param).
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import variant_annotation as va  # noqa: E402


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
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, params))
        return FakeResponse(self._payload)


def test_uses_overlap_region_endpoint():
    session = FakeSession([{"id": "rs1", "consequence_type": "missense_variant"}])
    result = va._get_variants_in_region(
        session, "chr17:43044295-43045295", "homo_sapiens", None, va.DEFAULT_CONFIG
    )
    url, params = session.calls[0]
    assert url.endswith("/overlap/region/homo_sapiens/chr17:43044295-43045295"), url
    assert params.get("feature") == "variation", params
    assert "consequence_type" not in params, params
    assert result["total_variants"] == 1
    print("PASS endpoint ->", url, params)


def test_consequence_filter_is_client_side():
    payload = [
        {"id": "rs1", "consequence_type": "missense_variant"},
        {"id": "rs2", "consequence_type": "intron_variant"},
    ]
    session = FakeSession(payload)
    result = va._get_variants_in_region(
        session, "17:1-2", "homo_sapiens", ["missense_variant"], va.DEFAULT_CONFIG
    )
    _, params = session.calls[0]
    assert "consequence_type" not in params, params
    assert result["total_variants"] == 1, result
    assert result["variants"][0]["id"] == "rs1"
    print("PASS client-side consequence filter")


if __name__ == "__main__":
    test_uses_overlap_region_endpoint()
    test_consequence_filter_is_client_side()
    print("All variant-region endpoint tests passed")
