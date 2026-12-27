# IMP-193 Static pages: the hub, cross-references, scenarios and customer setups follow the dark theme

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** index.html, crossrefs.html, scenarios/, CustomerSetup/shared/

## Problem
A reader who chooses Dark in any twin gets a white front page. Rendered with a dark colour scheme, `index.html`, `crossrefs.html`, `scenarios/index.html` and `CustomerSetup/xAI-Colossus/setup.html` all keep the light ground (`rgb(245, 246, 247)` on the first three). `glossary.html` and `Learn/` already do this properly: both read the shared `twin-theme` key and carry a dark token set. So moving from the course to the hub to a twin goes dark, light, dark.

The pages are close to ready. Each defines its chrome colours as `--dell-*` variables in `:root`. What is missing is a dark set, the stored-choice check, and replacements for literals such as `background: #fff` on `.twin`, `.card`, `.product`, `.basket` and the filter buttons, and the pale chip grounds (`#e3f2e8`, `#fdecea`).

## Proposed change
Two small shared files, used by all four:

- `shared/theme.css` with the light and dark token sets copied from `packages/twin-ui/src/tokens.css`, including surface, chip and note grounds.
- `shared/theme.js`, loaded in the head before paint, which applies `twin-theme` and follows the system setting when there is none.
- The Light / Dark / Auto control that `glossary.html` has, in the same top-right place on every page, including the Learn home.

Diagrams stay dark in both themes, as in the twins. On the dark page they get a one-pixel border so their edge is visible. Photos are not dimmed. Printing always uses the light set.

## Implementation steps
1. Extract the glossary's theme block into the shared files and use it there first.
2. Replace literals in the four pages' CSS with tokens.
3. Make `scripts/build_site.sh` copy the shared files and keep relative paths working from `Learn/modules/` and `CustomerSetup/<name>/`.
4. Run the axe contrast scan used by `--dark` over the static pages in both themes.

## Acceptance criteria
- With `twin-theme` set to dark, no page in the list has a light body, card or control.
- No flash of the light theme on load.
- Text contrast is at least 4.5:1 in both themes on all pages.

## Risks
CustomerSetup pages also carry their own accent colours in a `<style>` per page; each needs a look. Basis tags and "running" chips need dark versions that keep their meaning. `Learn/learn.css` overrides `setup.css`, so the order of the files matters.
