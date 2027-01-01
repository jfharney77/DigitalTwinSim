# DellProSlimPlusXE5

A twin of Dell Pro Slim Plus XE5. Its one idea: **A desktop that stays the same for up to five years, for makers who build it into a device that was approved with exactly this PC: what it sells is time in which nothing changes.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellProSlimPlusXE5.md`](../product_specs/DellProSlimPlusXE5.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellProSlimPlusXE5        # backend :8324, frontend :5497
```

Trace endpoint: `GET /api/stay` (8 steps, the last 6 of them the act, `stay`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nothing-happened-and-that-was-it` (`#tour/nothing-happened-and-that-was-it`); the beat before it, `a-year-later`, carries the question.

## The act

The 60 months in which this PC can be bought, in months. The rows add to the last column on every step.

| Step | Label | Passed | To come, unchanged | To come, old and new together | Longest time on sale |
|---|---|---|---|---|---|
| 2 | Tested and approved | 0 | 51 | 9 | 60 |
| 3 | The ordinary line moves on | 12 | 39 | 9 | 60 |
| 4 | Three years, and nothing has happened | 36 | 15 | 9 | 60 |
| 5 | Word that the end is coming | 45 | 6 | 9 | 60 |
| 6 | The old and the new side by side | 51 | 0 | 9 | 60 |
| 7 | The last one is sold | 60 | 0 | 0 | 60 |

Under the map the reader sets "Your device has been sold for" (7 choices) and "An ordinary PC changes every" (3 choices) and "A round of tests costs" (4 choices). The page looks up one of 84 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "An extended purchase lifecycle of up to five years", and "managed transitions" are counted inside it. No months are named for them. [Dell Pro Slim Plus XE5 brochure, July 2025](https://www.delltechnologies.com/asset/en-us/products/desktops-and-all-in-ones/technical-support/dell-pro-slim-plus-xe5-product-brochure.pdf), read 2026-12-30.
- "XE platforms provide extended transitions and stability for OEM Solutions customers", which are firms that build the PC into something of their own. [Dell Pro Slim Plus XE5 brochure, July 2025](https://www.delltechnologies.com/asset/en-us/products/desktops-and-all-in-ones/technical-support/dell-pro-slim-plus-xe5-product-brochure.pdf), read 2026-12-30.
- It runs in rooms of 5 to 45 °C. A dust filter, a cover for the cables and a serial port are options. The case is 303.5 x 95 x 293 mm. [Dell Pro Slim Plus XE5 brochure, July 2025](https://www.delltechnologies.com/asset/en-us/products/desktops-and-all-in-ones/technical-support/dell-pro-slim-plus-xe5-product-brochure.pdf), read 2026-12-30.
- Processors from Core Ultra 5 235 to Core Ultra 9 285. Dell publishes a schedule for new drivers and downloads. [Dell Pro Slim Plus XE5 brochure, July 2025](https://www.delltechnologies.com/asset/en-us/products/desktops-and-all-in-ones/technical-support/dell-pro-slim-plus-xe5-product-brochure.pdf), read 2026-12-30.
- The tower version makes the same promise of up to five years, again with no months for the transition. [Dell Pro Tower Plus XE5 data sheet, July 2025](https://www.delltechnologies.com/asset/en-us/products/desktops-and-all-in-ones/technical-support/dell-pro-tower-plus-xe5-desktop-product-datasheet.pdf.external), read 2026-12-30.
- The small Micro version promises less: up to three years. [Dell Pro Micro Plus XE data sheet, April 2025](https://www.delltechnologies.com/asset/en-us/products/desktops-and-all-in-ones/technical-support/dell-pro-micro-plus-xe-desktop-datasheet.pdf), read 2026-12-30.
- The model before, the OptiPlex XE4: "minimum three-and-a-half-year purchase life cycle", "a nine-month managed product transition with static CPU stability" and "six months in-advance visibility to key component changes". [OptiPlex XE4, OEM spec sheet](https://delltechnologies.com/asset/it-it/solutions/oem-solutions/technical-support/optiplex-xe4-sff-mt-oem-unique-spec-sheet.pdf), read 2026-12-30.

**Read elsewhere**

- Companies that want calm can buy PCs from a program of Intel's, with "zero hardware changes for a minimum of 15 months". [Intel Stable IT Platform Program](https://www.intel.com/content/www/us/en/architecture-and-technology/vpro/stable-it-platform-program/overview.html?iid=SEARCH), read 2026-12-31.

**Worked out from those**

- Five years are 60 months. With nine for the transition, 51 are left, and notice six months earlier falls in month 45.
- With a change every 12 months, 60 months hold five ordinary models: one test at the start and four more. Four times $60,000 is $240,000.

**Chosen for this example**

- Nine months of transition and six months of notice are used here for the XE5 too. They are the XE4's figures; ask Dell for this model's in writing.
- An ordinary office PC that gets its next model every 12 months, and processors that do the same. It is a round figure for this story and has exceptions, so the panel offers 18 and 24 months too.
- The blood analyser, $60,000 for a round of tests, and the two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A step was added for the notice in month 45, because one of the spec's own tests asks that no transition starts without one.
- The spec's question asked for whom the PC is worth most, which the story has given away by then. The question here asks what happened in three years.
- The ladder of faster chips became a small gauge that counts the newer generations.
- How long the transition and the notice are for the XE5 stays open. Its two sheets name no months, so the XE4's are used and marked as assumed.
- Whether its firmware stands still was settled in part: Dell publishes a schedule for updates, so they go on and the maker decides when to take one.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every month adds to sixty
- one test until the successor is approved
- no transition without notice
- the pc inside is the same until the last step
- the money in the prose
- a short life or free tests gain nothing
- the panel and the story count the same tests

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
