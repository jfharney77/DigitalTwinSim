# PowerEdge R7515: one processor's 128 PCIe lanes feed 24 NVMe drives and two full-width cards

- **Twin:** [`DellPowerEdgeR7515/`](../DellPowerEdgeR7515/README.md) · **Family:** server · **Status:** built 2026-12-25
- **Nearest twin:** `DellPowerEdgeR7525`: two sockets, where half the lanes go to the processors' own links.

## The idea

The PowerEdge R7515 is a 2U server with one socket for a 2nd- or 3rd-generation AMD EPYC. Its idea is in the PCIe lanes: one EPYC offers 128 of them, where a two-socket Xeon server of the same years had 96 in all. Twenty-four NVMe drives at four lanes each take 96, and the last 32 feed two full-width cards. The ledger always adds to 128, and none of it depends on a second processor.

## What is known

| Fact | How it is known |
|---|---|
| Read from Dell: one processor between two memory banks, six fans, and the parts Dell labels | read from Dell; `sources.json` says how each page was read |
| Processor: 1 × AMD EPYC, up to 64 cores | from memory |
| Memory: 16 DDR4 slots, up to 2 TB | from memory |
| PCIe lanes: 128, all from one processor | from memory |
| Front drives: 24 × 2.5-inch or 12 × 3.5-inch | from memory |
| Power: two supplies, 750 to 1,600 W | from memory |
| Height: 2U | from memory |

## The picture

- **Inside the system**: [Dell's page](https://www.dell.com/support/manuals/en-us/poweredge-r7515/per7515_ism_pub/inside-the-system?guid=guid-596ff001-4545-48e9-868e-bed545953db3&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/per7515_ism_pub/images/GUID-8D0DF0B8-BD19-4A2A-A886-1CDD6E7ADF59-low.jpg), 828 x 773 pixels, front at an angle, 17 parts paired.

## The map

Front to rear: Drive bay, Backplane, Fan 1, Fan 2, Fan 3, Fan 4, Fan 5, Fan 6, Air shroud, DIMMs, The processor, System board, iDRAC9, PERC, Power supply, LOM card, Riser 1, BOSS card.

## The trace

Twelve shared power-on steps, then the `lanes` phase:

| Step | What happens | Ledger | Total |
|---|---|---|---|
| 1 | 128 lanes, one owner | 24 NVMe drives: 0; Cards: 0; Free: 128 | 128 lanes |
| 2 | Twenty-four drives take 96 | 24 NVMe drives: 96; Cards: 0; Free: 32 | 128 lanes |
| 3 | Two cards take the rest | 24 NVMe drives: 96; Cards: 32; Free: 0 | 128 lanes |
| 4 | Nothing on the far side | 24 NVMe drives: 96; Cards: 32; Free: 0 | 128 lanes |

128 lanes, always: 24 drives x 4 = 96, two cards x 16 = 32, none free.

## Components, builds and tour

- **Categories:** processors, memory, front drives, storage controllers, boot, networking, power supplies, management.
- **Builds:** *A fast storage node.* A film studio's editors read enormous files from a small cluster of these. *Software that charges by the socket.* A manufacturer's virtualization licence is priced per processor.
- **Signature step:** `one-socket-pays-for-everything`
- **Question:** Can one processor feed 24 NVMe drives and two x16 cards at full width? A: No: the drives would have to share lanes; B: Yes, with none left over; C: Only with a second processor fitted. Answer: Yes, with none left over.

## Tests that only this twin has

`DellPowerEdgeR7515/backend/tests/test_idea.py`.

## Open questions

- Check the limits marked "from memory" against Dell's current spec sheet.
- Illustrative, and labelled so: the split. It is arithmetic from AMD's lane count and the width of each device. How Dell routes individual lanes was not read, and the page says so in the engine's notes.
