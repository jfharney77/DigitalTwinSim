"""DCI-035: the static half of the diagram-label contrast check.

Runs in the root ``pytest``. The rendered half is ``e2e/svg_contrast.ts``
(the smoke spec), with the same test vectors in ``e2e/svg_contrast.test.ts``.
"""

from __future__ import annotations

import importlib.util
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("check_diagram_contrast", HERE / "check_diagram_contrast.py")
cdc = importlib.util.module_from_spec(_spec)
sys.modules["check_diagram_contrast"] = cdc  # dataclasses look their module up by name
_spec.loader.exec_module(cdc)  # type: ignore[union-attr]


@pytest.mark.parametrize(
    "text, fill, ratio",
    [
        ("#000000", "#ffffff", 21.00),
        ("#777777", "#ffffff", 4.48),
        # The four FactoryView values in the spec.
        ("#e8eef7", "#233043", 11.43),
        ("#e8eef7", "#2596be", 2.91),
        ("#e8eef7", "#5fae4e", 2.35),
        ("#dce6f2", "#5fae4e", 2.18),
    ],
)
def test_wcag_vectors(text: str, fill: str, ratio: float) -> None:
    assert round(cdc.contrast(text, fill), 2) == ratio


def test_ramp_sampling_matches_the_views_lerp() -> None:
    stops = [(0.0, "#233043"), (0.5, "#2596be"), (1.0, "#5fae4e")]
    samples = cdc.sample_ramp(stops)
    assert len(samples) == 11
    assert samples[0][1] == "#233043" and samples[5][1] == "#2596be" and samples[10][1] == "#5fae4e"


def _factory_entry(**changes) -> dict:
    reg = json.loads((HERE / "diagram_contrast.json").read_text())
    entry = next(e for e in reg["ramps"] if e["component"] == "PhysicsAIFactory")
    return {**entry, **changes}


def test_factory_ramp_without_its_plate_fails_at_2_18() -> None:
    """The spec's case: stat text straight on the busy green."""
    entry = _factory_entry()
    del entry["plate"]
    pairs = cdc.ramp_pairs(entry)
    worst = min(pairs, key=lambda p: p.ratio)
    assert round(worst.ratio, 2) == 2.18
    assert worst.text == "#dce6f2" and worst.on == "#5fae4e"


def test_factory_ramp_with_dci_031_plates_passes() -> None:
    pairs = cdc.ramp_pairs(_factory_entry())
    assert pairs and all(p.ok for p in pairs), [p for p in pairs if not p.ok]


def test_every_registered_ramp_passes() -> None:
    reg = json.loads((HERE / "diagram_contrast.json").read_text())
    bad = []
    for entry in reg["ramps"]:
        bad += [f"{p.source}: {p.text} on {p.on} {p.ratio:.2f}:1" for p in cdc.ramp_pairs(entry) if not p.ok]
    assert bad == []


def test_an_allow_entry_needs_a_reason() -> None:
    with pytest.raises(ValueError):
        cdc.run({"ramps": [], "allow": [{"source": "x", "reason": ""}]})


def test_palette_text_passes_on_its_fills() -> None:
    bad = [p for p in cdc.palette_pairs(json.loads(cdc.PALETTE.read_text())) if not p.ok]
    assert bad == []


def test_a_registered_ink_pair_is_really_chosen_per_fill() -> None:
    """``ink`` in the registry claims the view picks the better of two colours
    per fill; the view must define the inkFor helper that does it."""
    reg = json.loads((HERE / "diagram_contrast.json").read_text())
    root = HERE.parent
    missing = [e["file"] for e in reg["ramps"] if "ink" in e and "function inkFor(" not in (root / e["file"]).read_text()]
    assert missing == []


def test_reduced_motion_outline_is_a_fixture_and_passes() -> None:
    """DCI-115: the lit region's still outline is held to 3:1 on the canvas and
    on every family's lit fill, and differs from every resting outline."""
    pairs = [p for p in cdc.run() if p.source.startswith("outline ")]
    palette = json.loads(cdc.PALETTE.read_text())
    families = len(palette["families"])
    assert len(pairs) == 1 + 2 * families
    assert all(p.ok for p in pairs), [p for p in pairs if not p.ok]


def test_reduced_motion_outline_fails_when_it_matches_the_canvas() -> None:
    palette = json.loads(cdc.PALETTE.read_text())
    entry = {"name": "probe", "colour": "--die", "tokens": "packages/twin-ui/src/tokens.css",
             "against": ["background"], "unlike": "stroke"}
    pairs = cdc.outline_pairs(entry, palette)
    assert not pairs[0].ok and round(pairs[0].ratio, 2) == 1.0
