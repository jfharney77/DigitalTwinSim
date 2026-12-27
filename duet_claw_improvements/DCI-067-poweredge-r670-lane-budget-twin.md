# DCI-067 PowerEdge R670 twin: twenty-two NVMe drives in 1U, and which processor's PCIe lanes each one rides

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-06

## Summary

A new twin for the **Dell PowerEdge R670**, Dell's current 1U, two-socket
Intel Xeon 6 rack server. Its one idea is the **PCIe lane budget**: every
NVMe drive, riser slot and OCP NIC is wired to one processor's lanes, so the
order you build decides which devices are live, which socket each one hangs
off, and how much traffic must cross between sockets. The trace walks one
order from chassis and riser choice to a lane map, then runs a read workload
and shows where the bytes go: twenty-two drives can read several times what
the network card can send, and a NIC on one socket serving drives on the
other pays a socket-to-socket hop for every byte.

## Motivation

The repo models the R770 (2U, same processor family) as a DC-MHS power-on
story and the R6725 (1U, AMD) as a cooling verdict. Neither shows lanes,
although the R760 and R770 twins' catalog prose mentions "drives on PCIe
lanes straight to the CPU" more than once. The R670 is the natural place to
make that concrete: it packs up to 20 front E3.S drives plus 2 rear E3.S
drives into 1U, beside two Gen5 x16 slots and one or two OCP slots. The
question a buyer actually asks ("can I have all the drives *and* the second
OCP card *and* one processor?") is a lane question, and the answer is
arithmetic the twin can show.

## Confirmed on dell.com (2026-12-06)

Read from Dell's US product page, "Dell PowerEdge R670 Rack Server"
(`dell.com/en-us/shop/dell-poweredge-servers/poweredge-r670-rack-server/spd/poweredge-r670/...`),
stored copy with page metadata last modified 10/26/26, which shows **Add to
Cart** and a starting price of **$25,798.99**. Summarised, not verbatim:

- 1U, two-socket rack server; 24 Intel Xeon 6 processor options (6 Efficient,
  18 Performance); the highest listed is the Xeon 6 Performance 6787P,
  86 cores, 350 W.
- 6400 MT/s RDIMMs in 16, 32, 64, 96 and 128 GB sizes (slot count and
  maximum memory not stated on the page).
- 2.5-inch chassis with up to 8 or 10 drives; E3.S chassis with up to 8, 16
  or 20 drives; one E3.S option adds 2 rear direct E3.S NVMe Gen5 drives.
- Default riser "Riser Config 5": 2 rear x16 full-height Gen5 slots plus one
  x8/x16 OCP slot. Alternate "Riser Config 6": 2 x16 low-profile Gen5 slots
  plus an extra x16 OCP slot.
- PSUs from 800 W to 1500 W, plus 1400 W −48 VDC; default single 1100 W
  (1+0), 1+1 offered.
- Air cooling with standard or high-performance fans; liquid cooling offered
  as an option.

From Intel's product page for the Xeon 6 6787P (read the same day, stored
copy): **88 PCIe 5.0 lanes**, 2S scalability, 4 UPI links, 8 memory channels,
350 W.

**Not confirmed, and must not be invented:** how many lanes each drive bay
gets (x4 direct, x2, or through a PCIe switch), which socket each bay, slot
and OCP connector hangs off, whether a one-processor R670 is sold and what it
disables, the DIMM slot count, the lane count of the 6700E (Efficient)
parts, and which NICs Dell offers in the OCP slots. The spec requires reading
the R670 Installation and Service Manual and technical guide for these
before any engine number rests on them.

## Current state

- Neither branch models an R670. It appears only in `DellPERC13`'s support
  matrix text (`catalog.py`, `anatomy.py`) as a server the front PERC fits.
- `DellPowerEdgeR770/` (2U, Xeon 6) is the closest twin by processor;
  `DellPowerEdgeR6725/` is the closest by chassis height; `DellPowerEdgeR570/`
  is the one-socket Xeon 6 twin. None has a lane or socket-affinity model.
- `scripts/new_twin.py` scaffolds a twin from a template with ports and
  registries; `DellPowerEdgeR570` is a suitable template.

## Proposed design

### Data

```python
class Device(CamelModel):
    id: str                  # "bay-07", "slot-1", "ocp-a", "rear-bay-1"
    kind: Literal["nvme", "slot", "ocp"]
    lanes: int               # from Dell's guide; x4 for direct NVMe if confirmed
    socket: int | None       # 0 or 1; None until confirmed (drawn grey)
    via_switch: str | None   # switch id if bays share an upstream port

class LaneMap(CamelModel):
    chassis: str             # "e3s-20+2", "e3s-16", "2.5in-10", ...
    riser: Literal["rc5", "rc6"]
    sockets: int             # 1 or 2 (1 only if Dell sells it)
    lanes_per_socket: int    # 88, sourced per processor family
    devices: list[Device]
```

### The lane budget (pure functions in `lanes.py`)

- `demand(socket) = Σ lanes of devices wired to that socket` (switch-attached
  bays count their switch's upstream width once).
- An order is **buildable** when `demand(s) ≤ lanes_per_socket − reserved(s)`
  for each populated socket, where `reserved` holds lanes Dell assigns to
  onboard devices (BOSS, iDRAC link) per the guide.
- With one socket, devices wired to socket 1 are **dark**; the twin lists
  them by name rather than refusing silently.

### Where the bytes go (`flow.py`)

A read workload of `R` GB/s spread over the live drives:

- Drive-side ceiling: `Σ min(drive_GBps, link_GBps(lanes))`, with
  `link_GBps(x4 Gen5) = 32 GT/s × 4 × 128/130 ÷ 8 = 15.75 GB/s` per
  direction (arithmetic from the PCIe 5.0 line rate and encoding).
- Network ceiling: the OCP NIC's line rate (a configurable illustrative
  value until Dell's NIC list is read; for 2 × 200 GbE, 50 GB/s).
- Cross-socket share: bytes from drives on socket `s'` leaving through a NIC
  on socket `s ≠ s'` cross UPI. With drives split evenly across two sockets
  and one NIC, half of every served byte crosses. The twin reports
  `cross_socket_GBps` and the fraction, and contrasts a second OCP NIC on
  the other socket (Riser Config 6), which brings the crossing share to zero
  for socket-local placement.

Worked example (illustrative wiring, every drive x4 direct, drives split
11/11, one 2 × 200 GbE NIC on socket 0): drive-side ceiling
22 × 15.75 = 346.5 GB/s; network ceiling 50 GB/s; the box serves at most
50 GB/s remotely, about one seventh of what its drives can read, and half of
that, 25 GB/s, crosses UPI. Lane demand for Riser Config 5: 22 × 4 + 2 × 16 +
16 = 136 of 176 lanes; Riser Config 6: 152 of 176. With one 88-lane socket
neither fits, so roughly half the devices would go dark. Every number in this
paragraph except the drive count, slot widths and 88 lanes per socket is an
assumption the guide must settle.

### Trace

Phases: `pick-chassis`, `pick-riser`, `pick-cpus`, `map-lanes` (each device
lights on its socket), `verdict` (buildable / dark devices listed),
`run-read` (bytes animate from drives to NIC, crossing traffic drawn on the
UPI link), `add-second-nic` (Riser Config 6 counterfactual), `done`.

### Views

`LaneView.tsx`: the 1U box seen from above, two sockets in the middle, drive
bays along the front, riser and OCP at the rear; each device tinted by its
socket, dark devices hatched, a lane meter per socket (demand against 88),
and the UPI link drawn with a width proportional to crossing traffic.

## Implementation steps

1. Read the R670 Installation and Service Manual (system board, drive
   backplane and riser sections) and the technical guide; record every lane
   and socket assignment in `sources.json` with page numbers. If a bay's
   socket is not published, leave `socket=None` and draw it grey.
2. Confirm the Xeon 6 Efficient parts' lane counts on Intel's pages, and
   whether Dell sells a one-processor R670.
3. Scaffold: `python3 scripts/new_twin.py DellPowerEdgeR670 --template
   DellPowerEdgeR570`; clear the placeholder tests by replacing every
   template claim.
4. Write `lanes.py` and `flow.py` with tests: lane conservation per socket,
   one-socket dark list, crossing share 0 with socket-local NICs and ½ with
   one NIC and even drive split, drive-side ceiling equal to the sum of link
   ceilings.
5. Write the trace, `LaneView`, catalog, use cases (a scale-out storage node,
   a database node, a two-NIC AI data node) and tour.
6. Golden digests, contrast check, browser pass in four modes.

## Acceptance criteria

- Every product figure in the twin cites Dell's page, manual or guide, or
  Intel's page; nothing in "Not confirmed" above appears as fact.
- Lane demand per socket never exceeds supply in a buildable order; dark
  devices are listed by name in one-socket orders (if Dell sells them).
- The crossing share and drive-versus-network ratio are computed, labelled
  as the twin's model, and match the test fixtures.
- The twin's README says how it differs from the R770, R570 and R6725 twins.

## Effort estimate with reasoning

**L (1 to 2 days).** The scaffold is quick; the time goes into reading
Dell's manual for the lane map (the whole twin rests on it), two small pure
models with tests, one new view and the usual catalog, tour and checks.

## Risks

- Dell's documents may not publish bay-to-socket wiring. Then the twin shows
  socket affinity only where documented and says so; the lane-count and
  network-ceiling lessons still stand.
- If the 20-bay backplane uses a PCIe switch, per-drive x4 bandwidth is
  oversubscribed upstream; the model handles it through `via_switch`, but the
  worked example's 346.5 GB/s would fall.
- Spec-sheet PDFs have returned 403 to automated reads; read the HTML manual
  pages or have John supply the PDFs.

## Status history

- 2026-12-06: Proposed. Dell's R670 US product page (Add to Cart, metadata
  last modified 10/26/26, stored copy) and Intel's 6787P page read the same
  day; the lane and bandwidth arithmetic computed, not taken from Dell.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
