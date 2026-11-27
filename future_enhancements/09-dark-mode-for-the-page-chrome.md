# 09. Dark mode for the page chrome

- **Category:** Visual
- **Effort:** medium (about a week)
- **Status:** proposed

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
