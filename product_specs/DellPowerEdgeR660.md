# PowerEdge R660: two 350 W processors in one rack unit: every watt is in the ledger, and the fans' row grows fastest

- **Twin:** [`DellPowerEdgeR660/`](../DellPowerEdgeR660/README.md) · **Family:** server · **Status:** built 2026-12-25
- **Nearest twin:** `DellPowerEdgeR760`: the same processors with twice the frontal area to cool them.

## The idea

The PowerEdge R660 is Dell's 16th-generation two-socket 1U server: the R760's processors and 32 DDR5 slots in half the height. Two 350 W processors put 700 W of heat into one rack unit. The act loads it in steps and keeps a ledger of watts that adds to the server's power on every one. The row that grows fastest is the fans' own.

## What is known

| Fact | How it is known |
|---|---|
| Read from Dell: the parts and their places in Dell's figure | read from Dell; `sources.json` says how each page was read |
| Processors: 2 × 4th- or 5th-gen Xeon Scalable, up to 350 W each | from memory |
| Memory: 32 DDR5 slots, up to 8 TB | from memory |
| Front drives: 10 × 2.5-inch, or E3.S flash | from memory |
| Expansion: up to 3 PCIe slots, Gen5 included | from memory |
| Boot: BOSS-N1, two NVMe drives, rear hot-plug | from memory |
| Power: two supplies, 800 to 1,800 W | from memory |
| Height: 1U | from memory |

## The picture

- **Inside the system view**: [Dell's page](https://www.dell.com/support/manuals/en-us/poweredge-r660/r660_ism_pub/inside-the-system?guid=guid-3f3f3a56-352d-47e8-b9ea-08467e6f73ba&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/r660_ism_pub/images/GUID-8E17D007-7F79-48EB-9BD6-C14FD1EDC983-low.jpg), 1226 x 1651 pixels, front at the bottom, 20 parts paired.

## The map

Front to rear: Drive bay, Backplane, Front PERC, Fan pair 1, Fan pair 2, Fan pair 3, Fan pair 4, Air shroud, DIMMs, CPU 2, CPU 2, DIMMs, CPU 1, CPU 1, System board, iDRAC9, Rear I/O board, OCP network card, LOM or MIC card, PSU 2, PSU 1, BOSS-N1 boot card.

## The trace

Twelve shared power-on steps, then the `load` phase:

| Step | What happens | Ledger | Total |
|---|---|---|---|
| 1 | Hardly working | Two processors: 120; 32 memory modules: 64; 10 flash drives: 40; Board and network: 60; Fans: 5 | 289 W |
| 2 | Half load | Two processors: 410; 32 memory modules: 128; 10 flash drives: 80; Board and network: 75; Fans: 30 | 723 W |
| 3 | Both processors flat out | Two processors: 700; 32 memory modules: 192; 10 flash drives: 120; Board and network: 90; Fans: 131 | 1,233 W |
| 4 | One supply carries it | Two processors: 700; 32 memory modules: 192; 10 flash drives: 120; Board and network: 90; Fans: 131 | 1,233 W |

Watts by part at a load from 0 to 1; the total is the step's power, computed once. Fan power is the full-speed figure times the cube of the speed (the fan affinity law).

## Components, builds and tour

- **Categories:** processors, memory, front drives, storage controllers, boot, networking, cooling, power supplies, management.
- **Builds:** *A simulation cluster that never idles.* An engineering firm runs crash simulations day and night. *A virtual machine host that breathes easily.* A council runs a hundred small virtual machines on a handful of servers.
- **Signature step:** `seven-hundred-watts-in-one-u`
- **Question:** From idle to full load, which row grows by the largest factor? A: The processors; B: The memory; C: The fans. Answer: The fans.

## Tests that only this twin has

`DellPowerEdgeR660/backend/tests/test_idea.py`.

## Open questions

- Check the limits marked "from memory" against Dell's current spec sheet.
- Illustrative, and labelled so: every watt except the 350 W processor limit, which is from memory; 180 W for all fans at full speed; the load steps.
