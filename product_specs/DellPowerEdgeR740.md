# PowerEdge R740: the boot card is on a riser under the lid, so replacing a boot drive costs a shutdown, an open lid and a second power-on

- **Twin:** [`DellPowerEdgeR740/`](../DellPowerEdgeR740/README.md) · **Family:** server · **Status:** built 2026-12-25
- **Nearest twin:** `DellPowerEdgeR750`, its successor, where every row of the same ledger is zero.

## The idea

The PowerEdge R740 is Dell's 14th-generation two-socket 2U server, from 2017: two Xeon Scalable processors, 24 DDR4 slots on six channels each, and PCIe Gen3. Both power supplies sit in one rear corner. Its boot mirror is an ordinary card on a riser, so the ledger here counts what replacing one of its drives costs in time switched off. The R750 twin does the same job for nothing.

## What is known

| Fact | How it is known |
|---|---|
| Read from Dell: where the parts are, including that the boot card is not reachable from outside in Dell's figure | read from Dell; `sources.json` says how each page was read |
| Processors: 2 × Xeon Scalable, up to 28 cores each | from memory |
| Memory: 24 DDR4 slots, up to 3 TB | from memory |
| Front drives: 16 × 2.5-inch or 8 × 3.5-inch | from memory |
| Expansion: up to 8 PCIe Gen3 slots | from memory |
| Boot: BOSS card, two M.2 drives, under the lid | from memory |
| Power: two supplies, 495 to 2,400 W | from memory |
| Height: 2U | from memory |

## The picture

- **Inside the system**: [Dell's page](https://www.dell.com/support/manuals/en-us/oth-r740/per740_ism_pub/inside-the-system?guid=guid-f95c16ad-8559-4dbe-96aa-f2c61da09fe0&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/per740_ism_pub/images/GUID-3867CDAC-53C6-468B-B0D3-B144B3C7F80E-low.jpg), 826 x 804 pixels, front on the left, 23 parts paired.

## The map

Front to rear: Drive bay, Backplane, Expander, Fan 1, Fan 2, Fan 3, Fan 4, Fan 5, Fan 6, DIMMs, CPU 2, CPU 2, DIMMs, CPU 1, CPU 1, PERC, iDRAC9, Riser 3, Power supply, BOSS card, Network card (NDC), Riser 2, System board, Riser 1.

## The trace

Twelve shared power-on steps, then the `service` phase:

| Step | What happens | Ledger | Total |
|---|---|---|---|
| 1 | One boot drive fails | Shutting down: 0; Lid off, card out: 0; New drive in, lid on: 0; Powering on again: 0 | 0 s |
| 2 | Shut down to reach it | Shutting down: 240; Lid off, card out: 0; New drive in, lid on: 0; Powering on again: 0 | 240 s |
| 3 | Lid off, card out | Shutting down: 240; Lid off, card out: 360; New drive in, lid on: 0; Powering on again: 0 | 600 s |
| 4 | New drive in, lid on | Shutting down: 240; Lid off, card out: 360; New drive in, lid on: 240; Powering on again: 0 | 840 s |
| 5 | The whole power-on again | Shutting down: 240; Lid off, card out: 360; New drive in, lid on: 240; Powering on again: 182 | 1,022 s |
| 6 | Mirror copied again | Shutting down: 240; Lid off, card out: 360; New drive in, lid on: 240; Powering on again: 182 | 1,022 s |

The same four rows as the R750, in seconds with the server off. The last row is this machine's own power-on, summed from the trace, not typed.

## Components, builds and tour

- **Categories:** processors, memory, front drives, storage controllers, boot, networking, power supplies, cooling, management.
- **Builds:** *One of eight in a virtual machine cluster.* A university runs eight R740s as one cluster, so any of them can be emptied and switched off. *One server that does everything.* A small clinic has a single R740 for its records, its files and its phones.
- **Signature step:** `boot-drive-under-the-lid`
- **Question:** Which line will be the largest in the ledger of time switched off? A: Reaching the part: cords, lid, riser, card; B: The second power-on, memory training included; C: Copying the mirror to the new drive. Answer: Reaching the part: cords, lid, riser, card.

## Tests that only this twin has

`DellPowerEdgeR740/backend/tests/test_idea.py`.

## Open questions

- Check the limits marked "from memory" against Dell's current spec sheet.
- Illustrative, and labelled so: the minutes for shutting down, sliding the server out, opening it and changing the drive.
