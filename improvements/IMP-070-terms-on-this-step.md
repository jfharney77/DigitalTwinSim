# IMP-070 "Terms on this step": put the marked glossary definitions beside the trace

- **Category:** Learning
- **Visual:** no
- **Priority:** P2
- **Effort:** L (1-2 days)
- **Scope:** `scripts/gen_glossary.py`, `packages/twin-ui`, narrative twin trace pages

## Problem
The twins mark their own definitions with `term(name, text)` (`twinkit/glossary.py`), and `glossary.json` holds 1162 terms, 345 of them marked by an author. The only reader of that data is `glossary.html`. No twin frontend imports or fetches it. A reader on step 6 who meets "VLT", "destage" or "PSID" must leave the twin, open a page on another port, and search. A definition is often written on an earlier step or on the anatomy page, so reading level 3 may use the word long after it was explained.

## Proposed change
Under the step description on the trace page, a closed disclosure labelled "Terms on this step (3)". Opening it lists each term that occurs in the current step's description with its definition and, when the definition comes from elsewhere in this twin, a link to that step or page. Nothing is highlighted or underlined inside the prose. When a step uses no known term, the disclosure is absent.

Only marked terms are used at first; harvested ones are a program's reading of a sentence and `glossary.html` labels them as such. Definitions from the same twin win over another twin's. Where only another twin defines the word, say which.

`gen_glossary.py` gains an output per twin, `<Twin>/frontend/public/terms.json`, holding term, definition, origin and the step numbers where it appears, so the page needs no matching logic and no large download.

## Implementation steps
1. Extend `gen_glossary.py` to write the per-twin files and include them in `--check`.
2. Add `TermsOnStep` to `packages/twin-ui`, taking the twin's step number.
3. Pilot on `DellPowerStore`, `DellPowerSwitchS5448F` and `GPU`, then add to the other trace pages.

## Acceptance criteria
- Every listed term's name appears in the description shown, at level 3.
- `gen_glossary.py --check` fails when a twin's prose changes and `terms.json` does not.
- The disclosure's open state persists while stepping.
- The hosted build serves the files with no backend.

## Risks
Matching is against level-3 text; levels 1 and 5 use different words. The list should then be computed per level or say it follows the standard wording. Short terms can match unrelated words, so match whole words and case for abbreviations.
