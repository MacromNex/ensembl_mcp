#!/usr/bin/env python3
"""Regression test (offline) for --config file handling (BUG-AH).

The shipped configs/*.json use a nested format (api/defaults/limits/...), but
each script's DEFAULT_CONFIG is flat. Previously `--config` was merged directly
(`{**DEFAULT_CONFIG, **user}`), so nested keys never applied and config files
were silently ignored. `_merge_config` must flatten those sections.
"""

import sys
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import batch_analysis as ba          # noqa: E402
import gene_lookup as gl             # noqa: E402
import sequence_retrieval as sr      # noqa: E402
import variant_annotation as va      # noqa: E402

NESTED = {
    "api": {"base_url": "http://127.0.0.1:9", "timeout": 3},
    "defaults": {"species": "mus_musculus", "format": "json"},
    "limits": {"max_search_limit": 7},
}


def test_nested_config_overrides_all_scripts():
    for mod in (gl, sr, va, ba):
        cfg = mod._merge_config(dict(NESTED), {})
        assert cfg["base_url"] == "http://127.0.0.1:9", (mod.__name__, cfg["base_url"])
        assert cfg["timeout"] == 3, (mod.__name__, cfg["timeout"])
        assert cfg["species"] == "mus_musculus", (mod.__name__, cfg["species"])
        assert cfg["default_format"] == "json", (mod.__name__, cfg)
    print("PASS nested config (api/base_url,timeout; defaults/species,format) honored")


def test_flat_config_still_works():
    cfg = gl._merge_config({"base_url": "http://127.0.0.1:9"}, {})
    assert cfg["base_url"] == "http://127.0.0.1:9"
    print("PASS flat config still honored")


def test_limits_apply():
    assert gl._merge_config(dict(NESTED), {})["max_search_limit"] == 7
    b = ba._merge_config({"limits": {"max_genes_batch": 3, "max_workers": 2}}, {})
    assert b["max_genes_batch"] == 3 and b["max_workers"] == 2, b
    print("PASS limits section applied")


def test_variant_aliases():
    cfg = va._merge_config({"consequence_types": {"default_filter": ["missense_variant"]}}, {})
    assert cfg["default_consequence_types"] == ["missense_variant"], cfg
    cfg2 = va._merge_config({"defaults": {"consequences": ["intron_variant"]}}, {})
    assert cfg2["default_consequence_types"] == ["intron_variant"], cfg2
    print("PASS consequence aliases")


def test_kwargs_win_over_config():
    cfg = gl._merge_config({"api": {"base_url": "http://a"}}, {"base_url": "http://b"})
    assert cfg["base_url"] == "http://b", cfg
    print("PASS explicit kwargs override config")


def test_scripts_actually_use_config():
    """Integration check: the resolved base_url must reach the HTTP call.

    Stubs requests.Session.get so no network is used; with the old shallow
    merge the URL would still point at the real Ensembl host.
    """
    captured = {}

    def fake_get(self, url, **kwargs):
        captured["url"] = url
        raise requests.exceptions.ConnectionError("stop")

    originals = {}
    for mod in (gl, sr, va):
        originals[mod] = requests.Session.get
    requests.Session.get = fake_get
    try:
        for mod, call in (
            (gl, lambda: gl.run_gene_lookup(gene_id="X", config=dict(NESTED))),
            (sr, lambda: sr.run_sequence_retrieval(region="1:1-2", config=dict(NESTED))),
            (va, lambda: va.run_variant_annotation(variant_id="rs1", config=dict(NESTED))),
        ):
            captured.clear()
            try:
                call()
            except Exception:
                pass
            assert captured.get("url", "").startswith("http://127.0.0.1:9"), (
                mod.__name__, captured.get("url"))
    finally:
        requests.Session.get = originals[gl]
    print("PASS scripts actually send the configured base_url")


if __name__ == "__main__":
    test_nested_config_overrides_all_scripts()
    test_flat_config_still_works()
    test_limits_apply()
    test_variant_aliases()
    test_kwargs_win_over_config()
    test_scripts_actually_use_config()
    print("All config-merge tests passed")
