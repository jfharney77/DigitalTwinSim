# PowerEdge R6525: firmware can present each processor as one, two or four memory neighbourhoods; the sixteen channels never change

- **Twin:** [`DellPowerEdgeR6525/`](../DellPowerEdgeR6525/README.md) · **Family:** server · **Status:** built 2026-12-25
- **Nearest twin:** `DellPowerEdgeR960`: memory divided by socket. Here one socket is divided.

## The idea

The PowerEdge R6525 is a 1U server with two AMD EPYC processors and 32 memory slots. Its firmware offers a setting, NUMA nodes per socket, that presents each processor as one, two or four regions, each with its own share of the eight memory channels. The sixteen channels never change; the ledger shows how they are grouped. Smaller groups mean shorter trips and less bandwidth for a program that stays inside one.

## What is known

| Fact | How it is known |
|---|---|
| Read from Dell: eight channels a processor, two slots a channel, 32 slots, from a search excerpt of Dell's memory guidelines; the xGMI cables (callout 16) | read from Dell; `sources.json` says how each page was read |
| Processors: 2 × AMD EPYC, up to 64 cores each | from memory |
| Memory: 32 DDR4 slots on 16 channels | from memory |
| NUMA nodes per socket: 1, 2 or 4, set in firmware | from memory |
| Front drives: 10 × 2.5-inch or 4 × 3.5-inch | from memory |
| Expansion: up to 3 PCIe Gen4 slots | from memory |
| Power: two supplies, 800 to 1,400 W | from memory |
| Height: 1U | from memory |

## The picture

- **Inside the system**: [Dell's page](https://www.dell.com/support/manuals/en-gb/poweredge-r6525/r6525_ism_pub/inside-the-system?guid=guid-63eaddd2-61e7-4a37-af1f-551225ff8274&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/r6525_ism_pub/images/GUID-B1357F10-B77B-4BA3-A6AF-6131018AF9EB-low.jpg), 830 x 596 pixels, front on the left, 20 parts paired.

## The map

Front to rear: Drive bay, Backplane, Front PERC, Fan pair 1, Fan pair 2, Fan pair 3, Fan pair 4, System board, DIMMs, CPU 2, CPU 2, DIMMs, CPU 1, xGMI cables, CPU 1, Riser 3, Riser 2, iDRAC9, OCP network card, PSU 2, PSU 1, BOSS boot card.

## The trace

Twelve shared power-on steps, then the `numa` phase:

| Step | What happens | Ledger | Total |
|---|---|---|---|
| 1 | One neighbourhood each | CPU 1, all of it: 8; CPU 2, all of it: 8 | 16 channels |
| 2 | Two halves | CPU 1, half 1: 4; CPU 1, half 2: 4; CPU 2, half 1: 4; CPU 2, half 2: 4 | 16 channels |
| 3 | Four quarters | CPU 1, quarter 1: 2; CPU 1, quarter 2: 2; CPU 1, quarter 3: 2; CPU 1, quarter 4: 2; CPU 2, quarter 1: 2; CPU 2, quarter 2: 2; CPU 2, quarter 3: 2; CPU 2, quarter 4: 2 | 16 channels |
| 4 | Eight jobs, one to each | CPU 1, quarter 1: 2; CPU 1, quarter 2: 2; CPU 1, quarter 3: 2; CPU 1, quarter 4: 2; CPU 2, quarter 1: 2; CPU 2, quarter 2: 2; CPU 2, quarter 3: 2; CPU 2, quarter 4: 2 | 16 channels |

Channels by NUMA node: 2, 4 or 8 nodes of 8, 4 or 2 channels. 25.6 GB/s a channel is DDR4-3200 times 8 bytes. Each change costs this machine's own power-on.

## Components, builds and tour

- **Categories:** processors, NUMA nodes per socket, memory, front drives, storage controllers, boot, networking, power supplies, management.
- **Builds:** *A weather model in eight pieces.* A forecasting service runs one map as eight tiles on each server. *One database that wants all of it.* A shipping company's tracking database is a single large program.
- **Signature step:** `one-socket-four-neighbourhoods`
- **Question:** With four nodes per socket, what happens to the server's total memory bandwidth? A: It falls to a quarter; B: It does not change; C: It rises fourfold. Answer: It does not change.

## Tests that only this twin has

`DellPowerEdgeR6525/backend/tests/test_idea.py`.

## Open questions

- Check the limits marked "from memory" against Dell's current spec sheet.
- Illustrative, and labelled so: the eight pinned jobs and their load.
