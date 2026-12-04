"""The one palette for region kinds: published, current, and safe for colour-blind readers.

``scripts/gen_palette.py`` writes ``packages/twin-ui/src/components/legend/palette.json``
from the repo's single kind-to-family mapping (``scripts/gen_thumbnails.py``) and
validates the family colours under deuteranopia and protanopia. The pure halves
of the accessible map and the reader's camera are tested under node from here
too, so the root suite covers them.
"""

from __future__ import annotations

import json
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import gen_palette  # noqa: E402
import gen_thumbnails  # noqa: E402

PUBLISHED = ROOT / "packages/twin-ui/src/components/legend/palette.json"


def test_the_published_palette_is_current_and_valid():
    run = subprocess.run([sys.executable, "scripts/gen_palette.py", "--check"],
                         cwd=ROOT, capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr


def test_every_pair_of_families_is_apart_in_all_three_kinds_of_vision():
    palette = gen_thumbnails.PALETTE
    assert gen_palette.validate(palette) == []
    worst = min(
        gen_palette.distance(palette[a], palette[b], vision)
        for a in palette for b in palette if a < b for vision in gen_palette.VISION
    )
    assert worst >= gen_palette.MIN_DISTANCE


def test_the_validator_rejects_a_palette_that_only_normal_vision_can_tell_apart():
    # The thumbnail palette before 2026-12-03: blue and violet were 34 apart in
    # normal vision and 2 apart under deuteranopia.
    old = {"compute": "#4f9cf0", "memory": "#9b7bea", "network": "#35b8a6", "management": "#9aa7b5"}
    problems = gen_palette.validate(old)
    assert any("compute" in p and "memory" in p and "deuteranopia" in p for p in problems)
    assert any("management" in p and "network" in p for p in problems)
    assert gen_palette.distance(old["compute"], old["memory"], "normal") > gen_palette.MIN_DISTANCE
    # Red and green of equal lightness: the textbook failure.
    assert gen_palette.validate({"a": "#d04040", "b": "#6c8a2c"}, minimum=30)


def test_maps_and_thumbnails_share_one_palette_and_one_mapping():
    data = json.loads(PUBLISHED.read_text())
    for name, colour in gen_thumbnails.PALETTE.items():
        assert data["families"][name]["base"] == colour
    for kind, family in data["kinds"].items():
        assert family == gen_thumbnails.family(kind), kind
    assert set(data["ghostKinds"]) <= gen_thumbnails.DASHED_KINDS
    # The spec's nine families, and the neutral fallback.
    assert set(data["families"]) == {
        "compute", "memory", "storage", "network", "power", "cooling", "management", "security",
        "ghost", "other",
    }


def test_every_repainted_map_draws_only_kinds_the_palette_knows():
    data = json.loads(PUBLISHED.read_text())
    repainted = 0
    for view in sorted(ROOT.glob("*/frontend/src/components/*.tsx")):
        m = re.search(r"const KINDS: readonly RegionKind\[\] = \[([^\]]*)\];", view.read_text())
        if not m:
            continue
        repainted += 1
        kinds = re.findall(r'"([^"]+)"', m.group(1))
        missing = [k for k in kinds if k not in data["kinds"]]
        assert not missing, f"{view.relative_to(ROOT)}: run scripts/gen_palette.py ({missing})"
    assert repainted >= 80


def test_state_is_never_hue_alone():
    css = (ROOT / "packages/twin-ui/src/components/a11y/a11y.css").read_text()
    assert re.search(r"\[data-ghost\][^{]*\{[^}]*stroke-dasharray", css), "absent regions are dotted"
    assert re.search(r"\.region-failed[^{]*\{[^}]*stroke-dasharray", css), "failed regions are dashed"
    data = json.loads(PUBLISHED.read_text())
    for name, fam in data["families"].items():
        assert fam["activeFill"] != fam["fill"], f"{name}: a lit region must be brighter"


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_neighbour_rule_and_the_camera_arithmetic():
    run = subprocess.run(["node", "--test", "packages/twin-ui/tests/maps.test.mjs"],
                         cwd=ROOT, capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr
