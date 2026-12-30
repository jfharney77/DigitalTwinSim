# PowerSwitch Z9864F-ON: runs out of ports before it runs out of speed, so cutting every cage into eighths leaves 24 of them dark

- **Twin:** [`DellPowerSwitchZ9864F/`](../DellPowerSwitchZ9864F/README.md) · **Family:** network · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerSwitchZ9964F`, the next chip up, where splitting into more ports is what removes a tier. This one is about the point where splitting stops paying.

## The idea

The Z9864F-ON has 64 cages of 800 Gb/s, 51.2 Tb/s in all. A cage can be split into two, four or eight smaller ports. Splitting in two or in four loses nothing. Splitting in eight would make 512 ports, and Dell stops at 320. At eight to a cage that is 40 cages, so the other 24 stay dark and 19.2 of the 51.2 Tb/s cannot be sold. The way out is to leave some cages whole: 36 split cages and 28 whole ones use 316 ports and every bit of the speed.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 64 x 800 GbE in OSFP112 cages, 2U; "a maximum of 320 ports" with breakout cables | read from Dell, summarised ([spec sheet](https://www.delltechnologies.com/asset/en-us/products/networking/technical-support/dell-powerswitch-z9864f-on-spec-sheet.pdf)) |
| Port counts: 64 x 800G, 128 x 400G, 256 x 200G, 320 x 100G | read from Dell, summarised ([installation guide](https://www.dell.com/support/manuals/en-us/networking-z9864f-on/z9864f-on_install_pub/introduction?guid=guid-20cc9fe6-045e-4a3b-b5b9-78f4a818b22d&lang=en-us)) |
| 51.2 Tb/s one way, 165.2 MB packet buffer in two halves, 1,500 W typical, 2,848 W maximum | read from Dell, summarised (spec sheet) |
| Two supplies are redundant only on 200 to 240 V; on 120 V they are not | read from Dell, summarised (installation guide) |
| Four fan modules, 3+1; airflow either way, and fans and supplies must match | read from Dell, summarised (spec sheet, installation guide) |
| Eight-way split is held to 40 cages at once | read in a review, summarised ([StorageReview](https://www.storagereview.com/review/dell-powerswitch-z9864f-on-800gbe-lab-report)); it also follows from 320 / 8 |
| The limit of 320 counts every port, split or whole, so 36 split and 28 whole cages are allowed | inferred from the spec sheet's wording; to check with Dell before building |
| The chip is a Broadcom Tomahawk 5 | read in the same review |

## The picture

- **Port side:** [Dell's page](https://www.dell.com/support/manuals/en-us/networking-z9864f-on/z9864f-on_install_pub/introduction?guid=guid-20cc9fe6-045e-4a3b-b5b9-78f4a818b22d&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/z9864f-on_install_pub/images/GUID-50321662-7B31-470E-BF33-D9333215F234-low.png).
- **Supply side:** same page, [the picture](https://dl.dell.com/content/guides/public/Html/z9864f-on_install_pub/images/GUID-462C3AFD-285F-4C5D-9222-7DB372147473-low.png).

The addresses come from Dell's page. The pictures themselves were not looked at, so their size and callouts are still to be read. Pair the 64 cages, the two SFP+ ports, the management ports, four fans and two supplies. No Dell figure of the inside was found; the review has a photograph of it, for reading only. Show Dell's pictures live (skill, step 8). Do not copy them.

## The map

Front to rear: **64 cages in two rows**, two SFP+ ports, management ports, **switch chip**, **port counter (drawn, not a part)**, control board, four fans, two supplies. The parts in bold carry the idea. A cage has three looks: whole, split, dark.

## The trace

After its own start-up, a phase named `split`. **Ledger:** Tb/s in split cages, in whole cages, and dark. The total is 51.2 on every step. Beside it, ports used out of 320.

| Step | What happens | Split / whole / dark (Tb/s) | Ports |
|---|---|---|---|
| 1 | Every cage is one 800G port | 0 / 51.2 / 0 | 64 |
| 2 | Every cage split in two, 400G each | 51.2 / 0 / 0 | 128 |
| 3 | Every cage split in four, 200G each | 51.2 / 0 / 0 | 256 |
| 4 | Split in eight, 100G each: 40 cages use up the ports | 32.0 / 0 / 19.2 | 320 |
| 5 | 36 cages in eight, 28 left whole as uplinks | 28.8 / 22.4 / 0 | 316 |

Step 4 makes the claim: 37.5% of the switch is paid for and dark. Step 5 is the price of the way out: 288 servers at 100G instead of 320, and the other end of 28 cables has to speak 800G.

## Components, builds and tour

- **Categories:** cages and speeds, split cables, optics and their heat, network OS, airflow direction, supplies, management, buffer.
- **Builds:** A GPU cluster with 256 network cards at 200G, which splits every cage in four and loses nothing. A hall of older servers at 100G, which hits the port limit first and should compare a 400G-cage switch before buying this one.
- **Signature step:** `ports-run-out-first`
- **Question:** All 64 cages are to be split into eight 100G ports. How many cages can be lit? A: 64. B: 40. C: 32. Answer: B.

## Tests that only this twin has

- Split, whole and dark add to 51.2 on every step.
- Ports used is computed from the cages (8, 4, 2 or 1 each) and never passes 320.
- Dark is zero for every even split up to four, and 19.2 for eight.
- 36 is the largest number of eight-way cages that leaves no cage dark: 37 would need 323 ports.

## Open questions

- Whether 320 is one count for the whole chip or a limit on each group of cages. If it is per group, step 5's 36 and 28 may not be allowed and the cages must be spread; steps 1 to 4 stand either way.
- Which cages may be split in eight on Dell's SONiC, and whether a split cage makes its neighbour unusable.
- The spec sheet marks some split modes as provisional at release. Check today's list.
