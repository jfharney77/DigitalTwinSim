# IMP-197 Liveness chips: make "not running" a quiet state, so red means something is wrong

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S
- **Scope:** index.html, CustomerSetup/shared/setup.css, setup.js, Learn/learn.css

## Problem
A twin that is not started gets a red pill on a pink ground. Served locally with nothing else running, the hub shows 142 of them, one on every card. A course page (`Learn/modules/m4.html`) repeats it beside its links, the buying scenarios show one on every product card, and each customer setup has one on every table row. Not running is the normal state: the repo has about 142 frontends and a reader starts one or two.

The colour is the error colour (`--dell-error: #ce1126` on `#fdecea`, in `index.html` line 61 and `setup.css` line 127), which the buying pages also use for needs that are broken. The first impression of the project is a page of failures, and the twin that is running, the useful fact, is one green pill among the red.

## Proposed change
- Not running: plain muted text with a hollow circle, no ground.
- Running: the green pill with a filled circle, slightly larger, kept as today.
- Checking: muted text, hollow circle.
- On the hub, running twins are listed first under a heading "Running now" when there are any, and the per-card "not running" text is dropped; the start command already on the card says what to do.
- In Learn and CustomerSetup, where several links go to one twin, the state shows once per twin beside its name, not after each link.

Shape and word carry the state, so colour is not needed. The red stays for real errors only. The hosted site already hides these chips and does not change.

## Implementation steps
1. Change the `.chip.down` rules in the three stylesheets and add the circles as CSS shapes.
2. In `setup.js` `initChips`, group chips by twin block where one exists.
3. On the hub, move a card into the "Running now" group when its ping succeeds, keeping family order inside it.
4. Update any check that counts chips.

## Acceptance criteria
- With no twin running, no element on the four page types uses the error colour.
- Starting one twin and reloading the hub puts it at the top with the green chip.
- `e2e/static_pages.check.mjs` still passes on the hosted build.

## Risks
Moving cards after the pings return shifts the page; reserve the group's space or fill it only before the first scroll. Learn's chips also carry the trace's step count when a twin is up, which must survive the grouping.
