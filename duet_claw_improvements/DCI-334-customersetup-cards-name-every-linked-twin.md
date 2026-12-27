# DCI-334 Make CustomerSetup's gallery cards and README name every twin their page links: five cards leave out seven twins today (xAI-Colossus omits XE9680, TACC-Horizon Quantum-X800, McLaren NativeEdge, F1Soft PowerStore, NERSC-Doudna Exascale and PhysicsCDU), so generate the chips and the README column from the pages and test them

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** S
- **Added:** 2026-12-15

## Summary

Each card in `CustomerSetup/index.html` lists the twins its setup uses
(`<div class="twins"><span>XE9712</span>…`), and the README's table has a
"Twins referenced" column. Both are typed by hand. The pages themselves
link twins through `data-twin-start="<Directory>"`, which the hosted build
and the liveness chips depend on. Comparing the two on
`add-ai-factory-twins` (`5f368ec`):

| Page | Linked by the page | Missing from the card |
|---|---|---|
| xAI-Colossus | Exascale, IR7000, XE9680, XE9712, SN6000, GPU | XE9680 |
| TACC-Horizon | iDRAC, IR7000, XE9712, SN6000, QuantumX800, GPU | QuantumX800 |
| McLarenRacing | CloudIQ, NativeEdge, R760, PowerScale, PowerStore, GPU | NativeEdge |
| F1Soft | CloudIQ, R760, PowerFlex, PowerStore, SN6000 | PowerStore |
| NERSC-Doudna | Exascale, IR7000, XE8812, QuantumX800, ConnectX8, VeraRubinNVL72, PhysicsCDU | Exascale, PhysicsCDU |

The other five cards match. The README rows show the same omissions
(NERSC's row has PhysicsCDU but not Exascale).

## Motivation

A visitor uses the chips to find setups that use a twin they know. Seven
missing chips means seven twins that look unused by any customer page.
Generating the list removes the drift for good, and it is the kind of
check `test_links.py` already makes for ports and phases.

## Current state

- `CustomerSetup/index.html`: hand-typed `<div class="twins">` per card,
  with display names (`XE9712`, `Vera Rubin`, `ConnectX-8`).
- `CustomerSetup/README.md`: hand-typed "Twins referenced" column.
- Pages: `data-twin-start="<Directory>"` on every twin link
  (`test_localhost_links_have_metadata` requires it).
- `CustomerSetup/tests/test_links.py`: no test compares the card or README
  lists with the pages.

## Proposed design

- A small display-name map in `CustomerSetup/scripts/twin_names.json`
  (directory to the short label the cards use today, for example
  `DellPowerEdgeXE9712` to `XE9712`, `NvidiaVeraRubinNVL72` to
  `Vera Rubin`), so labels stay as they read now.
- `CustomerSetup/scripts/cards.py`: reads each page's
  `data-twin-start` set and writes the card's chip list between
  `<!-- twins:<Folder> -->` markers and the README column between
  `<!-- twins-table -->` markers, ordering chips as the page first links
  them. `--check` mode for the tests.
- `test_card_twins_match_pages` in `test_links.py`: every directory a page
  links appears on its card and README row, and nothing else does.

## Implementation steps

1. Write `twin_names.json` from the labels in use today plus labels for
   the seven missing ones.
2. Write `cards.py` with `--check`; run it; review the diff (seven chips
   added, README column updated).
3. Add the test and run `python3 CustomerSetup/tests/test_links.py`.

## Acceptance criteria

- The five cards and README rows above list the missing twins.
- Editing a page's twin links without rerunning `cards.py` fails the test.
- Labels for the twins already shown are unchanged.

## Effort estimate

S (about 1.5 hours): two small scripts, one map and one test over ten
pages.

## Risks

- A page may link a twin only for a side note that the card should not
  advertise. If John wants that, the map can mark a directory as
  "page-only", and the test then allows its absence.
- DCI-331 regenerates the same cards' thumbnails; build whichever comes
  second on top of the first.

## Status history

- 2026-12-15: Proposed (catalog run, 08:00 ET slot). Lists compared on
  `add-ai-factory-twins` (`5f368ec`) by reading each page's
  `data-twin-start` attributes against the card spans and README rows.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
