# PowerEdge R750: the boot drives are in a card that slides out of the back, so replacing one costs no time off

- **Twin:** [`DellPowerEdgeR750/`](../DellPowerEdgeR750/README.md) · **Family:** server · **Status:** built 2026-12-25
- **Nearest twin:** `DellPowerEdgeR740`, its predecessor, which does the same repair with the server off. The two keep the same ledger rows.

## The idea

The PowerEdge R750 is Dell's 15th-generation two-socket 2U server, from 2021: two 3rd-generation Xeon Scalable processors, 32 DDR4 slots and PCIe Gen4. It sits between the R740 and the R760. Its one idea is in the rear wall: the BOSS-S2 boot card is hot-plug from outside, so replacing a failed boot drive costs no downtime. The R740 twin does the same job on a card under the lid and counts what it costs.

## What is known

| Fact | How it is known |
|---|---|
| Read from Dell: that the boot card is labelled at the rear of the machine (callout names are quoted in the picture list) | read from Dell; `sources.json` says how each page was read |
| Processors: 2 × 3rd-gen Xeon Scalable, up to 40 cores each | from memory |
| Memory: 32 DDR4 slots, up to 8 TB | from memory |
| Front drives: 24 × 2.5-inch or 12 × 3.5-inch | from memory |
| Expansion: up to 8 PCIe Gen4 slots | from memory |
| Boot: BOSS-S2, two M.2 drives, rear hot-plug | from memory |
| Power: two supplies, 800 to 2,400 W | from memory |
| Height: 2U | from memory |

## The picture

- **Inside the system**: [Dell's page](https://www.dell.com/support/manuals/en-us/poweredge-r750/per750_ism_pub/inside-the-system?guid=guid-86215914-c63d-48ee-9978-9eb22ee2149c&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/per750_ism_pub/images/GUID-D84468AA-3809-4124-9470-60552547E06A-low.jpg), 1500 x 1950 pixels, front at the bottom, 19 parts paired.

## The map

Front to rear: Drive bay, Backplane, Front PERC, Fan 1, Fan 2, Fan 3, Fan 4, Fan 5, Fan 6, Air shroud, DIMMs, CPU 2, CPU 2, DIMMs, CPU 1, CPU 1, System board, iDRAC9, Riser 4, PSU 2, Riser 3, OCP network card, Riser 2, BOSS-S2 boot card, Riser 1, PSU 1.

## The trace

Twelve shared power-on steps, then the `service` phase:

| Step | What happens | Ledger | Total |
|---|---|---|---|
| 1 | One boot drive fails | Shutting down: 0; Lid off, card out: 0; New drive in, lid on: 0; Powering on again: 0 | 0 s |
| 2 | Out through the back | Shutting down: 0; Lid off, card out: 0; New drive in, lid on: 0; Powering on again: 0 | 0 s |
| 3 | New drive in | Shutting down: 0; Lid off, card out: 0; New drive in, lid on: 0; Powering on again: 0 | 0 s |
| 4 | Mirror copied again | Shutting down: 0; Lid off, card out: 0; New drive in, lid on: 0; Powering on again: 0 | 0 s |

Four rows of time with the server off: shut down, open and reach the part, swap it, start again. On this machine all four are zero. The R740 keeps the same four rows and they are not zero; `twinkit/tests/test_poweredge.py` holds the pair together.

## Components, builds and tour

- **Categories:** processors, memory, front drives, storage controllers, boot, networking, power supplies, cooling, management.
- **Builds:** *A branch office with no maintenance window.* A hospital branch runs its systems on two servers nobody is allowed to stop during the day. *A database that fills the front with NVMe.* An online shop's order database wants every front bay for data and cannot restart in December.
- **Signature step:** `boot-drive-out-the-back`
- **Question:** What does replacing the failed boot drive take on the R750? A: Shut the host down, open the lid and pull a card from a riser; B: Slide it out through the rear wall with the host running; C: Reinstall the operating system from a backup. Answer: Slide it out through the rear wall with the host running.

## Tests that only this twin has

`DellPowerEdgeR750/backend/tests/test_idea.py`.

## Open questions

- Check the limits marked "from memory" against Dell's current spec sheet.
- Illustrative, and labelled so: how long the swap takes and the replacement scene. That a BOSS-S2 can be replaced with the system running is from memory of Dell's documentation.
