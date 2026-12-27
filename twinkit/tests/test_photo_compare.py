"""Offline tests for twinkit.photo_compare (tools/photo_compare): no network, no model."""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from twinkit.photo_compare import core as pc

BANNED = {"pattern", "format", "minItems", "maxItems", "oneOf", "allOf", "anyOf", "not", "$ref"}


def _objects(schema):
    if isinstance(schema, dict):
        if schema.get("type") == "object":
            yield schema
        for v in schema.values():
            yield from _objects(v)
    elif isinstance(schema, list):
        for v in schema:
            yield from _objects(v)


def _keys(schema):
    if isinstance(schema, dict):
        for k, v in schema.items():
            yield k
            if k != "properties":
                yield from _keys(v)
            else:
                for sub in v.values():
                    yield from _keys(sub)
    elif isinstance(schema, list):
        for v in schema:
            yield from _keys(v)


@pytest.mark.parametrize("schema", [pc.CLASSIFY_SCHEMA, pc.COMPARE_SCHEMA])
def test_schemas_are_portable_to_every_provider(schema):
    """Anthropic, OpenRouter, Cerebras strict mode and Ollama all accept this shape."""
    for obj in _objects(schema):
        assert obj["additionalProperties"] is False
        assert sorted(obj["required"]) == sorted(obj["properties"])
    assert not BANNED & set(_keys(schema))


def test_targets_reports_and_cache_are_consistent():
    assert pc.problems() == []


def test_every_hardware_target_can_be_searched():
    for name, t in pc.load_targets().items():
        if t["hardware"]:
            assert t["product"] and t["model"], name


def test_model_numbers_match_whole_tokens_only():
    a100 = {"url": "https://x/nvidia-a100-sxm4.jpg", "alt": "", "source": "page"}
    a1000 = {"url": "https://x/nvidia-rtx-a1000.jpg", "alt": "", "source": "page"}
    assert pc.score(a100, "NVIDIA A100", "overhead", ["a100"]) > pc.score(a1000, "NVIDIA A100", "overhead", ["a100"])


def test_other_brands_and_page_furniture_rank_low():
    ours = {"url": "https://x/Dell-PowerEdge-R760-top.jpg", "alt": "", "source": "page"}
    theirs = {"url": "https://x/Supermicro-R760-top.jpg", "alt": "", "source": "page"}
    logo = {"url": "https://x/r760-logo.png", "alt": "", "source": "page"}
    s = lambda c: pc.score(c, "Dell PowerEdge R760", "overhead", ["r760"])  # noqa: E731
    assert s(ours) > s(theirs) and s(ours) > s(logo)


def test_a_hand_named_url_always_wins():
    manual = {"url": "https://x/anything.jpg", "alt": "", "source": "manual"}
    best = {"url": "https://x/Dell-PowerEdge-R760-top-overview.jpg", "alt": "", "source": "page"}
    assert pc.score(manual, "Dell PowerEdge R760", "overhead", ["r760"]) > \
        pc.score(best, "Dell PowerEdge R760", "overhead", ["r760"])


def test_parse_images_takes_full_size_and_og_image():
    markup = ('<meta property="og:image" content="/img/hero.jpg">'
              '<img src="/wp-content/uploads/a-300x200.jpg" alt="top">'
              '<img srcset="/s.jpg 300w, /l.jpg 1200w">')
    urls = [c["url"] for c in pc.parse_images(markup, "https://site.test/post/")]
    assert "https://site.test/img/hero.jpg" in urls
    assert "https://site.test/wp-content/uploads/a.jpg" in urls
    assert "https://site.test/l.jpg" in urls


def test_names_and_model_numbers():
    assert pc.strong_tokens("PowerSwitch S5212F-ON · two in a tandem tray") == ["s5212f"]
    assert pc.product_name("DellPowerEdgeR760") == "Dell PowerEdge R760"


ANATOMY = {"id": "toy", "name": "Toy", "width": 100, "height": 40, "regions": [
    {"id": "cpu", "label": "CPU", "kind": "cpu", "x": 10, "y": 5, "w": 20, "h": 20, "description": "a"},
    {"id": "fan", "label": "Fans", "kind": "cooling", "x": 40, "y": 5, "w": 50, "h": 10, "description": "b"},
]}


def test_the_map_renders_at_the_map_aspect():
    from PIL import Image

    img = Image.open(io.BytesIO(pc.render_map(ANATOMY, width=1000)))
    assert img.size == (1000, 400)


def test_photos_go_to_the_model_small_and_as_jpeg():
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (4000, 3000), (9, 9, 9)).save(buf, "PNG")
    jpeg, w, h = pc.to_jpeg(buf.getvalue())
    out = Image.open(io.BytesIO(jpeg))
    assert (w, h) == (4000, 3000) and out.format == "JPEG" and max(out.size) == pc.MAX_SIDE


def test_compare_writes_a_report_and_drops_ids_the_map_does_not_have(tmp_path, monkeypatch):
    twin = "DellPowerEdgeR760"
    cache, reports = tmp_path / "cache", tmp_path / "reports"
    (cache / twin).mkdir(parents=True)
    (cache / twin / "cand-x.jpg").write_bytes(b"jpeg")
    (cache / twin / "selection.json").write_text(json.dumps({"pick": {
        "url": "https://x/p.jpg", "page": "https://x/", "source": "page", "licence_class": "reference",
        "file": "cand-x.jpg", "sha256": "0" * 64}}))
    monkeypatch.setattr(pc, "CACHE", cache)
    monkeypatch.setattr(pc, "REPORTS", reports)
    monkeypatch.setattr(pc, "anatomy", lambda *_: ANATOMY)
    answer = {"photo_shows_product": True, "photo_view": "overhead", "map_relation": "same_view",
              "regions": [{"id": "cpu", "verdict": "match", "photo_location": "left", "note": ""},
                          {"id": "ghost", "verdict": "match", "photo_location": "", "note": ""}],
              "unmodelled": [{"name": "riser", "photo_location": "rear", "note": ""}], "summary": "ok"}
    monkeypatch.setattr(pc, "llm_complete", lambda *a, **k: SimpleNamespace(
        data=answer, provider="test", model="m", input_tokens=1, output_tokens=1, cost_usd=None))
    rep = pc.compare_one(twin, {"product": "Dell PowerEdge R760"}, SimpleNamespace())
    assert [r["id"] for r in rep["result"]["regions"]] == ["cpu"]
    assert rep["unassessed"] == ["fan"] and rep["unknown_ids"] == ["ghost"]
    assert pc.tally(rep)["match"] == 1 and pc.tally(rep)["unassessed"] == 1
    assert (reports / f"{twin}.json").exists()
