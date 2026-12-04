"""No hard-coded colour in chrome CSS, and a complete dark theme.

``scripts/lint_chrome_css.py`` states the rule (future_enhancements/09): in a
twin's ``styles.css`` and in twin-ui's stylesheets, a colour literal may appear
only as the value of a custom property or in an SVG paint property, and the
``--dell-*`` chrome palette is defined only in ``tokens.css``, once light and
twice (identically) dark. These tests hold the repo to it and prove the lint
can fail.
"""

from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]

_spec = importlib.util.spec_from_file_location("lint_chrome_css", ROOT / "scripts" / "lint_chrome_css.py")
lint = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lint)


def test_no_colour_literal_in_any_chrome_stylesheet():
    files = lint.stylesheets()
    assert len(files) > 100, "the lint found too few stylesheets to mean anything"
    problems = [p for f in files for p in lint.violations(f)]
    assert problems == [], "\n".join(problems[:40])


def test_the_dark_token_set_is_complete_and_its_two_copies_agree():
    assert lint.token_set_problems() == []


def test_every_frontend_carries_the_theme_toggle():
    missing = []
    for app in sorted(ROOT.glob("*/frontend/src/App.tsx")):
        text = app.read_text()
        # Either the toggle itself, or TwinLayout, which renders it.
        if "<ThemeToggle" not in text and "<TwinLayout" not in text:
            missing.append(str(app.relative_to(ROOT)))
    assert missing == []


# --- the lint can fail ---------------------------------------------------------


def _write(tmp_path, css: str) -> pathlib.Path:
    path = tmp_path / "styles.css"
    path.write_text(css)
    return path


def test_a_literal_in_a_chrome_property_is_caught(tmp_path):
    for css in (
        ".app.dell .card { background: #fff; }",
        ".note { color: rgba(0, 0, 0, 0.5); }",
        ".x { border: 1px solid #D2D2D2; }",
        "@media (max-width: 600px) { .x { box-shadow: 0 0 2px hsl(0 0% 0%); } }",
        ".x { color: var(--dell-muted, #636363); }",
    ):
        found = lint.violations(_write(tmp_path, css), repo=tmp_path)
        assert len(found) == 1, css


def test_tokens_and_diagram_paint_are_allowed(tmp_path):
    css = """
    /* a comment may say #fff */
    :root { --flow-ac: #4f7cff; }
    .pp-board { fill: #101826; stroke: #24344d; }
    .card { background: var(--dell-surface); color: var(--dell-text); margin: 0 #anchor; }
    """
    assert lint.violations(_write(tmp_path, css), repo=tmp_path) == []


def test_chrome_palette_defined_outside_tokens_is_caught(tmp_path):
    found = lint.violations(_write(tmp_path, ".app.dell { --dell-blue: #123456; }"), repo=tmp_path)
    assert len(found) == 1 and "tokens.css" in found[0]


def test_a_dark_set_that_drifts_or_misses_a_token_is_caught(tmp_path):
    good = (ROOT / "packages" / "twin-ui" / "src" / "tokens.css").read_text()
    assert lint.token_set_problems(_write(tmp_path, good)) == []
    # One copy of the dark set changes: the two no longer agree.
    marker = ':root[data-theme="dark"] {'
    head, tail = good.split(marker, 1)
    drifted = head + marker + tail.replace("--dell-text: #e6e8eb;", "--dell-text: #ffffff;", 1)
    assert drifted != good
    assert any("differ" in p for p in lint.token_set_problems(_write(tmp_path, drifted)))
    # A light token with no dark value.
    extra = good.replace("  --dell-text: #161616;", "  --dell-text: #161616;\n  --dell-new: #123456;", 1)
    assert any("no dark value" in p for p in lint.token_set_problems(_write(tmp_path, extra)))
    # The set print restores stops being the light one.
    head, tail = good.split("@media print {", 1)
    faded = head + "@media print {" + tail.replace("--dell-text: #161616;", "--dell-text: #444444;", 1)
    assert any("print token set" in p for p in lint.token_set_problems(_write(tmp_path, faded)))
