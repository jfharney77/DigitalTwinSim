# PowerEdge R650: the RAID controller sits at the front beside the drives and uses none of the three card slots

- **Twin:** [`DellPowerEdgeR650/`](../DellPowerEdgeR650/README.md) · **Family:** server · **Status:** built 2026-12-25
- **Nearest twin:** `DellPowerEdgeR750`: twice the height and up to eight slots, where one more or less matters less.

## The idea

The PowerEdge R650 is Dell's 15th-generation two-socket 1U server: the R750's processors and 32 memory slots in half the height. It offers up to three PCIe Gen4 slots. The one idea here is the front PERC: a RAID controller mounted beside the drives and cabled to the board, so protecting the drives costs no slot. The ledger spends the three slots one card at a time.

## What is known

| Fact | How it is known |
|---|---|
| Read from Dell: the front-mounted fPERC (callout 13) and the BOSS-S2 module (callout 9); that a BOSS-S2 holds two M.2 drives, from a search excerpt | read from Dell; `sources.json` says how each page was read |
| Processors: 2 × 3rd-gen Xeon Scalable, up to 40 cores each | from memory |
| Memory: 32 DDR4 slots, up to 8 TB | from memory |
| Front drives: 10 × 2.5-inch or 4 × 3.5-inch | from memory |
| Expansion: up to 3 PCIe Gen4 slots | from memory |
| RAID: front-mounted PERC 11, no slot used | from memory |
| Boot: BOSS-S2, rear hot-plug | from memory |
| Power: two supplies, 800 to 1,400 W | from memory |
| Height: 1U | from memory |

## The picture

- **Front-mounted PERC**: [Dell's page](https://www.dell.com/support/manuals/en-us/poweredge-r650/per650_ism_pub/inside-the-system?guid=guid-66eea213-2bf5-4f02-a8c5-f73e17eb0b93&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/per650_ism_pub/images/GUID-C3249F75-447B-4509-A447-081CB0A10DC8-low.jpg), 1207 x 1670 pixels, front at the bottom, 19 parts paired.

## The map

Front to rear: Drive bay, Front PERC, Backplane, Fan pair 1, Fan pair 2, Fan pair 3, Fan pair 4, System board, DIMMs, CPU 2, CPU 2, DIMMs, CPU 1, CPU 1, Riser 3, Riser 2, OCP network card, iDRAC9, PSU 2, PSU 1, BOSS-S2 boot card.

## The trace

Twelve shared power-on steps, then the `slots` phase:

| Step | What happens | Ledger | Total |
|---|---|---|---|
| 1 | Three slots, all free | RAID controller: 0; 100 GbE network cards: 0; Fibre Channel card: 0; Free: 3 | 3 slots |
| 2 | RAID takes none of them | RAID controller: 0; 100 GbE network cards: 0; Fibre Channel card: 0; Free: 3 | 3 slots |
| 3 | Two network cards go in | RAID controller: 0; 100 GbE network cards: 2; Fibre Channel card: 0; Free: 1 | 3 slots |
| 4 | The last slot is used | RAID controller: 0; 100 GbE network cards: 2; Fibre Channel card: 1; Free: 0 | 3 slots |
| 5 | If RAID had needed a slot | RAID controller: 1; 100 GbE network cards: 2; Fibre Channel card: 0; Free: 0 | 3 slots |

Three slots, always. Rows for RAID, network, Fibre Channel and free. The RAID row is zero in the machine as built; the last step is a what-if with a RAID card in a slot.

## Components, builds and tour

- **Categories:** processors, memory, front drives, storage controllers, card slots, boot, networking, power supplies, management.
- **Builds:** *A database host with every slot full.* A bank's database server needs two networks and local protected drives, in one rack unit. *A cache node that needs none of them.* A streaming service caches video on fast drives near its viewers.
- **Signature step:** `raid-without-a-slot`
- **Question:** Four devices, three slots: how does the R650 fit them? A: One network adapter is left out; B: The RAID controller does not use a riser slot; C: Two cards share one slot. Answer: The RAID controller does not use a riser slot.

## Tests that only this twin has

`DellPowerEdgeR650/backend/tests/test_idea.py`.

## Open questions

- Check the limits marked "from memory" against Dell's current spec sheet.
- Illustrative, and labelled so: the three cards this buyer wants, and the what-if.
