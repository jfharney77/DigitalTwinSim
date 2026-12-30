---
name: dell-digital-twin
description: Spec or build a Dell product twin in DigitalTwinSim the way the PowerEdge R760 was built, with Dell's live picture beside the drawing and every component paired. Use for new twins and twin specs.
---

# Dell digital twin

How the PowerEdge R760 twin was built, as steps that work for another Dell product. It covers two jobs:

- **Write a spec**: steps 1 to 3, then the spec template at the end.
- **Build the twin**: all steps. Never build without a spec; write the short one first.

Work in the DigitalTwinSim repo. Read its root `CLAUDE.md` before starting. If `twinkit/poweredge.py` is missing, the branch predates the shared chassis code: say so and either merge the branch that has it or follow `DellPowerEdgeR760/` by hand.

## What a twin is

One product, one idea, one trace. A twin is not a spec sheet with a drawing. The R760's idea is that memory training is most of a server's start, and everything on the page serves that.

| Page | What it answers | Data file |
|---|---|---|
| Trace (home) | What happens, step by step | `backend/app/engine.py` |
| Inside | What is where, beside Dell's own picture | `backend/app/anatomy.py` |
| Components & options | What can be ordered | `backend/app/catalog.py` |
| Use cases | Two builds that decide the idea differently | `backend/app/usecases.py` |
| Guided tour | The idea, narrated in seven beats | `backend/app/tour.py` |

Three rules hold everywhere:

1. **Data flows one way.** The engine returns a list of plain states. The page only plays it back. `engine.py` has no clock, no network and no randomness, and a test reads its source to prove it.
2. **Everything is data.** A new product is new data files, not new components.
3. **Every number says where it came from.** Read from Dell, from memory, or illustrative. Never blur the three.

## Step 1. Pick the product and the one idea

Check that it is new: search `components.json` (names and aliases), `archive/`, `product_specs/README.md` and `duet_claw_improvements/CATALOG.md`.

A good idea passes four tests:

- It is a sentence with a verb, about this product. "The boot card slides out of the back, so a failed boot drive costs no time off."
- Its nearest sibling cannot say it. If the R740 and R750 share the idea, one of them has the wrong idea.
- It can be counted. There is a ledger whose rows add to a total on every step.
- It costs something, and the page says what.

Pairs teach best. If a sibling twin does the opposite, keep the same ledger rows in both, so a reader can put them side by side.

## Step 2. Find Dell's picture and read it

The comparison needs a figure of the inside of the machine, from above, with numbered parts.

1. Search for `<product> installation and service manual "inside the system"`. The page is on `www.dell.com/support/manuals/...`. Networking, storage and PC manuals use other titles: "major components of your system", "front view", "rear view", "chassis overview".
2. Record the page address, the picture address (`dl.dell.com/content/guides/public/Html/<guide>/images/GUID-...-low.jpg`), its size in pixels, and every callout number with Dell's exact name.
3. Look at the picture itself. Note which edge the front is on (`left`, `bottom` or `angled`), what is missing (an empty socket, a removed shroud) and what is hidden.
4. If Dell drew the machine twice because one view hides something, take both. The page shows them as tabs.

If there is no such figure, the spec says so, and the twin ships without the comparison instead of with a guess.

**Do not copy Dell's picture into the repo.** It is Dell's. The twin shows it from Dell's server each time, credits it and links the page. `twinkit/tests/test_live_pictures.py` fails if a copy is tracked. A photograph with an open licence is different: it goes through `docs/IMAGE_PIPELINE.md` and may be stored.

## Step 3. Sort the facts

Keep three lists while reading, because the README and `sources.json` need them:

- **Read from Dell**, with the page and how it was read: `opened`, `summarised` (through a tool), `search-excerpt`, or `not-opened`.
- **From memory**: limits that were not opened. Say so on the page's README, not only in code.
- **Illustrative**: watts, seconds, fan speeds, invented customers.

Stop and ask, or mark it as an open question, when the idea itself rests on something from memory. Never invent a part number, a price or a support statement.

## Step 4. Scaffold

```bash
scripts/new_twin.py DellPowerEdgeR000 --template DellPowerEdgeR750 --family server
```

**For a product whose idea is one count that never changes its total, use the one-idea library instead:** `scripts/idea_twins.py --new <Name> --title ... --family ... --act ... --about ...`, then write the seven data files as `DellPowerSwitchZ9864F` does. The page, the checks, the README and `sources.json` are shared or generated, so steps 5, 6 and 8 shrink to `anatomy.py`, `engine.py` and `LIVE_PICTURES`. Draw the map with `node scripts/idea_preview.mjs` and look at every step before calling it done. `new_twin.py` is for a twin that needs its own page.

Use a PowerEdge template for a rack server. For a switch, array or PC pick the closest built twin (`DellPowerSwitchS5448F`, `DellPowerStore`, `DellProMaxTowerT2`). The script picks ports and registers the twin. A test it writes fails until the borrowed content is replaced; delete that test last.

## Step 5. Write the facts and the map (PowerEdge)

`machine.py` holds one `Chassis`: names, limits, which drawing regions play which role, and twelve typical watts and seconds for the shared power-on. Memory training must be the longest step.

`anatomy.py` holds one `Trace` and a list of `Part`s. A part is traced **once**, as a box or outline in pixels on Dell's picture, and that outline places both the hotspot and the block in the drawing:

```python
TRACE = Trace(frame=(385, 0, 1009, 864), chassis=(486, 45, 915, 810), front="bottom", map_height=58)
PARTS = [
    Part("cpu1", "cpu", "CPU 1", (762, 342, 842, 508), callout=10, vendor="Heat sink for processor 1"),
    Part("ocp", "expansion", "OCP network card", box=(71, 36.8, 26.6, 7.4)),   # hidden in the picture
]
```

- `frame` is the picture's edges in the image you measured on. `chassis` is the machine's outline in it. A bottom-front picture is turned so that the drawing's front is on the left.
- Add `box=(x, y, w, h)` when parts would overlap, when the part is a thin strip, or when the picture does not show it. A part with only `box` is listed as "not visible in this picture".
- Use a list of points for `pic` in an angled picture.
- Put Dell's words in `vendor` and explain any difference in `note`.
- Keep labels short. "DIMMs, CPU 1", not "Memory modules for processor 1".

`build_regions` makes the drawing, `build_spots` makes the hotspots, `describer(L, C)` writes the ordinary descriptions. Write `desc=` by hand for the parts the idea is about.

## Step 6. Write the act and its ledger

`poweron(L, C)` gives the twelve shared steps from plugging in to running. The act is four or five steps after it, in one phase named for what happens (`service`, `slots`, `lanes`).

- Every act step carries a `ledger(...)`: the same rows in the same order, and a total that is computed, never typed. Mark it `arithmetic` if it follows from published counts and `illustrative` if not.
- One step makes the claim. One step shows the price, the counterfactual, or who should choose otherwise.
- Watts, fan speed and elapsed time move with the story. If the server is off, watts are 0.

## Step 7. Write for five reading levels

Wrap prose in `L(novice=..., standard=..., expert=...)`; add `plain` and `technical` to the overview. Level 1 explains to someone who has never seen a server and is longer. Level 5 drops the explanation and is shorter. Do not make level 2 a light edit of level 3: identical neighbours fail a test.

Write plainly. No slogans, no "not X but Y" flourishes, no claims the ledger does not show. Say what the thing is, what it costs, and who should not buy it.

Then write the catalog (eight or so categories, each with its limit and an honest note per option), two use cases that decide the idea in opposite directions, and the tour. `twinkit.poweredge_tour.build(...)` supplies five shared beats; you write the setup (with a prediction question), the signature and the closing. The signature step points at the trace step that makes the claim.

## Step 8. The live comparison

The R760 pairs a photograph stored in the repo with its drawing (`PhotoKey`). The twins after it use Dell's own labelled figure, live, and go through every part.

`AnatomyPage` passes `anatomy.livePictures` to `LiveCompare` from `@twinsim/twin-ui`. It shows:

1. Dell's picture beside the drawing. Pointing at a part in one marks it in the other.
2. **Every component in turn**: a crop of Dell's picture, a crop of the drawing turned the same way, Dell's number and name, and a note where they differ.
3. The parts the picture cannot show, by name.
4. The credit and a link to Dell's page. If the picture does not load, the page says so and the drawing stands alone.

`smoke.json` needs `"livePictureHosts": ["dl.dell.com"]`. That is the only host allowed. A page served with a `Cross-Origin-Embedder-Policy` header will block the picture, so do not add one.

## Step 9. Check it

```bash
cd <Twin>/backend && python -m pytest -q
python3 scripts/golden.py --accept <Twin>          # after reading the diff
npm install && (cd <Twin>/frontend && npm run build)
SMOKE_LIVE=<folder with Dell's pictures> scripts/smoke.sh <Twin>
```

`tests/test_idea.py` is the test only this twin can have: the total that never moves, the row that is zero, the step where the price shows. Write it so that a wrong idea fails.

Then **look at it**. Open `e2e/artifacts/<Twin>/live-compare.png` and check every pair. An outline that sits on the wrong part passes every automatic check. `SMOKE_LIVE` answers with local files so that the outlines can be judged without the internet; keep those files outside the repo. Look at phone width too.

## Step 10. Register and finish

Run `gen_components`, `gen_thumbnails <Twin>`, `gen_components` again, `gen_sources`, `gen_og_tags`, `gen_ci`, `gen_docs`, `gen_root_pytest`, `gen_crossrefs`, `gen_glossary` and `check_budgets --update <Twin>` from `scripts/`. Then:

- Add a row to `future_enhancements/assets/visual_adoption.json`, and the name to `enforce` in `e2e/svg_contrast.json` once every label passes.
- Fill in `sources.json` by hand: `howRead`, `dateAccessed`, `supports`. Never mark a page `opened` that was not.
- Write the README: the idea, how to start it, the act as a table, the invariants, and the three lists from step 3.
- Set the spec's status to built. Give the owner the signature step id for the list in the root `CLAUDE.md`; do not edit that file by hand unless asked.
- Run the whole suite from the root and compare with the run before you started. Report failures that were already there as already there.

Work on a branch. Do not push to `main`.

## Spec template

One file per product, `product_specs/<Twin>.md`:

```markdown
# <Product>: <the idea, as a sentence with a verb>

- **Twin:** `<DirectoryName>` · **Family:** ... · **Status:** proposed | built
- **Nearest twin:** which one, and what this one says that it does not

## The idea
Two or three sentences. What is true of this product, what it saves, what it costs.

## What is known
| Fact | How it is known |
Every row says "read from Dell (page)", "from memory" or "to check".

## The picture
Page to look for, or its address. Which edge is the front. The parts to pair.

## The map
Regions in order from front to rear, with the ones the idea is about marked.

## The trace
| Step | What happens | Ledger |
The rows, the total, and what never changes. One step for the price.

## Components, builds and tour
Categories; two builds that decide it differently; signature step id; the question and its answer.

## Tests that only this twin has
Three or four, each of which fails if the idea is wrong.

## Open questions
What must be checked with Dell before building, and what changes if the answer is no.
```

A spec is ready when someone else could build it without asking what the idea is, and when every number in it says how it is known.
