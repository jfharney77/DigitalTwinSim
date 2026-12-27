# DellPowerEdgeR670

A twin of Dell's 1U two-socket Intel Xeon 6 rack server, about its **PCIe lane budget**. Every NVMe drive, riser slot and OCP card is wired to one processor's lanes, so an order decides which processor each device rides, whether each processor has the lanes for its share, and how much of a remote read has to cross between the processors. The trace builds one order (22 E3.S drives, Riser Config 5, two processors) to a lane map, runs a read through one network card, adds a second card on the other processor with Riser Config 6, and then stripes the data over every drive on that same hardware. A second card stops the crossing only if each card serves its own processor's drives.

Spec: `duet_claw_improvements/DCI-067-poweredge-r670-lane-budget-twin.md`.

## Start it

```bash
scripts/dev.sh DellPowerEdgeR670        # backend :8131, frontend :5304
```

Trace endpoint: `GET /api/lanes` (9 steps). Also `GET /api/order?front=20&rear=2&riser=rc5&sockets=2&nics=1&placement=striped` (any order on the same model; `sockets=1` lists the devices that would go dark; `placement` is `striped`, `aligned` or `local`, 404 if unknown, 422 for `local` with two cards), `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, prose with `?level=1..5`. The tour's signature step is `half-the-bytes-cross` (`#tour/half-the-bytes-cross`); the beat before it, `it-fits`, asks the reader to predict the share that crosses.

## The trace

| Step | Phase | Order | Lanes (demand / supply) | Per processor | Read |
|---|---|---|---|---|---|
| 0 | pick-chassis | 20 front + 2 rear E3.S | 88 / none | | |
| 1 | pick-riser | + Riser Config 5 | 136 / none | | |
| 2 | pick-cpus | + two Xeon 6 | 136 / 176 | 76, 60 | |
| 3 | map-lanes | the lane map | 136 / 176 | 76, 60 | |
| 4 | verdict | buildable | 136 / 176 | 76, 60 | |
| 5 | run-read | one OCP card on processor 0 | 136 / 176 | 76, 60 | 346.6 GB/s drives, 50 GB/s served, 25 GB/s (50%) across UPI |
| 6 | add-second-nic | Riser Config 6, a card on each processor, each serving its own drives | 152 / 176 | 76, 76 | 100 GB/s served, 0 across UPI |
| 7 | stripe-both | the same hardware, data striped | 152 / 176 | 76, 76 | 100 GB/s served, 50 GB/s (50%) across UPI |
| 8 | done | shows the aligned case | 152 / 176 | 76, 76 | 100 GB/s served, 0 across UPI |

## The model

All of it is in `backend/app/engine.py` (`devices`, `loads`, `buildable`, `flow`, `order`).

- **Lanes.** Demand on a processor is the sum of the lanes of the devices wired to it. An order is buildable when every fitted processor's demand is at most its 88 lanes and no device rides a processor that is not fitted. With one processor, the devices on processor 1 are listed by name as dark.
- **Link ceiling.** A PCIe 5.0 lane runs 32 GT/s with 128b/130b encoding, so x4 carries 32 x 4 x 128/130 / 8 = 15.754 GB/s each way; 22 drives, 346.6 GB/s. The spec wrote 346.5 from a rounded 15.75; the engine keeps the exact figure.
- **Read.** A remote read is served at no more than the cards' line rate and the link ceiling of the drives taking part. Crossing = served x the sum over cards of (the card's share of requests x the share of a request's drives on the other processor).
- **Placement.** `striped`: every read touches every drive and requests land on any card; with an even drive split half the bytes cross, with one card or two. `aligned`: each card serves only its own processor's drives; nothing crosses. `local`: the data is kept beside the only card; nothing crosses and the other processor's drives take no part (`idleDrives`). With one card, `aligned` and `local` are the same case. What a network stack must do to achieve `aligned` (steering each request to the near port) is not modelled.

What it does not capture: real drive speeds (below the link ceiling), protocol overhead, PCIe switches, memory bandwidth, UPI capacity, the front-I/O riser configurations, 2.5-inch chassis, and any measured throughput.

## Invariants (pytest)

`backend/tests/test_engine.py`: per-socket lane conservation (the per-socket demands sum to the order's); a buildable order never exceeds 88 lanes on any processor and has no dark devices, over every drive count, riser and socket count; the worked lane sums (136, 152, 76 and 60); the one-socket what-if names its dark devices; drives keep `socket=None` with an `unpublished` basis while slots carry a `third-party` one; the drive ceiling is the sum of link ceilings and the served rate is the lesser ceiling; striped crosses one half with one card and with two; aligned and local cross nothing; local lists the idle drives; crossing never exceeds served; no sentence says a second card alone stops the crossing; impossible orders are refused. Plus trace invariants, determinism, engine purity and a pinned digest. `test_tour.py` pins the signature step to the run-read trace step by label and checks its script quotes that step's numbers.

## How it differs from the other Xeon 6 and 1U twins

`DellPowerEdgeR770` (2U, same processors) is a DC-MHS power-on story. `DellPowerEdgeR570` is the one-socket Xeon 6 server whose lesson is cores against memory. `DellPowerEdgeR6725` (1U, AMD) is a cooling verdict from Dell's thermal tables. None of them models lanes or socket affinity; this one models nothing else.

## Sourced, third-party, assumed

**Sourced, read 2026-12-10** (`sources.json` has the claims per URL):

- Dell's US product page, https://www.dell.com/en-us/shop/ipovw/poweredge-r670: the 6787P (86 cores, 350 W) and 6780E (144 cores, 330 W); Riser Config 5, "Rear 2x16 FH Slots (Gen5), 1x8/x16 OCP Hot Aisle"; Riser Config 6, "Rear 2x16 LP Slots (Gen5), 1x16 OCP, 1x8/x16 OCP Hot Aisle"; E3.S up to 20 with "2xE3.S Rear Direct Drives (NVMe Gen5)"; default single 1,100 W PSU.
- Dell's UK product page, https://www.dell.com/en-gb/shop/ipovw/poweredge-r670: two Xeon 6 with up to 144 E-cores or 86 P-cores; 32 DDR5 slots, 8 TB, 6,400 MT/s; drive options; slots 1, 2 and 4 at the rear and 31 and 32 at the front; dimensions and weight.
- Intel's ark pages for the 6787P (https://www.intel.com/content/www/us/en/products/sku/241844/intel-xeon-6787p-processor-336m-cache-2-00-ghz/specifications.html) and the 6780E (https://www.intel.com/content/www/us/en/products/sku/240362/intel-xeon-6780e-processor-108m-cache-2-20-ghz/specifications.html): 88 PCIe 5.0 lanes, 2S, four UPI links, eight memory channels.

**Third-party, labelled so in the UI:** which processor each riser slot and OCP slot rides. Slot 1 on processor 1, slot 4 and the x8/x16 OCP slot on processor 0, and Riser Config 6's extra OCP slot on processor 1, from search excerpts of a reseller's copies of Dell's riser tables (https://expresscomputersystems.com/products/dell-poweredge-r670-riser-configuration-rc5 and https://expresscomputersystems.com/products/dell-poweredge-r670-riser-configuration-rc6; the pages themselves returned HTTP 429). An OCR copy of Dell's German manual on ManualsLib shows the same table shape, with processors numbered 0 and 1, but its text was too scrambled to quote.

**The twin's assumptions, labelled as such:** four lanes per drive (Dell's R470 page lists both Gen5 x2 and x4 E3.S options, so this is a choice); which processor each drive rides (half on each; `socket=None` keeps the gap visible); no PCIe switch on the backplane; the OCP slot fitted at x16; one 2 x 200 GbE card at 50 GB/s.

**Not found:** Dell's Installation and Service Manual pages loaded as empty shells ("Data is not available for the Topic"), and the manual PDF, technical guide and spec sheet returned HTTP 403, so the bay-to-processor wiring, per-bay lane width and any backplane switch could not be read. Whether Dell sells a one-processor R670 is not stated in the pages read; the one-socket order is a what-if.

No photographs: none are licensed.
