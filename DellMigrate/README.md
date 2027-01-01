# DellMigrate

A twin of Dell Migrate. Its one idea: **A program that carries ten years of files and settings to a new PC over the home network: the programs themselves stay behind, and the old PC may already be wiped when you notice.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellMigrate.md`](../product_specs/DellMigrate.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellMigrate        # backend :8339, frontend :5512
```

Trace endpoint: `GET /api/move` (7 steps, the last 5 of them the act, `move`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `everything-moved-nothing-runs` (`#tour/everything-moved-nothing-runs`); the beat before it, `across`, carries the question.

## The act

Where the old PC's contents are, in GB. The rows add to the last column on every step.

| Step | Label | On the new PC | Only on the old PC | Gone | Everything the old PC held |
|---|---|---|---|---|---|
| 2 | The two PCs find each other | 0 | 300 | 0 | 300 |
| 3 | The files go across | 210 | 90 | 0 | 300 |
| 4 | Everything is across, and nothing runs | 220 | 80 | 0 | 300 |
| 5 | An afternoon of installing | 220 | 80 | 0 | 300 |
| 6 | The old PC is wiped | 220 | 0 | 80 | 300 |

Under the map the reader sets "Programs on the old PC" (4 choices) and "Keys that are only on it" (4 choices) and "The old PC is wiped" (3 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "Installed applications, programs, and software licenses are not transferred." At the end there is a summary of what did not go across, and those items can be tried again. [Dell Migrate](https://www.dell.com/en-us/lp/dellmigrate), read 2026-12-30.
- Files, photos, documents and certain settings go across, everything at once or by choice. It is added at the checkout of a new PC or ordered by telephone. No price is shown. [Dell Migrate, services for home](https://www.dell.com/en-us/shop/servicesforhome/cp/migrate), read 2026-12-30.
- Sold for Inspiron, Inspiron G, XPS and Alienware PCs. Both PCs are on the same local network, on mains power, with an administrator signed in. The old one needs Windows 7 or later, and 8.1 or later if it is to be erased. [Dell, How to Use the Dell Migrate Tool to Migrate and Erase Data](https://www.dell.com/support/kbdoc/en-ee/000125902/dell-migration-process?lang=en), read 2026-12-30.
- Dell recommends installing the programs on the new PC before the move, and warns to press Erase only when all data is across. Erase works only after the two PCs have been connected once. [Dell, How to Use the Dell Migrate Tool to Migrate and Erase Data](https://www.dell.com/support/kbdoc/en-ee/000125902/dell-migration-process?lang=en), read 2026-12-30.
- Settings that go across include bookmarks, the background, the taskbar, mouse, keyboard and sound. Erasing overwrites the old PC's own drive and puts Windows back as on its first day. The guide names no list of installed programs for the move. Windows' own reset, if one uses that and keeps the files, shows the programs just before it removes them. [Dell Data Assistant User's Guide, November 2025](https://dl.dell.com/topicspdf/data-assistant_Users-Guide_en-us.pdf), read 2026-12-30.

**Read elsewhere**

- In Microsoft's forum users explain why a plain copy of a program isn't enough: installed programs are tied to entries in the Windows registry, to system files and to places for their data. [Microsoft community, transferring apps from PC to PC](https://techcommunity.microsoft.com/discussions/windows11/look-for-suggestions-to-transfer-apps-from-pc-to-pc/4486981), read 2026-12-31.

**Worked out from those**

- 220 GB of files and 20 programs of 4 GB make 300 GB. The first run moves 210 GB and the second the missing 10.

**Chosen for this example**

- The 220 GB of files, the 20 programs of 4 GB each, the 10 GB that fail at first, and the two programs whose key is only on the old PC.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether the tool lists the programs on the old PC. For the move the 2025 guide names none. Only Windows' own reset, in the variant that keeps the files, lists the programs it is about to remove, which is late. So the twin tells the reader to write a list first.
- The spec asked which settings go across. The guide names them, bookmarks included, and doesn't mention passwords or mail accounts, so the twin names only the first.
- The spec has a picture address on Dell's server. This batch has no pictures, so it is left out.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- everything on the old pc is counted on every step
- all files across and no program runs
- moving never makes a program run
- nothing is gone until the old pc is wiped
- wiping loses whatever was only there
- installing first saves every key

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
