# DDR5DIMM

A digital twin of one 64 GB DDR5 registered DIMM, the memory module that the server twins fill their slots with. It follows the module from slot power to its first cache lines, and makes one claim: **one module is two channels.** The board hands the module 12 V and the module's own PMIC makes the 1.1 V DRAM rail. Behind one shared RCD the module is two independent 40-bit subchannels, and each one returns a whole 64-byte cache line in a 16-beat burst. Two subchannels double the cache lines in flight. They do not double the peak: a DDR5-5600 module's 44.8 GB/s is what any 64-bit bus carries at 5600 MT/s.

The server twins (`DellPowerEdgeR6615`, `DellPowerEdgeR6715`, `DellPowerEdgeR770AP` and others) treat a DIMM as a slot and a capacity. This twin opens the module.

## Start it

```bash
scripts/dev.sh DDR5DIMM        # backend :8175, frontend :5348
```

## Pages

- **Two subchannels** (default): the trace, a burst-lane panel for your own request stream (`#stream=<mts>/<lines>/<percent on A>`) and the counters. `#scenario=ddr4` puts the same cache line on a DDR4-3200 RDIMM, and `#scenario=one-sided` sends 1,024 lines to subchannel A only.
- **Inside the module**: the module's front face at its 133 x 31 mm outline. The chip positions are logical: subchannel A left of the RCD, B right of it.
- **Components & options**, **Use cases**, and **Guided tour** (`#tour`, signature beat `#tour/one-module-two-channels`).

## API

| Route | What it answers |
|---|---|
| `GET /api/burst[?scenario=]` | The trace: `first-cache-line` (default), `ddr4`, `one-sided`; 404 for an unknown id |
| `POST /api/module` | `{mts, lines, shareOnA}`: burst time, each subchannel's busy time, delivered and peak GB/s |
| `GET /api/options`, `/api/scenarios`, `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour` | As in every twin |

## Invariants (pytest)

- Two subchannels have exactly the peak of one 64-bit bus at every speed bin: `2 x 32 bits = 64 bits`.
- A DDR5 subchannel needs twice the beats of a 64-bit bus for one line (BL16 against BL8), so per line it is slower. Two lines move at once.
- ECC is a quarter of the data on a DDR5 RDIMM (8 bits per 32) and an eighth on DDR4 (8 per 64).
- No data moves before the PMIC rail exists and the SPD hub and RCD have been visited. The DRAM rail is made on the module for DDR5 and on the board for DDR4.
- A request stream finishes when its busier subchannel does. It gets the full peak only when the split is exactly even, and never less than half.
- The signature beat `one-module-two-channels` is the `two-at-once` trace step: two lines in flight in the same 2.857 ns.

## Sourced, arithmetic and not read

**Sourced.** Summaries of two Rambus pages, read 2026-12-21 (`sources.json`):

- two subchannels of 40 bits, 32 data and 8 ECC, against DDR4's 72-bit bus;
- BL16 moving 64 bytes a burst, against DDR4's BL8;
- the 12 V PMIC on the DIMM and the 1.1 V VDD it distributes;
- the SPD hub on I3C, and two temperature sensors;
- one RCD shared by both halves;
- launch at 4800 MT/s;
- dies up to 64 Gb.

**Arithmetic.** Every bandwidth, burst time and byte count follows by multiplication: MT/s x bits / 8, 16 / MT/s. So does the 40-device count of a 2Rx4 module with 16 Gb dies: 2 subchannels x 2 ranks x (8 data + 2 ECC). None of it is a measurement. Refresh, bank conflicts, read-write turnaround and the controller's scheduling all take a share of the peak, and the twin does not model any of them.

**Not read.** JEDEC's JESD79-5C page, Micron's DDR5 pages and Kingston's overview all refused the fetch on 2026-12-21. These come from them and are labelled in `backend/app/product.py`:

- the 5600 and 6400 MT/s speed bins;
- DDR4-3200;
- DDR4's 1.2 V;
- the 288-pin edge.

The twin builds no headline on them. It leaves out what it could not check: VPP, the on-die ECC codeword, bank and bank-group counts, and refresh intervals.

**Illustrative.** The 64 GB 2Rx4 module, and the three request streams on the use-case page. Which address bits pick a subchannel is the memory controller's choice. No processor's mapping is modelled.
