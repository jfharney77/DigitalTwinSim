"""One region pulse, and it stops under reduced motion (DCI-115).

The lit-region pulse and the fan/pump dash lines live in
``packages/twin-ui/src/styles/motion.css``. These tests keep the copies from
coming back, keep the codemod honest about what it deletes and what it
refuses, and pin the load order the shared sheet depends on. Whether anything
actually moves in a browser is ``e2e/reduced_motion.check.mjs``.
"""
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MOTION = ROOT / "packages" / "twin-ui" / "src" / "styles" / "motion.css"

_spec = importlib.util.spec_from_file_location("dedupe_motion_css", ROOT / "tools" / "dedupe_motion_css.py")
dedupe_motion_css = importlib.util.module_from_spec(_spec)
sys.modules["dedupe_motion_css"] = dedupe_motion_css
_spec.loader.exec_module(dedupe_motion_css)

CANONICAL = """\
.poweron-desc-more {
  color: var(--dell-muted);
}
/* Regions carrying power/activity in the current trace step. */
.region-active rect {
  animation: region-pulse 1.4s ease-in-out infinite;
}
@keyframes region-pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.72;
  }
}

.an-hint {
  margin-top: 10px;
}
.flow-slow line { stroke-dashoffset: 0; animation: flowdash 3s linear infinite; }
.flow-mid line { animation: flowdash 1.5s linear infinite; }
.flow-fast line { animation: flowdash 0.6s linear infinite; }
@keyframes flowdash { to { stroke-dashoffset: -9; } }
"""


def _sheets() -> list[Path]:
    return dedupe_motion_css.stylesheets(ROOT)


def test_the_codemod_removes_exactly_the_known_copies():
    out, removed, refusals = dedupe_motion_css.dedupe(CANONICAL)
    assert refusals == []
    assert removed == 6
    assert out == ".poweron-desc-more {\n  color: var(--dell-muted);\n}\n\n.an-hint {\n  margin-top: 10px;\n}\n"


def test_the_codemod_refuses_a_pulse_that_differs():
    drifted = CANONICAL.replace("opacity: 0.72", "opacity: 0.5")
    _, _, refusals = dedupe_motion_css.dedupe(drifted)
    assert any("@keyframes region-pulse differs" in r for r in refusals)

    retimed = CANONICAL.replace("region-pulse 1.4s", "region-pulse 0.4s")
    _, _, refusals = dedupe_motion_css.dedupe(retimed)
    assert any(".region-active rect" in r and "not the shared rule" in r for r in refusals)

    redashed = CANONICAL.replace("stroke-dashoffset: -9", "stroke-dashoffset: -30")
    _, _, refusals = dedupe_motion_css.dedupe(redashed)
    assert any("@keyframes flowdash differs" in r for r in refusals)


def test_the_codemod_leaves_a_twin_s_own_named_pulse_and_other_users_alone():
    own = (
        ".region-active rect {\n  animation-name: region-outline-pulse;\n}\n"
        "@keyframes region-outline-pulse {\n  50% {\n    stroke-opacity: 0.55;\n  }\n}\n"
        ".pp-batt-charging {\n  animation: region-pulse 1.4s ease-in-out infinite;\n}\n"
        "@media (prefers-reduced-motion: reduce) {\n  .region-active rect {\n    animation: none;\n  }\n}\n"
    )
    out, removed, refusals = dedupe_motion_css.dedupe(own)
    assert (out, removed, refusals) == (own, 0, [])


def test_check_mode_fails_on_a_copy_and_writes_nothing(tmp_path):
    sheet = tmp_path / "DellNewThing" / "frontend" / "src" / "styles.css"
    sheet.parent.mkdir(parents=True)
    sheet.write_text(CANONICAL)
    shared = tmp_path / dedupe_motion_css.SHARED
    shared.parent.mkdir(parents=True)
    shared.write_text(MOTION.read_text())
    assert dedupe_motion_css.main(["--check", "--repo", str(tmp_path)]) == 1
    assert sheet.read_text() == CANONICAL
    assert dedupe_motion_css.main(["--repo", str(tmp_path)]) == 0
    assert "region-pulse" not in sheet.read_text()
    assert dedupe_motion_css.main(["--check", "--repo", str(tmp_path)]) == 0


def test_no_twin_stylesheet_carries_a_copy():
    assert len(_sheets()) > 100
    assert dedupe_motion_css.main(["--check"]) == 0


def test_each_shared_keyframe_is_defined_in_one_file():
    """The acceptance line: `git grep "@keyframes region-pulse"` finds one file."""
    sheets = [*_sheets(), *sorted((ROOT / "packages" / "twin-ui" / "src").rglob("*.css"))]
    for name in dedupe_motion_css.CANONICAL_KEYFRAMES:
        owners = [p.relative_to(ROOT).as_posix() for p in sheets if re.search(rf"@keyframes\s+{name}\b", p.read_text())]
        assert owners == [dedupe_motion_css.SHARED], (name, owners)


def test_motion_css_stops_both_animations_under_reduced_motion():
    text = re.sub(r"/\*.*?\*/", "", MOTION.read_text(), flags=re.S)
    head, _, reduced = text.partition("@media (prefers-reduced-motion: reduce)")
    assert reduced, "motion.css has no reduced-motion block"
    # Normal motion: the canonical timing the 118 copies had.
    assert re.search(r"\.region-active rect\s*\{\s*animation:\s*region-pulse 1\.4s ease-in-out infinite;", head)
    for name, body in dedupe_motion_css.CANONICAL_KEYFRAMES.items():
        m = re.search(rf"@keyframes {name}\s*\{{((?:[^{{}}]*\{{[^{{}}]*\}})*[^{{}}]*)\}}", head)
        assert m and re.sub(r"\s+", "", m.group(1)) == body, name
    # Reduced motion: both stop, and the lit outline is drawn heavier instead.
    stop = re.search(r"([^{}]+)\{\s*animation:\s*none\s*!important;\s*\}", reduced)
    assert stop, "no `animation: none !important` rule under reduced motion"
    assert ".region-active rect" in stop.group(1)
    assert all(f".flow-{speed}" in stop.group(1) for speed in ("slow", "mid", "fast"))
    still = re.search(r"\.region-active rect\[stroke-width=\"0\.5\"\]\s*\{\s*stroke-width:\s*var\(--region-still-stroke,\s*([0-9.]+)\);", reduced)
    assert still and float(still.group(1)) == 0.5 * 1.5


def test_twin_ui_imports_motion_css_before_anything_else():
    index = (ROOT / "packages" / "twin-ui" / "src" / "index.ts").read_text()
    statements = [line for line in index.splitlines() if line.startswith(("import ", "export "))]
    assert statements[0] == 'import "./styles/motion.css";'


def test_every_twin_reaches_twin_ui_before_its_own_stylesheet():
    """motion.css must come first in the bundle so a twin's own rule of equal
    specificity (`.region-hung rect { animation: none; }`) still wins. That
    holds because main.tsx imports ./App (which imports twin-ui) before
    ./styles.css."""
    for sheet in _sheets():
        src = sheet.parent
        main = (src / "main.tsx").read_text()
        imports = re.findall(r'^import .*?["\']([^"\']+)["\'];', main, flags=re.M)
        assert "./App" in imports and "./styles.css" in imports, src
        assert imports.index("./App") < imports.index("./styles.css"), src
        assert any('from "@twinsim/twin-ui"' in p.read_text() for p in src.rglob("*.tsx")), src
