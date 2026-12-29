# PowerSwitch SN5610: lends one jammed port far more than its share of the buffer, and takes it back when more ports jam

- **Twin:** [`DellPowerSwitchSN5610/`](../DellPowerSwitchSN5610/README.md) · **Family:** network · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** the proposed `DellPowerSwitchZ9864F` has the same 64 ports at the same speed, and a buffer of nearly the same size cut into two halves. The two make a pair. `PhysicsFabric` already has the sum for a shared buffer, and this twin should agree with it.

## The idea

When two servers send to a third at the same moment, the packets that cannot leave yet wait in the switch's buffer. The SN5610 has one buffer of 160 MB for all 64 ports. A port that jams on its own may take a large part of it, so a short pile-up is held and nothing is dropped. The same generosity is the catch. Each further port that jams shrinks what the first may keep. In a buffer cut in two, the first port starts with less, but trouble in the other half never reaches it.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 64 x 800 GbE in OSFP cages, two 25 GbE ports, 51.2 Tb/s, 2U; "fully shared 160 megabyte" packet buffer | read from Dell's data sheet, summarised, on a reseller's site ([data sheet](https://cdn.blueally.com/netsolutionworks/datasheets/powerswitch-sn5610-spec-sheet.pdf)) |
| "a fully shared and monolithic packet buffer across all ports" | read from Dell, summarised, for the SN5600 with the same chip ([data sheet](https://www.delltechnologies.com/asset/en-us/products/networking/technical-support/nvidia-spectrum-sn5600-datasheet.pdf)) |
| At most 256 ports: a cage splits in two or in four | read from the same data sheet and from NVIDIA, summarised ([introduction](https://networking-docs.nvidia.com/sn5000hw/introduction)) |
| Four supplies, 2+2; five fans, N+1; 200 to 240 V | read from Dell's data sheet, summarised |
| 900 W typical with copper cables, 2.08 kW with 64 optical modules | read from NVIDIA, summarised ([specifications](https://networking-docs.nvidia.com/sn5000hw/specifications)) |
| A queue may grow while it is smaller than a set number (alpha) times the free buffer. Alpha runs from 1/128 to 64 | read from NVIDIA, summarised, in the guide to an older network OS for this family ([shared buffers](https://networking-docs.nvidia.com/onyxum/3103100/shared-buffers)) |
| Alpha of 1 on every port, all 160 MB in one pool, and which ports jam | illustrative |
| Sold by Dell through its sales desk, no price shown | read from Dell, summarised ([shop](https://www.dell.com/en-us/shop/ipovw/powerswitch-sn5610)) |

## The picture

- **Port side and supply side:** NVIDIA's introduction page above has a figure of each for the SN5610. They are NVIDIA's pictures, not Dell's.
- **Dell's shop page** has one view from above and to the left.
- **Dell's manual** for the family is a PDF on dl.dell.com, listed on [the support page](https://www.dell.com/support/product-details/en-us/product/nvidia-spectrum-sn5600/resources/manuals). It could not be opened from here.

The addresses come from those pages; the pictures were not looked at. Whether NVIDIA's may be shown live the way Dell's are has to be settled first. Do not copy them.

## The map

Front to rear: 64 cages in two rows, two small ports, **switch chip with one buffer drawn as a single tank**, control board, five fans, four supplies. Beside the tank, in outline, **the same tank with a wall down the middle**. The parts in bold carry the idea. A cage has two looks: flowing, jammed.

## The trace

After its own start-up, a phase named `lend`. **Ledger:** MB of buffer: held by the first jammed port, held by the others, free. The total is 160 on every step. Beside it: what the first port would hold if the tank had a wall and the others were behind it, and how long the first port's share lasts when two 800G senders aim at it.

| Step | What happens | First / others / free (MB) | With a wall | Lasts |
|---|---|---|---|---|
| 1 | Nothing is waiting | 0 / 0 / 160 | 0 | - |
| 2 | One port jams and is lent as much as is left free | 80 / 0 / 80 | 40 | 0.8 ms |
| 3 | Two more jam. All three settle at the same share | 40 / 80 / 40 | 40 | 0.4 ms |
| 4 | Seven are jammed | 20 / 120 / 20 | 40 | 0.2 ms |
| 5 | Six clear, and the first gets its share back | 80 / 0 / 80 | 40 | 0.8 ms |

Step 2 makes the claim: one port alone holds 80 MB, where an equal share for 64 ports is 2.5, and twice what a divided buffer could give it. Step 4 is the cost: with seven jammed, the wall would have served the first port better.

## Components, builds and tour

- **Categories:** cages and split cables, optics and their heat, the shared buffer and alpha, pause and marking for lossless traffic, network OS, supplies and feeds, fans and airflow, the SN5600D and SN5400 beside it.
- **Builds:** A storage network where a few ports jam now and then, which gains from one pool. A GPU cluster where many ports jam at once by design, which must slow the senders and cannot count on the buffer.
- **Signature step:** `one-tank-for-every-port`
- **Question:** One port jams and may hold as much as is left free, out of 160 MB. How much does it hold? A: 2.5 MB, its 1/64 share. B: 80 MB. C: 160 MB. Answer: B.

## Tests that only this twin has

- First, others and free add to 160 on every step.
- With n jammed ports and alpha a, each holds 160 x a / (1 + n x a). The trace must match, and match `PhysicsFabric`.
- The first port's share never grows when another port jams.
- With the wall, the first port's share does not change with the jams on the other side.

## Open questions

- The alpha Dell's SONiC uses by default on this switch, and how much of the 160 MB is set aside before sharing starts. Both change the numbers and not the shape.
- The rule for sharing was read for an older system of the same chip family. Confirm it for this one.
- Whether the Z9864F's halves are shared the same way inside each half. One unofficial source says that buffer is a single pool, and Dell's spec sheet says two halves.
- Operating temperature: the data sheet says up to 40 °C, NVIDIA's page 35 °C.
