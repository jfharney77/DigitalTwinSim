# 09. Dark mode for the page chrome

- **Category:** Visual
- **Effort:** medium (about a week)
- **Status:** built 2026-12-03 — the chrome tokens are on `:root` in `packages/twin-ui/src/tokens.css` with a dark set (follows `prefers-color-scheme`; `data-theme` overrides it), and a three-way `ThemeToggle` (`packages/twin-ui/src/components/theme/`, `localStorage` key `twin-theme`) sits beside the reading-level control in all 109 frontends. `scripts/lint_chrome_css.py --check` (run by `twinkit/tests/test_chrome_css.py`) allows a colour literal only in a custom-property value or an SVG paint property, in every twin's `styles.css` and all of twin-ui's CSS; `scripts/smoke.sh <Twin> --dark` runs the axe contrast scan against the dark tokens. Left out: the per-twin stylesheets were tokenised in place, not collapsed, and axe reads `color`, not SVG `fill`, so diagram labels are not covered by the scan.

## Problem

The diagrams are dark and the page around them is light, so every page is a dark rectangle in a white field. On a dim screen the chrome glares and the diagram's contrast suffers.

## Proposal

Define the chrome's colours as tokens on `:root`, add a dark set, follow `prefers-color-scheme` by default and offer a three-way toggle (light, dark, system) beside the reading-level control.

## Design notes

- Do this in `packages/twin-ui` once, as part of collapsing the per-twin stylesheets (improvement spec item 14), not ninety times.
- Diagram palettes stay as they are; only `.app.dell` chrome variables change.
- Persist the choice under one `localStorage` key shared across twins, as the reading level is.

## Acceptance checks

- Text contrast is at least 4.5:1 in both themes, checked by an axe run in the smoke spec.
- No hard-coded hex colour remains in chrome CSS (a lint rule).

## Risks and open questions

- Ninety frontends still carry their own stylesheet copies; without the consolidation this is ninety edits.
