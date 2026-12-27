# DellPowerEdgeR770AP

A twin of Dell's 2U two-socket PowerEdge R770AP on Intel Xeon 6 6900-series P-core processors. Its one idea: **the AP buys channels, not capacity.** Each socket has twelve DDR5 channels and the board gives each channel one slot, so every slot is a channel and the ceiling is 24 DIMMs, 3 TB. Per socket the bandwidth ceiling is 1.5 times the R770's. The cores grew 1.49 times with it, so per core the AP is where the R770 was.

Spec: `duet_claw_improvements/DCI-137-poweredge-r770ap-channels-not-capacity.md`.

## Start it

```bash
scripts/dev.sh DellPowerEdgeR770AP        # backend :8126, frontend :5299
```

Trace endpoint: `GET /api/memory` (23 steps). Also `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, all with `?level=1..5`. The tour's signature step is `per-socket-not-per-core` (`#tour/per-socket-not-per-core`); the beat before it, `every-slot-is-a-channel`, asks the reader to predict the per-core figure.

## The trace

| Step | Phase | What happens | Ceiling a socket | Delivered (socket 1) |
|---|---|---|---|---|
| 0 | off | empty board | 0 | 0 |
| 1 to 3 | populate | 8, 16, 24 x 128 GB: 4, 8, 12 channels a socket | 204.8, 409.6, 614.4 GB/s | 0 |
| 4 | train | 24 channels at 6,400 MT/s: 614.4 GB/s a socket, 4.80 a core (R770: 409.6, 4.76) | 614.4 | 0 |
| 5 | stream | triad-like kernel on one core | 614.4 | 12.0 (estimate) |
| 6 to 21 | scale | 8 to 128 cores in eights; flat from 48 cores | 614.4 | 96.0 to 491.52 |
| 22 | mrdimm-ghost | dashed counterfactual: MRDIMM 8,800, 844.8 GB/s a socket, 6.60 a core | 614.4 (unchanged) | 491.52 (unchanged) |

Beside the trace the response carries `table` (the per-socket and per-core table), `estimates` and `roofline`.

## The two parallel roofs

Under the trace a log-log chart draws one socket's roofline for the R770, the R770AP and, dashed, the AP with MRDIMM 8800. At equal all-core clocks the AP socket is about 1.5 times the R770 socket at every arithmetic intensity: 1.50 on the slope (12 channels against 8) and 1.49 on the flat (128 cores against 86).

| Roof | Flat, GFLOP/s | Slope, GB/s | Ridge, FLOP/byte |
|---|---|---|---|
| R770 | 5,504 | 327.68 | 16.80 |
| R770AP | 8,192 | 491.52 | 16.67 |
| R770AP with MRDIMM 8800 (not sold by Dell) | 8,192 | 675.84 | 12.12 |

One slider moves the intensity and reads out "AP socket / R770 socket"; a second moves the R770's clock from 1.5 to 3.0 GHz as a what-if (at 3.0 GHz the flat roofs meet, 0.99). Applying the 2.0 GHz estimate to the R770's 86-core part is an assumption: that part's AVX-512 clock was not read. The efficiency cancels in the ratio; the clock does not. A roofline says nothing about latency or traffic between sockets. The roofs come from `memory.rooflines()`; the drawing arithmetic is `frontend/src/rooflineMath.ts` (`npm test`).

## The model (`backend/app/memory.py`)

- `peak_gbps(channels, mts) = channels x mts x 8 / 1000`; `per_core(channels, mts, cores)` is that over the cores.
- `delivered_gbps(n) = min(n x b_core, eta x peak)`; the knee is `eta x peak / b_core`, about 41 cores a socket on the estimates below.
- `ridge_flop_per_byte = peak_gflops / (eta x peak)`, with `peak_gflops = cores x AVX clock x 32 FP64 FLOP a cycle` (two FMA units x 8 lanes x 2).
- `capacity_tb(dimm_gb) = 24 x size / 1024`, refused above Dell's 3 TB.

| | Channels | Peak GB/s a socket | Cores | GB/s a core |
|---|---|---|---|---|
| R770 (the R770 twin's figures) | 8 | 409.6 | 86 | 4.76 |
| R770AP (Dell's figures) | 12 | 614.4 | 128 | 4.80 |
| R770AP with MRDIMM 8800 (Intel lists it; Dell's page does not) | 12 | 844.8 | 128 | 6.60 |

What the model does not capture: latency, NUMA effects between the sockets, the processor's sub-NUMA clustering, real STREAM results, lower-core 6900-series parts (which would raise GB/s a core), and power beyond an even split of TDP.

## Invariants (pytest)

- `test_memory.py`: the table above, exactly; the MRDIMM row is a counterfactual that cites Intel and says Dell's page lists RDIMM only; 1.5 times a socket and 1.008 times a core; 24 x 128 GB = 3 TB and a larger module is refused; delivered never exceeds eta x peak, never falls with cores and is flat past the knee; the triad is below the ridge; every estimate is flagged in the module and listed here; module purity.
- `test_roofline.py`: ridges 16.80, 16.67 and 12.12; the AP/R770 ratio stays between 1.48 and 1.51 from 0.01 to 100 FLOP/byte; the copy is leveled; the frontend's fixture equals the served roofline.
- `test_engine.py`: trace invariants, determinism and purity; `dimmsPerChannel` is 0 or 1 everywhere and 1 with `channelsPopulated` 24 and 3 TB at full population; the trained step's 614.4, 1,228.8, 4.80, 4.76 and 1.008; the ghost step changes no build counter and is the only counterfactual; delivered is flat from 48 to 128 cores; the ceiling grows with every channel filled; prose quotes only its step's numbers; the R770 figures still match the R770 twin's text.
- `test_anatomy.py`: 24 equal slots with equal gaps (no pairs), each socket flanked by its own twelve; stats carry the ceiling and the MRDIMM omission.
- `test_tour.py`: the signature step's `trace_cursor` is the `train` step by label, and its script quotes that step's numbers; the question's correct choice is the per-core figure.

## Sourced, estimated, illustrative, unpublished

**Sourced, read on 2026-12-10** (`sources.json`):

- Dell, R770AP product page (US): two Xeon 6 6900-series P-core processors with up to 128 cores; 24 DDR5 DIMM slots; RDIMM; up to 6400 MT/s; RDIMM 3 TB; up to 16 x 2.5-inch Gen5 NVMe (245.76 TB) or 32 x E3.S Gen5 NVMe (491.52 TB); BOSS-N1 DC-MHS; PERC H975i Front DC-MHS; up to five x16 Gen5 slots (2, 3, 5, 7, 9); up to two OCP 3.0; up to six hot-swap fans; 1500, 1800, 2400 and 3200 W Titanium supplies; 86.80 x 482.00 x 802.40 mm with bezel, 29.30 kg. The page names no processor model, no DIMM size, and no MRDIMM.
- Intel, Xeon 6980P specifications: 128 cores, 2.0 GHz base, 3.2 GHz all-core turbo, 500 W TDP, 504 MB cache, 12 memory channels, DDR5 6400 and MRDIMM 8800, 96 PCIe lanes, two AVX-512 FMA units.
- The R770 row: the DellPowerEdgeR770 twin's engine text (16 channels, 32 slots, up to 6,400 MT/s) and README (up to 86 P-cores).

**Estimated** (flagged `ESTIMATE` in `memory.py`, served by `GET /api/memory` as `estimates`):

| Name | Value | Why it is an estimate |
|---|---|---|
| `B_CORE_GBPS` | 12.0 GB/s | Bandwidth one core pulls alone; no vendor figure was read |
| `ETA` | 0.80 | Sustained share of peak for a triad-like kernel; no vendor figure |
| `AVX_CLOCK_GHZ` | 2.0 GHz | Intel publishes base and all-core turbo, not an all-core AVX-512 clock; the base stands in |
| `processor_watts` | TDP x cores / 128 | An even split of the 500 W TDP over cores; illustrative |

The knee's position (about 41 cores) moves with the first two; that a knee exists does not.

**Illustrative:** the fill order on the populate steps (4, 8, then 12 channels a socket); the 128 GB module (Dell's 3 TB over 24 slots; Dell names no size); the slot labels A1 to A12 and B1 to B12 and their six-either-side placement; the three use cases.

**Unpublished or not opened:**

- Dell's R770AP spec sheet PDF returned HTTP 403 and was not read; nothing rests on it. No R770AP technical guide or installation manual was found, so Dell's population rules, speed at full population and thermal restrictions for 500 W parts in air are not stated. The twin states none.
- Dell lists no processor models for the R770AP on the page read, so the twin models only the 128-core ceiling Dell states, which matches Intel's 6980P. The spec asked for a picker over Dell-listed parts; there is no Dell list to pick from.

**Differences from the spec:** the spec's anatomy drew the R770's eight lanes of two slots as a ghost on the map; this twin puts the R770 in the per-socket table and the trace instead. The trace endpoint is `/api/memory`. Steps are 23, with the populate phase in three steps of four channels a socket rather than one per channel.

No photographs: none are licensed.
