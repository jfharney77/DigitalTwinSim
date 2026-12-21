# DellProMaxGB300 — deskside Grace Blackwell workstation digital twin

Same architecture as the other twins in this repo, applied to the **Dell Pro
Max with GB300**: a deskside AI workstation built on the NVIDIA GB300 Grace
Blackwell Ultra Desktop Superchip — a 72-core Grace CPU (Arm Neoverse V2) with
496 GB of LPDDR5X and a Blackwell Ultra GPU with 252 GB of HBM3e, joined by
NVLink-C2C (900 GB/s, cache-coherent), with a ConnectX-8 SuperNIC
(2 × 400 Gb/s), a 1,600 W supply and Dell's MaxCool liquid loop. Dell
announced it at GTC in March 2025 and began shipping it to select customers in
March 2026 ("first OEM to ship", Dell's release).

The one idea: **one coherent memory.** The CPU's LPDDR5X and the GPU's HBM3e
form a single 748 GB cache-coherent address space, so a model larger than the
GPU's HBM is mapped once and runs with no explicit host-to-device copy and no
PCIe crossing between CPU memory and GPU memory. The hero counter,
`explicitCopiesGb`, exists to be zero. It is the deliberate counterpoint to
`DellProMaxPlus/` (weights cross PCIe exactly once into a discrete card's
memory) and to any PCIe GPU workstation (which must stream whatever does not
fit). The copy is honest about the limit: HBM3e (7.1 TB/s) is still about
eighteen times faster than LPDDR5X (396 GB/s), so placement matters for speed,
not for correctness or fit.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{DeskView,AnatomyPage,
           CatalogPage,UseCasePage,InferenceControls,InferenceCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8049 background, frontend :5222
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8049`. Trace endpoint is
  `GET /api/inference` returning `InferenceResponse`. Pages: `/` (trace),
  `#anatomy`, `#components`, `#usecases`, `#tour`, `#tour/<stepId>`, plus
  `#phase=<name>` / `#step=N` deep links.

Phases: `off → power → post → boot → map → prefill → decode → sustained`.

Key invariants (enforced in `backend/tests/`):

- **Zero explicit copies** — `explicitCopiesGb` is 0 on every step (the model
  field is constrained to zero as well).
- **Reach is set by the platform** — `coherentMemoryGb` is 0 until POST
  trains both pools and the C2C link, then exactly 748 (496 + 252), before any
  model exists.
- **The model is larger than HBM and resident anyway** — from the map on, the
  illustrative ~480 GB model sits 220 GB in HBM3e and 260 GB in LPDDR5X, each
  share within its pool, and the placement never changes.
- **Read once** — `storageReadGb` jumps to the model size at the map and never
  grows.
- **Reading the model off disk is the longest stage** (unique max
  `cycleCost`) — coherence removes the copy after the read, never the read.
- **PCIe is quiet while tokens flow** — no PCIe-row region lights during
  prefill/decode/sustained; the GPU, both memories and the link do.
- **The CPU's memory works for the GPU while the CPU rests** — LPDDR5X lit,
  Grace cores dark, during generation.
- **Data moves as loads, not copies** — `c2cGbps` is nonzero exactly during
  generation and never above LPDDR5X's 396 GB/s.
- **Placement matters for speed, not fit** — the LPDDR5X share is ~20% of each
  token's bytes and ~82% of its time; an all-LPDDR5X placement still runs,
  about four times slower (`decode_rate()` in `engine.py`).
- **DC power stays under the supply's 1,600 W output** and peaks at prefill; coolant moves
  before silicon draws power.
- **Geometry carries the lesson** — one address-space band is the only shape
  spanning both memories; the memories are drawn in proportion to capacity;
  NVLink-C2C sits between the chips; PCIe sits below the superchip, never
  between its halves.

The signature tour step is `one-address-space` (trace cursor 4, the map).

Honest labels: capacities, bandwidths, the 20 PFLOPS FP4 figure (Dell's), the
1,600 W supply and the configuration are sourced; the model, its placement,
tokens/s, wattages and timings are illustrative. NVIDIA's March 2025
announcement quoted 784 GB (up to 288 GB HBM3e); the shipping specification is
748 GB (252 GB HBM3e), which this twin uses. Dell's spec lists Ubuntu Pro 24.04
LTS with NVIDIA AI Developer Tools; hands-on coverage called it DGX OS. Dell's
MaxCool "five times more efficient" and "up to 1 trillion parameters" are
Dell's claims.

## What the wall has to deliver (TI-013, `GET /api/circuits`)

The supply's 1,600 W is what it delivers; the wall delivers more. The trace's
`powerWatts` is declared DC load, and `wallWatts` is that over an estimated 92%
efficiency (`backend/app/circuits.py`). The trace page draws a gauge per
circuit, with a slider for other equipment on the same breaker.

| Load | DC | Wall | at 120 V | 15 A (1,440 W) | 20 A (1,920 W) | 230 V 16 A (2,944 W) |
|---|---|---|---|---|---|---|
| Supply at its rating | 1,600 W | 1,739 W | 14.5 A | over | fits | fits |
| Prefill, the peak | 1,450 W | 1,576 W | 13.1 A | over | fits | fits |
| Decode, sustained | 1,150 W | 1,250 W | 10.4 A | fits, 190 W spare | fits | fits |

The 15 A verdicts hold for any efficiency from 88% to 96%. Estimates: the
efficiency, a power factor of 1, and every trace wattage. The 80% continuous
limit is the US code's rule, applied to 230 V only as a cautious assumption.
Dell's Canadian store page lists a US power cord rated 125 V, 20 A; no
published maximum input current for the machine was found. These are ratings
and arithmetic, not electrical advice.

- NVIDIA, DGX Station ("1,600 W | 20A circuit required") — listed below.
- Dell, Pro Max with GB300 store page, Canada — https://www.dell.com/en-ca/shop/cty/pdp/spd/dell-pro-max-fct6263-desktop
- EEPower, the 125% continuous-load rule — https://eepower.com/technical-articles/national-electrical-code-basics-sizing-and-protecting-branch-circuit-conductors/

## Fill the HBM by bytes read per token (DCI-154, `GET /api/placement`)

`backend/app/placement.py` decides the placement the engine set by hand.
Decode time is linear in the bytes read from each pool, so the best placement
fills HBM3e in order of **read density** (bytes read per token per byte
stored): the dense layers and the KV cache have density 1, a routed expert has
the router's pick rate. That is a fractional knapsack; the greedy fill is
optimal, and `tests/test_placement.py` checks it against brute force. The
trace page's "Fill the HBM by bytes read per token" panel picks a context and
where the KV cache lives, and can draw the two memories' contents on the map.
The trace itself is unchanged.

| Context | KV cache | Experts in HBM | tokens/s, KV in HBM3e | tokens/s, KV in LPDDR5X |
|---|---|---|---|---|
| none | 0 | 212 GB | 64.8 | 64.8 |
| 8k | 0.8 GB | 211.2 GB | 63.8 | 53.2 |
| 32k | 3.2 GB | 208.8 GB | 61.1 | 34.6 |
| 128k | 12.8 GB | 199.2 GB | 52.3 | 14.4 |
| 320k | 32 GB | 180 GB | 40.5 | 6.7 |

With the engine's 32 GB of HBM kept free. With none kept free: 72.5 tokens/s
at no context, and 57.3 against 14.8 at 128k. With a flat router (s = 0, the
worst case): 44.2 against 13.8 at 128k. The hottest expert left in LPDDR5X has
density about 0.013, so the KV cache outranks it about 75 to 1.

- **Estimates, all labelled in the app:** 8 GB of dense layers; 256 experts in
  472 GB with 7 GB of routed reads per token; the router's Zipf exponent
  (0.312, fitted so the engine's own 12 + 3 GB split is the best placement at
  zero context, not measured); 0.1 MB of KV cache per token. For the order of
  magnitude: DeepSeek-V3's published config has 256 routed experts and an
  MLA cache of 61 layers × (512 + 64) values, about 0.07 MB per token at
  16-bit.
- **Limits:** the twin shows the best placement; a runtime that pages its KV
  cache may not let anyone pin it. Popularity shifts with the prompt, so the
  fixed Zipf law is a mean. `ACHIEVED_FRACTION` applies to both pools alike.
  `decode_tps()` is the engine's `decode_rate()` without its integer cut, so
  zero context reads 64.8 here and 64 in the trace.

Sources:

- Dell, Pro Max with NVIDIA AI developer page — https://www.dell.com/en-us/learn/lp/dell-pro-max-nvidia-ai-dev
- Dell, Pro Max with GB300 (FCT6263) tech specs — https://www.dell.com/en-us/shop/desktop-computers/spd/dellpromaxwithgb300fct6263
- Dell newsroom, first to ship a GB300 desktop (March 16, 2026) — https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~03~dell-technologies-first-to-ship-nvidia-gb300-desktop-for-autonomous-ai-agents-with-nvidia-openshell.htm
- Dell, GTC announcement (March 18, 2025) — https://investors.delltechnologies.com/news-releases/news-release-details/dell-technologies-accelerates-enterprise-ai-innovation-pc-data
- NVIDIA, DGX Station — https://www.nvidia.com/en-us/products/workstations/dgx-station/
- HotHardware, Dell Pro Max GB300 hands-on — https://hothardware.com/news/dell-pro-max-gb300-hands-on
- ServeTheHome, DGX Station systems available — https://www.servethehome.com/nvidia-dgx-station-systems-available-at-last-gb300-gb200-workstations-for-your-desktop/
- DeepSeek-AI, DeepSeek-V3 config.json (256 routed experts, 61 layers, kv_lora_rank 512, qk_rope_head_dim 64; read 2026-12-10 for DCI-154) — https://huggingface.co/deepseek-ai/DeepSeek-V3/raw/main/config.json

Cross-references: `DellProMaxPlus/` (the discrete-card counterpoint),
`DellPowerEdgeXE9712/` (the rack-scale GB300 NVL72 this machine's
architecture matches), `GPU/` (decode is its memory-bound roofline regime),
`DellPowerSwitchSN6000/` and `DellQuantumX800/` (where ConnectX-8 usually
lives), `DellIR7000/` (liquid cooling at facility scale).

## Where the 240-second load comes from (DCI-279, `GET /api/load`)

The trace's map stage reads 480 GB in 240 s, which is 2.0 GB/s. That is the
pace of a loader that maps the file and faults it in a page at a time. It is
not the pace of the drives. `backend/app/load.py` (pure) makes the load a small
model:

    load seconds = model size / min(drive layout rate, loader rate) + 220 GB / 900 GB/s

| Loader and layout | Rate | 480 GB takes | Set by | Longest wait before the first token |
|---|---|---|---|---|
| Memory-mapped, page faults (the trace) | 2.0 GB/s | 240.2 s | the loader | the load, 240 s |
| Parallel reads, one drive | 11.4 GB/s | 42.3 s | one drive | the boot, 90 s |
| Parallel reads, four drives striped | 45.6 GB/s | 10.8 s | four drives | the boot, 90 s |

Peak LPDDR5X is the system's 16 GB, plus the weights placed there, plus the
page cache the loader still holds: 276 GB for every loader that drops pages
once they are copied, 496 GB (the whole pool, nothing to spare) for the
page-fault loader that keeps them, and 756 GB, which does not fit, for a
buffered parallel reader that keeps them. A direct reader holds no cache.

- **Sourced (Dell's product page, read 2026-12-19):** four 4 TB M.2 2280 PCIe
  **Gen5** x4 TLC self-encrypting drives, configured RAID 1 on SSD1 and SSD2
  and no RAID on SSD3 and SSD4. NVIDIA's DGX Station page says "4x M.2 Gen 5
  Slots". The catalog and the map said Gen4 until this pass.
- **Arithmetic:** a Gen5 x4 link carries 32 GT/s x 4 x 128/130 = 15.75 GB/s.
- **Estimates:** one drive's sequential read (12 GB/s; Dell names no drive
  model), the page-fault pace (2.0 GB/s, chosen to reproduce the trace), 95 %
  efficiency for parallel readers, 16 GB kept by the system. The four-drive
  stripe is a what-if, not Dell's configuration.
- **The spec's figures** assumed Gen4 x4 drives at 7.0 GB/s: about 72 s from
  one drive and 18 s from four. `tests/test_load.py` pins those beside the
  Gen5 ones; the lesson holds on either.

The default row is the trace, so `/api/inference` and its golden digest do not
move; the route serves all twelve rows and the panel under the circuit check
picks one. The trace's own map-step text still says the read is the longest
stage "off even very fast drives" at level 1: it is left as it was to keep the
default trace byte-identical, and the panel and the storage catalog entry
carry the correction. Frontend tests: `cd frontend && npm test`.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
