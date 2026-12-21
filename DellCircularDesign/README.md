# DellCircularDesign

A digital twin of Dell's circular design and Asset Recovery Services. Every
other twin's trace ends at a steady state. This one closes: a product's
materials go through manufacture, service, repair and recovery, and come back
as the input to the next generation. The conservation invariant is the IR7000
heat balance applied to matter. Every kilogram entering the loop is accounted
for as reused, reclaimed or lost, and `tests/test_engine.py` asserts it.

Phase order: `materials → manufacture → ship → deploy → serve → repair → extend → recover → sort → reborn`.

## Run it

```bash
scripts/dev.sh DellCircularDesign             # from the repo root
# or
./DellCircularDesign/scripts/start_all.sh     # backend :8024, frontend :5197
```

The trace endpoint is `GET /api/lifecycle`. Trace prose is authored at all
five reading levels. A narrated guided tour lives at `#tour` (`GET /api/tour`,
`backend/app/tour.py`); its signature beat, `#tour/disassembly`, pins the
recover step, where the mass ledger opens.

## Lever ranking (DCI-200)

`GET` and `POST /api/levers` (`backend/app/levers.py`, pure; panel
`frontend/src/components/LeversPanel.tsx` under the trace card) rank the
levers by one metric, virgin kilograms per device-year of service,
`M(1-s) / (D*L1 + Dr*L2)`. At the twin's numbers repair alone (4 to 7 years)
cuts it 42.9%, a second life of 3 years for the 3,100 refurbished laptops
31.7%, and the recycled share rising from 34% to 46% 18.2%; all three 63.1%.

The second-pass 46% is now derived:
`s2 = (R*y + s1*(M - R*y)) / M` with 3,350 kg reclaimed and a usable
feedstock yield `y = 0.543`. **Both `y` and the second-life years are
estimates.** `y` is back-solved to reach 46%; at `y = 1` the share would be
56.1%. No Dell or industry figure for either was found (web search,
2026-12-12): a vendor interview about a Circul'r study of laptop lifetimes
came up in search results only and is not used. Service life does not enter
`s2`, although the trace's last card says most of the 46% came from the
extra years of service; the mass balance does not support that sentence.

## The same mass, material by material (TI-047)

`GET /api/materials` (`backend/app/materials.py`, pure; panel
`frontend/src/components/MaterialsPanel.tsx` under the trace card, linked from
the recover and sort steps) splits the cohort's 10,000 kg into nine materials.
Each closes in whole grams and the columns add up to the trace's 6,200 /
3,350 / 450 kg. Refurbished units keep their materials whole; only the other
38% has a yield applied. It reads 95.5% recovered by mass and 72.8% for gold.
With no cobalt back from the shredded stream the mass rate is still 94.6%.

- **Sourced** (Oeko-Institut 2012, opened 2026-12-12): 65 g cobalt per notebook
  battery pack, 100 mg gold per notebook, and German practice of the time for
  their yields (cobalt 0.80 x 0.96, gold 0.30 x 0.95). These are circa-2010
  notebooks; many newer cells carry less cobalt.
- **Estimates:** every other mass and yield, lithium above all.
- **Balance row:** "Everything else" takes the mass left over, and its yield is
  what makes the reclaimed column equal 3,350 kg. That total forces high bulk
  yields (88% overall from the reclaimed stream).

## Status

`built` in `components.json` since 2026-12-18 (DCI-355; the rule is in
[`docs/LIFECYCLE.md`](../docs/LIFECYCLE.md)). Guidance for working in this
directory, with each invariant and the test that asserts it, is in
[`CLAUDE.md`](CLAUDE.md). No `CustomerSetup/` page draws this twin yet; the
status does not require one.

## Test and build

```bash
pytest DellCircularDesign                     # from the repo root
cd DellCircularDesign/frontend && npm run build
```

## Photos

None. The subject is software or a service, and Wikimedia Commons, searched by product name on 2026-11-27, holds no openly licensed image of it. A photograph of some other hardware would not show the product, so the tour keeps the schematic (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
