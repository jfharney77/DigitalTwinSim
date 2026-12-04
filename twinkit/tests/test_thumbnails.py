"""The landing page's pictures: every live component has one, and it is honest.

``scripts/gen_thumbnails.py`` draws an icon of each anatomy map, and
``scripts/gen_components.py`` records, per component, either that icon or a
locked photograph (``photos.lock.json``) as ``thumbnail`` in components.json.
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[2]
MAX_BYTES = 20_000


def _components() -> list[dict]:
    return json.loads((ROOT / "components.json").read_text())["components"]


def _with_frontend() -> list[dict]:
    return [
        c for c in _components()
        if c["status"] in ("built", "reference") and (ROOT / c["directory"] / "frontend").is_dir()
    ]


def test_generated_thumbnails_are_current():
    run = subprocess.run(
        [sys.executable, "scripts/gen_thumbnails.py", "--check"],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert run.returncode == 0, run.stdout + run.stderr


def test_every_built_component_has_a_thumbnail_of_one_of_the_two_kinds():
    components = _with_frontend()
    assert len(components) > 50
    for c in components:
        thumb = c.get("thumbnail")
        assert thumb, f"{c['name']} has no thumbnail in components.json"
        assert thumb["kind"] in ("photo", "map"), c["name"]
        assert (ROOT / thumb["src"]).is_file(), f"{c['name']}: {thumb['src']} is not on disk"
        # The page and the hosted site both resolve src from the repo root.
        assert thumb["src"].startswith(c["directory"] + "/"), c["name"]


def test_map_thumbnails_are_small_wellformed_svg_with_a_title():
    drawn = 0
    for c in _with_frontend():
        path = ROOT / c["directory"] / "frontend" / "public" / "thumb.svg"
        assert path.is_file(), f"{c['name']} has no generated thumb.svg"
        raw = path.read_bytes()
        assert len(raw) < MAX_BYTES, f"{path} is {len(raw)} bytes"
        root = ET.fromstring(raw)
        assert root.tag == "{http://www.w3.org/2000/svg}svg"
        assert root.get("viewBox") == "0 0 320 200", "every thumbnail reserves the same 16:10 box"
        title = root.find("{http://www.w3.org/2000/svg}title")
        assert title is not None and c["name"] in (title.text or "")
        drawn += len(root.findall(".//{http://www.w3.org/2000/svg}rect")) > 3
    # A placeholder is allowed where a component has no map; it must stay rare.
    assert drawn >= len(_with_frontend()) - 3


def test_every_photo_thumbnail_carries_the_locks_credit():
    sys.path.insert(0, str(ROOT))
    from twinkit import images

    for c in _components():
        thumb = c.get("thumbnail") or {}
        if thumb.get("kind") != "photo":
            assert "credit" not in thumb, f"{c['name']}: a map icon has no third-party credit"
            continue
        assert thumb.get("credit", "").strip(), f"{c['name']}: photo thumbnail without a credit"
        lock = images.load_lock(images.layout(ROOT, c["directory"]))
        credits = {
            (c["directory"] + "/" + f["path"]): e["credit"]
            for e in lock.get("images", []) for f in e["files"]
        }
        assert credits.get(thumb["src"]) == thumb["credit"], f"{c['name']}: credit differs from the lock"


def test_kind_families_cover_the_palette_and_stay_stable():
    sys.path.insert(0, str(ROOT / "scripts"))
    import gen_thumbnails as g

    assert set(g.PALETTE) == {
        "compute", "memory", "storage", "network", "power", "cooling", "management", "security", "other",
    }
    for kind, want in {
        "gpu": "compute", "gpumemory": "memory", "hostdrive": "storage", "driver": "other",
        "history": "other", "nvswitch": "network", "rackpower": "power", "coldplate": "cooling",
        "idrac": "management", "tpm": "security", "upscaled": "other", "ups": "power",
    }.items():
        assert g.family(kind) == want, kind


def test_every_frontend_page_carries_current_link_preview_tags():
    """og:title, og:description and og:image in each index.html, from components.json."""
    run = subprocess.run(
        [sys.executable, "scripts/gen_og_tags.py", "--check"],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    for c in _with_frontend():
        html = (ROOT / c["directory"] / "frontend" / "index.html").read_text(encoding="utf-8")
        assert html.count('property="og:image"') == 1, c["name"]
        assert html.count('property="og:title"') == 1, c["name"]
