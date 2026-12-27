# PowerEdge R740xd: drives go in three places, and the four over the processors are the ones the fans answer for

- **Twin:** [`DellPowerEdgeR740xd/`](../DellPowerEdgeR740xd/README.md) · **Family:** server · **Status:** built 2026-12-25
- **Nearest twin:** `DellPowerEdgeR740`: the same board with one place for drives.

## The idea

The PowerEdge R740xd is the storage version of the R740: the same board, with 3.5-inch drives in three places. Twelve go in the front, four on a tray above the processors and two in a cage at the rear, eighteen in all. The ledger counts bays; the trace shows what each place asks of the fans.

## What is known

| Fact | How it is known |
|---|---|
| Read from Dell: the tray over the processors and the rear cage, in Dell's figure of the machine | read from Dell; `sources.json` says how each page was read |
| Drive bays (3.5-inch): 12 front + 4 middle + 2 rear = 18 | from memory |
| Processors: 2 × Xeon Scalable | from memory |
| Memory: 24 DDR4 slots, up to 3 TB | from memory |
| All-flash option: up to 24 × 2.5-inch NVMe at the front | from memory |
| Power: two supplies, 495 to 2,400 W | from memory |
| Height: 2U | from memory |

## The picture

- **Mid tray and rear cage**: [Dell's page](https://www.dell.com/support/manuals/en-us/poweredge-r740xd/per740xd_ism_pub/inside-the-system?guid=guid-00f928f9-b389-4317-950f-3666b64f69e9&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/per740xd_ism_pub/images/GUID-3BF94F4E-9B46-4CAD-BA7F-F4A065B30AE3-low.jpg), 826 x 804 pixels, front on the left, 18 parts paired.

## The map

Front to rear: Front drives, Backplane, Expander, Fan 1, Fan 2, Fan 3, Fan 4, Fan 5, Fan 6, Mid drive tray, DIMMs, CPU 2, CPU 2, DIMMs, CPU 1, CPU 1, Mid backplane, PERC, iDRAC9, BOSS card, Network card (NDC), Power supply, Rear backplane, Rear drives, System board, Riser 1.

## The trace

Twelve shared power-on steps, then the `fill` phase:

| Step | What happens | Ledger | Total |
|---|---|---|---|
| 1 | Twelve at the front | Front bay: 12; Tray over the processors: 0; Rear cage: 0 | 12 drives |
| 2 | Four over the processors | Front bay: 12; Tray over the processors: 4; Rear cage: 0 | 16 drives |
| 3 | Two at the back | Front bay: 12; Tray over the processors: 4; Rear cage: 2 | 18 drives |
| 4 | Every bay at work | Front bay: 12; Tray over the processors: 4; Rear cage: 2 | 18 drives |

Bays by place (12 front, 4 middle, 2 rear), counted once each. Every drive adds the same watts wherever it sits; only the fan speed depends on where.

## Components, builds and tour

- **Categories:** processors, memory, drive locations, storage controllers, boot, networking, power supplies, management.
- **Builds:** *A backup server that fills every bay.* A regional hospital keeps 60 days of nightly backups on one server. *An all-flash node that leaves the middle empty.* A software-defined storage cluster built from fast drives.
- **Signature step:** `drives-in-three-places`
- **Question:** Which location will raise the fan speed the most? A: The front twelve, being the most drives; B: The middle four, being in the processors' air; C: The rear two, in the warmest air. Answer: The middle four, being in the processors' air.

## Tests that only this twin has

`DellPowerEdgeR740xd/backend/tests/test_idea.py`.

## Open questions

- Check the limits marked "from memory" against Dell's current spec sheet.
- Illustrative, and labelled so: 8 W a drive and every fan percentage. The bay counts are from memory.
