#!/usr/bin/env python3
"""No hard-coded colour in chrome CSS (future_enhancements/09).

The page chrome has a light and a dark theme, and a colour written as a literal
in a stylesheet is a colour that cannot follow the theme. The rule this script
enforces, and the definition of "chrome CSS" it implies:

  In every stylesheet a twin's page loads — each `<Component>/frontend/src/styles.css`
  and every `.css` file under `packages/twin-ui/src/` — a colour literal
  (`#rgb`, `rgb()`, `hsl()` and their alpha forms) may appear in only two places:

  1. the value of a custom property (`--name: …`). That is where a palette
     lives. The chrome palette, the `--dell-*` properties, may be given a
     value only in `packages/twin-ui/src/tokens.css`, where every one of them
     has a light and a dark value (elsewhere one may only be pointed at another
     token, `--dell-muted: var(--txt-dim)`); any other custom property is
     diagram palette, which is dark in both themes on purpose.
  2. an SVG paint property (`fill`, `stroke`, `stop-color`, `flood-color`).
     Those paint the diagram, never the page.

  Everything else — `color`, `background`, `border`, `outline`, `box-shadow`
  and so on — is chrome and must name a token.

It also checks that the two copies of the dark token set in tokens.css (one
under `prefers-color-scheme`, one under `data-theme="dark"`) are identical and
define every `--dell-*` colour the light set defines, and that the set
`@media print` restores is the light one.

    python3 scripts/lint_chrome_css.py            # list the violations
    python3 scripts/lint_chrome_css.py --check    # exit 1 if there are any
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TOKENS = REPO / "packages" / "twin-ui" / "src" / "tokens.css"

LITERAL = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgb|hsl)a?\([^)]*\)")
PAINT = {"fill", "stroke", "stop-color", "flood-color", "lighting-color"}


def stylesheets(repo: Path = REPO) -> list[Path]:
    files = sorted(repo.glob("*/frontend/src/styles.css"))
    files += sorted((repo / "packages" / "twin-ui" / "src").rglob("*.css"))
    return files


def declarations(css: str):
    """Yield (line, selector, property, value) for every declaration.

    Comments are blanked first, keeping offsets, so line numbers are true.
    Nested blocks (`@media`, `@keyframes`) are walked; the selector reported is
    the innermost one.
    """
    css = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group()), css, flags=re.S)
    stack: list[str] = []
    start = 0
    for m in re.finditer(r"[{};]", css):
        ch = m.group()
        chunk = css[start:m.start()]
        if ch == "{":
            stack.append(" ".join(chunk.split()))
        else:
            if stack and ":" in chunk and chunk.strip():
                lead = len(chunk) - len(chunk.lstrip())
                prop, _, value = chunk.strip().partition(":")
                line = css.count("\n", 0, start + lead) + 1
                yield line, stack[-1], prop.strip().lower(), value.strip(), start + lead, m.start()
            if ch == "}" and stack:
                stack.pop()
        start = m.end()


def violations(path: Path, repo: Path = REPO) -> list[str]:
    out = []
    rel = path.relative_to(repo) if path.is_relative_to(repo) else path
    is_tokens = path.resolve() == TOKENS.resolve()
    for line, selector, prop, value, _a, _b in declarations(path.read_text()):
        if prop.startswith("--dell-") and not is_tokens:
            # Pointing a chrome token at another token is fine (a dark panel
            # on the page does it); giving it a colour of its own is not.
            if not re.fullmatch(r"var\(--[a-z0-9-]+\)", value):
                out.append(f"{rel}:{line}: {prop} is chrome palette and may be given a value only in tokens.css")
            continue
        if prop.startswith("--") or prop in PAINT:
            continue
        found = LITERAL.findall(value)
        if found:
            out.append(f"{rel}:{line}: {selector} {{ {prop}: {value} }} — colour literal {', '.join(found)}; name a token")
    return out


def token_set_problems(path: Path = TOKENS) -> list[str]:
    """The light set, and the two dark copies, must define the same names."""
    css = path.read_text()
    sets: dict[str, dict[str, str]] = {}
    for _line, selector, prop, value, _a, _b in declarations(css):
        if prop.startswith("--dell-"):
            sets.setdefault(selector, {})[prop] = value
    light = sets.get(":root", {})
    media = sets.get(':root:not([data-theme="light"])', {})
    attr = sets.get(':root[data-theme="dark"]', {})
    out = []
    if not light:
        out.append("tokens.css: no light `--dell-*` set on :root")
    if media != attr:
        diff = sorted(k for k in set(media) | set(attr) if media.get(k) != attr.get(k))
        out.append("tokens.css: the two dark token sets differ: " + ", ".join(diff))
    missing = sorted(set(light) - set(attr))
    if missing:
        out.append("tokens.css: no dark value for " + ", ".join(missing))
    printed = sets.get(':root:root, :root[data-theme="dark"]', {})
    if printed != light:
        diff = sorted(k for k in set(printed) | set(light) if printed.get(k) != light.get(k))
        out.append("tokens.css: the print token set is not the light set: " + ", ".join(diff))
    extra = sorted(set(attr) - set(light))
    if extra:
        out.append("tokens.css: dark value with no light one: " + ", ".join(extra))
    return out


def main(argv: list[str]) -> int:
    problems = token_set_problems()
    files = stylesheets()
    for f in files:
        problems += violations(f)
    for p in problems:
        print(p)
    print(f"{len(files)} stylesheets, {len(problems)} problem{'s' if len(problems) != 1 else ''}")
    return 1 if (problems and "--check" in argv) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
