# IMP-069 Each twin says which course module, buying brief and customer setup use it

- **Category:** Product
- **Visual:** no
- **Priority:** P2
- **Effort:** L (1-2 days)
- **Scope:** `packages/twin-ui`, `scripts/`, every twin frontend

## Problem
Links run one way. `Learn/course.js`, `scenarios/data.js`, `CustomerSetup/*/setup.html` and `crossrefs.json` all point into twins. A grep of `*/frontend/src` and `packages/twin-ui/src` for `glossary.html`, `Learn/index`, `crossrefs.html` and `CustomerSetup` returns nothing. A reader who arrives on a twin from the front page, a glossary hit or a shared link cannot tell that it is module 5 of the course, that a customer deployment is drawn with it, or how to get back to the list of twins.

## Proposed change
Add an "Elsewhere" menu to the header of every twin, a disclosure button that lists only what exists for that twin:

- All twins (`index.html`)
- Course: module title, one line per module that uses it
- Buying briefs that list it as an option
- Customer setups that draw it
- Its place on the cross-reference map (`crossrefs.html#<id>`, which that page already reads on load)
- Glossary and search

A generator, `scripts/gen_elsewhere.py`, reads the four sources and writes one small JSON keyed by component, which the frontends import. It follows the `--check` pattern of `gen_docs.py`.

Static pages are served on a different origin from the twins in development (5172 is the reserved port for `Learn/`, which serves the repository root). The menu links there and says "Start it with Learn/scripts/serve.sh" when the ping fails. On the hosted build the links are relative.

## Implementation steps
1. Write the generator and commit its output under `packages/twin-ui/src/`.
2. Add `ElsewhereMenu` to `packages/twin-ui/src/components/`; mount it in `TwinLayout.tsx`.
3. Only 3 `App.tsx` files use `TwinLayout` today, so write a codemod that places the menu beside `ThemeToggle` in the rest.
4. Add the `--check` to the root `pytest`.

## Acceptance criteria
- For every module entry in `course.js`, that twin's menu names the module.
- A twin used nowhere shows only "All twins", the map and the glossary.
- Renaming a module makes `gen_elsewhere.py --check` fail.
- The menu opens with Enter, closes with Esc and returns focus to its button.

## Risks
Editing 140 headers is mechanical but wide; bundle budgets in `scripts/check_budgets.py` need the JSON sliced per twin if it grows.
