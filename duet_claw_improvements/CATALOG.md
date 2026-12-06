# Duet Claw improvement catalog

A running list of recommended improvements to DigitalTwinSim, kept up to date
by a scheduled Claude run every four hours. Each run first re-checks every open
item (anything Proposed, In progress or Suspended) against the code and moves
unfinished work to the top, then adds five new items. Of each five, at least one
is a visual improvement, at least one is a Dell product the repo does not yet
model, and at least one is a deep-reasoning task that will consume a lot of
tokens.

Every item has its own spec in this directory, named `DCI-NNN-short-slug.md`.

## Legend

- **Category:** Visual, New product, Intelligence, Other.
- **Priority:** P1 (do next), P2 (soon), P3 (when convenient).
- **Status:** Proposed, In progress, Implemented, Suspended, Declined.
- **Effort:** S under 2 hours, M 2 to 6 hours, L 1 to 2 days, XL 3 or more days.
  Items marked **Deep reasoning** need long, token-heavy design and verification
  passes (hundreds of thousands of tokens), not just typing time.

## Catalog

| ID | Title | Category | Priority | Status | Effort | Added | Spec |
|---|---|---|---|---|---|---|---|
| DCI-003 | Lane afterglow on the GPU die view | Visual | P1 | Proposed | M | 2026-12-04 | [spec](DCI-003-lane-afterglow.md) |
| DCI-016 | Draw the roofline in the GPU twin's Counters panel | Visual | P1 | Proposed | M | 2026-12-04 | [spec](DCI-016-gpu-roofline-chart.md) |
| DCI-005 | Tile-size and double-buffer autotuner | Intelligence | P1 | Proposed | M | 2026-12-04 | [spec](DCI-005-tile-autotuner.md) |
| DCI-007 | Per-node fill gauges in the PowerScale cluster view | Visual | P1 | Proposed | M | 2026-12-04 | [spec](DCI-007-powerscale-node-fill-gauges.md) |
| DCI-021 | Draw the credit ledger on the Quantum-X800 fabric map | Visual | P1 | Proposed | M | 2026-12-04 | [spec](DCI-021-quantum-x800-credit-ledger.md) |
| DCI-026 | Phasor rose and neutral current in PhysicsRackPower's PhaseMeters | Visual | P1 | Proposed | M | 2026-12-04 | [spec](DCI-026-rack-power-phasor-and-neutral.md) |
| DCI-031 | Coupling gauges on PhysicsAIFactory's FactoryView: the lines carry the numbers | Visual | P1 | Proposed | M | 2026-12-04 | [spec](DCI-031-factory-coupling-gauges.md) |
| DCI-036 | Draw PhysicsCDU's heat exchanger as two counterflowing streams | Visual | P1 | Proposed | M | 2026-12-05 | [spec](DCI-036-cdu-hx-counterflow-drawing.md) |
| DCI-041 | Draw the two busbars' copper to scale in NvidiaKyber800VDC's PathView | Visual | P1 | Proposed | M | 2026-12-05 | [spec](DCI-041-kyber-busbar-cross-section.md) |
| DCI-046 | Draw the rebuild's reads on PhysicsME5's ArrayView: RAID 6 reads every drive, RAID 10 reads one | Visual | P1 | Proposed | M | 2026-12-05 | [spec](DCI-046-me5-rebuild-read-fan-in.md) |
| DCI-051 | Draw today's bytes through PhysicsDataDomain's PipelineView: the stream narrows where dedupe and compression remove it | Visual | P1 | Proposed | M | 2026-12-05 | [spec](DCI-051-datadomain-pipeline-byte-stream.md) |
| DCI-056 | Draw the copies and the air gap on PhysicsResilience's ResilienceView: which copies are still clean, and when the gate opens | Visual | P1 | Proposed | M | 2026-12-05 | [spec](DCI-056-resilience-copy-shelf-and-gap-gate.md) |
| DCI-061 | Light PhysicsDisplay's MonitorView zones from a picture: which zones the content lights, the floor glow, and the halo around a bright object | Visual | P1 | Proposed | M | 2026-12-06 | [spec](DCI-061-display-zones-lit-by-a-scene.md) |
| DCI-012 | Synchronous-training pace model: the slowest GPU sets the step | Intelligence | P1 | Proposed | XL, **Deep reasoning** (~300k to 600k tokens) | 2026-12-04 | [spec](DCI-012-sync-training-pace-model.md) |
| DCI-002 | PowerEdge R6715 twin: one socket, 1U, and the second DIMM per channel | New product | P1 | Proposed | L | 2026-12-04 | [spec](DCI-002-poweredge-r6715-twin.md) |
| DCI-025 | Golden trace digests: a refactor cannot quietly change a twin's story | Other | P2 | In progress | L | 2026-12-04 | [spec](DCI-025-golden-trace-digests.md) |
| DCI-018 | A real counterflow heat exchanger for PhysicsCDU, and the lessons re-derived on it | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-04 | [spec](DCI-018-cdu-counterflow-heat-exchanger.md) |
| DCI-023 | Flash write amplification: why a full array writes slower and wears faster | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-04 | [spec](DCI-023-flash-write-amplification.md) |
| DCI-028 | Thermal-cycling fatigue: how a training job's stalls wear the GPU's solder | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-04 | [spec](DCI-028-thermal-cycling-fatigue.md) |
| DCI-033 | The FEC cliff: a physical link-health model that predicts the gray link before it bites | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-04 | [spec](DCI-033-fec-cliff-link-health.md) |
| DCI-038 | DCQCN and PFC: a fluid model that says when incast pauses the fabric | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-05 | [spec](DCI-038-dcqcn-pfc-incast-model.md) |
| DCI-043 | Energy storage on the 800 V bus: a training job's power swing, and how much capacitor, supercapacitor and battery keeps it off the grid | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-05 | [spec](DCI-043-dc-bus-storage-power-swing.md) |
| DCI-048 | ECMP collisions from first principles: the fabric's three imbalance guesses become balls in bins | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-05 | [spec](DCI-048-ecmp-collisions-from-first-principles.md) |
| DCI-053 | The fingerprint index from first principles: summary vector, locality cache and fragmentation replace PhysicsDataDomain's ingest knee | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-05 | [spec](DCI-053-datadomain-fingerprint-index-model.md) |
| DCI-058 | Which DIMM to replace: DRAM fault modes read from correctable-error addresses, and the odds of an uncorrectable error | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-05 | [spec](DCI-058-dram-fault-modes-and-ue-risk.md) |
| DCI-063 | Where "battery health" comes from: calendar and cycle aging of a laptop pack under Dell's charge modes, so PhysicsClient's health slider becomes an output | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-06 | [spec](DCI-063-laptop-battery-aging-charge-modes.md) |
| DCI-013 | Spinning fans, loaded PSUs and wake rings on the PowerMax chassis view | Visual | P2 | Proposed | M | 2026-12-04 | [spec](DCI-013-powermax-live-fans-and-psus.md) |
| DCI-014 | Operand fetch counter on the A and B panels | Visual | P2 | Proposed | M | 2026-12-04 | [spec](DCI-014-operand-fetch-counter.md) |
| DCI-010 | Air heat field and on-map throttle margins for the R760 thermal map | Visual | P2 | Proposed | M | 2026-12-04 | [spec](DCI-010-r760-heat-field.md) |
| DCI-034 | What the Triton batch delay actually buys: GPU time per request against p99 | Intelligence | P2 | Proposed | M | 2026-12-04 | [spec](DCI-034-triton-batch-delay-frontier.md) |
| DCI-039 | NIM's KV cache from tokens: how much shorter "a shorter context" is | Intelligence | P2 | Proposed | M | 2026-12-05 | [spec](DCI-039-nim-kv-cache-context-fit.md) |
| DCI-049 | A MIG placement planner: which tenant mixes fit, and the request order that strands a GPU | Intelligence | P2 | Proposed | M | 2026-12-05 | [spec](DCI-049-mig-placement-planner.md) |
| DCI-054 | Who pays for PhysicsMX7000's fans: the shared fan watts billed to the sleds that caused them | Intelligence | P2 | Proposed | M | 2026-12-05 | [spec](DCI-054-mx7000-fan-bill-per-sled.md) |
| DCI-055 | Keep or replace: the carbon break-even for swapping a working laptop for a more efficient one, in PhysicsLifecycle | Intelligence | P2 | Proposed | M | 2026-12-05 | [spec](DCI-055-lifecycle-carbon-replacement-breakeven.md) |
| DCI-064 | Fan noise from the fan laws in PhysicsClient: 50·log10 of speed, added to the room as energy | Intelligence | P2 | Proposed | M | 2026-12-06 | [spec](DCI-064-client-fan-noise-from-fan-laws.md) |
| DCI-065 | PSU hot spare in the R760 thermal twin: one supply carries the light load, the other sleeps | Intelligence | P2 | Proposed | M | 2026-12-06 | [spec](DCI-065-r760-psu-hot-spare.md) |
| DCI-004 | Predictive fan and PSU failure in iDRAC | Intelligence | P2 | Proposed | L | 2026-12-04 | [spec](DCI-004-idrac-predictive-failure.md) |
| DCI-009 | AI factory balancer for idle GPUs | Intelligence | P2 | Proposed | L | 2026-12-04 | [spec](DCI-009-ai-factory-balancer.md) |
| DCI-019 | Shared-memory bank conflicts and the one-column padding fix | Intelligence | P2 | Proposed | L | 2026-12-04 | [spec](DCI-019-shared-memory-bank-conflicts.md) |
| DCI-024 | Wave quantization in the GPU twin: when the tiles do not fill the SMs | Intelligence | P2 | Proposed | L | 2026-12-04 | [spec](DCI-024-gpu-wave-quantization.md) |
| DCI-029 | An L2 cache and tile launch order in the GPU twin | Intelligence | P2 | Proposed | L | 2026-12-04 | [spec](DCI-029-gpu-l2-tile-order.md) |
| DCI-040 | Pipeline-parallel training step on two dies: microbatches, the bubble and the slow stage | Intelligence | P2 | Proposed | L | 2026-12-05 | [spec](DCI-040-gpu-pipeline-parallel-mlp.md) |
| DCI-044 | Fused attention in the GPU twin: the score matrix that never leaves the chip, and when that saves traffic | Intelligence | P2 | Proposed | L | 2026-12-05 | [spec](DCI-044-gpu-fused-attention.md) |
| DCI-045 | Speculative decoding in the GPU twin: a draft model buys tokens with idle arithmetic | Intelligence | P2 | Proposed | L | 2026-12-05 | [spec](DCI-045-gpu-speculative-decoding.md) |
| DCI-052 | PowerProtect Data Domain DD6410 in PhysicsDataDomain: the licence fills before the disks do | New product | P2 | Proposed | M | 2026-12-05 | [spec](DCI-052-powerprotect-dd6410-appliance.md) |
| DCI-011 | PowerEdge T160 twin: one of everything, so every fault is downtime | New product | P2 | Proposed | L | 2026-12-04 | [spec](DCI-011-poweredge-t160-twin.md) |
| DCI-006 | PowerScale F910 twin: a denser node that cannot join the old pool | New product | P2 | Proposed | L | 2026-12-04 | [spec](DCI-006-powerscale-f910-twin.md) |
| DCI-017 | Dell Pro Plus Earbuds (EB525) twin: one pair of ears, eight hosts | New product | P2 | Proposed | L | 2026-12-04 | [spec](DCI-017-pro-plus-earbuds-twin.md) |
| DCI-022 | Dell Pro P 27 Conferencing Monitor (P2726DEB) twin: the call lives in the monitor | New product | P2 | Proposed | L | 2026-12-04 | [spec](DCI-022-pro-p27-conferencing-monitor-twin.md) |
| DCI-027 | PowerEdge R570 twin: one Xeon 6 socket, and the binding constraint moves | New product | P2 | Proposed | L | 2026-12-04 | [spec](DCI-027-poweredge-r570-twin.md) |
| DCI-032 | PowerEdge R960 twin: four sockets, one memory, and most of it is remote | New product | P2 | Proposed | L | 2026-12-04 | [spec](DCI-032-poweredge-r960-twin.md) |
| DCI-037 | PowerEdge XE7740 twin: eight 600 W cards or sixteen 75 W ones, in one air-cooled 4U box | New product | P2 | Proposed | L | 2026-12-05 | [spec](DCI-037-poweredge-xe7740-twin.md) |
| DCI-042 | PowerEdge R6725 twin: two 500 W processors in 1U, and the processor decides whether the box needs liquid | New product | P2 | Proposed | L | 2026-12-05 | [spec](DCI-042-poweredge-r6725-twin.md) |
| DCI-047 | PowerScale H710 and A310 twin: the same sixty disks, half the processor, and the file keeps its path | New product | P2 | Proposed | L | 2026-12-05 | [spec](DCI-047-powerscale-h710-a310-twin.md) |
| DCI-057 | PowerEdge HS5610 twin: a cloud-scale 1U server you service from the cold aisle, and the one step that still sends you round the back | New product | P2 | Proposed | L | 2026-12-05 | [spec](DCI-057-poweredge-hs5610-cold-aisle-service-twin.md) |
| DCI-062 | Dell UltraSharp 40 Curved Thunderbolt Hub Monitor (U4025QW) as PhysicsDisplay's third panel: a 140 W hub at 28 V, and a 5K2K stream one DisplayPort link cannot carry raw | New product | P2 | Proposed | L | 2026-12-06 | [spec](DCI-062-ultrasharp-40-u4025qw-panel-class.md) |
| DCI-015 | Same product, same number: a cross-twin fact consistency check | Other | P2 | Proposed | L | 2026-12-04 | [spec](DCI-015-cross-twin-fact-check.md) |
| DCI-020 | Settle the eight NVIDIA traces their own sources undercut | Other | P2 | Proposed | L | 2026-12-04 | [spec](DCI-020-nvidia-trace-verdicts.md) |
| DCI-030 | Units that check themselves: dimensional analysis for the physics engines | Other | P2 | Proposed | L | 2026-12-04 | [spec](DCI-030-physics-units-check.md) |
| DCI-035 | A contrast check for text drawn on the diagrams' own fills | Other | P2 | Proposed | M | 2026-12-04 | [spec](DCI-035-svg-label-contrast-check.md) |
| DCI-050 | Which lessons hinge on a guess: a sensitivity sweep over every estimated constant | Other | P2 | Proposed | L | 2026-12-05 | [spec](DCI-050-estimate-sensitivity-sweep.md) |
| DCI-060 | Ask the twin: check that every number an answer quotes is in the step it cites | Other | P2 | Proposed | M | 2026-12-05 | [spec](DCI-060-ask-the-twin-number-grounding.md) |
| DCI-059 | Which tour questions mislead a class: first answers in the progress file, with difficulty, discrimination and the winning wrong answer | Other | P2 | Proposed | L | 2026-12-05 | [spec](DCI-059-tour-question-item-analysis.md) |
| DCI-001 | Die thermal network with leakage and throttling | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 800k tokens) | 2026-12-04 | [spec](DCI-001-die-thermal-network.md) |
| DCI-008 | Durability model: MTTDL and the odds of data loss | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~500k to 1M tokens) | 2026-12-04 | [spec](DCI-008-durability-mttdl-model.md) |

Rows are in build order: items waiting to be built first, highest priority
first. DCI-025 is In progress (John's `bf67a14` pins the NVIDIA twins'
happy paths by digest); it heads the P2 rows because finishing it is cheaper
than starting it was. Nothing is Implemented, Suspended or Declined.

## Next to build

The Visual set has landed on `add-ai-factory-twins` (`aef1dbd`), so no item
waits on it any more.

- **DCI-003:** write the `useLaneHeat` hook and blend its heat into
  `DieView`'s lane fill, keeping the new `MapFrame` region props.
- **DCI-016:** add the pure `roofline_points()` and optional
  `Summary.tile_points` in `GPU/backend/app/engine.py` with their tests, then
  draw the chart with twin-ui's chart components.
- **DCI-005:** write `tune.py` (the pure sweep over tile size and double
  buffering) with its tests.
- **DCI-007:** add `node_used_tb` to the PowerScale engine with its sum and
  spread invariants, then draw the gauges on the new `ClusterView`.
- **DCI-021:** add `LinkState` and `link_states` to the Quantum-X800
  backend with the three credit rules as tests, then draw them in
  `FabricView.tsx` from the shared palette.
- **DCI-026:** add `neutral_amps` to the PhysicsRackPower engine with the
  `cmath` phasor-sum test, then draw the rose in `PhaseMeters`.
- **DCI-031:** write the pure `couplings(state)` helper with its three
  fixtures, then replace `FactoryView`'s four dashed lines with gauges.
- **DCI-036:** write the pure `hxStreams()` helper in
  `PhysicsCDU/frontend/src/hx.ts`, then draw the two gradient channels and
  end-gap brackets in `LoopView`'s `hx` region.
- **DCI-041:** write the pure `crossSections(state)` helper in
  `NvidiaKyber800VDC/frontend/src/crossSection.ts` with its 20.4/78.6 mm
  test, then draw the to-scale inset in `PathView`.
- **DCI-046:** add `rebuild_target`, `rebuild_replaces` and
  `rebuild_reads` to the PhysicsME5 engine with the 22-reads and one-partner
  tests, then draw the fan-in layer in `ArrayView`.
- **DCI-051:** add `todays_unique_logical_tb` and `todays_stranded_tb` to
  the PhysicsDataDomain engine with the four byte identities as tests, then
  draw the narrowing bands on `PipelineView`'s arrows.
- **DCI-056:** emit `repo_shelf`, `vault_shelf` and `next_sync_in_h` from
  the lists PhysicsResilience's engine already keeps, with the four count
  and age invariants, then draw the shelves and the gate in
  `ResilienceView`.
- **DCI-061:** write `PhysicsDisplay/frontend/src/scenes.ts` (four scenes,
  `zonePeaks()`, the monotone `pickDriven()`) with its Vitest cases, then
  paint the picture and halo layers in `MonitorView`.
- **DCI-012:** write the pace math up as `PhysicsCompute/spec_pace.md` and get
  it reviewed; the `mean_clamp` throughput line is the bug it fixes.
- **DCI-002:** settle the R6715's maximum memory from Dell's documents, then
  scaffold from the R7725 twin.

P2 items, in table order:

- **DCI-025 (In progress):** fold the twenty hand-rolled `_digest`
  helpers from `bf67a14` into one `twinkit.golden.digest()`, re-pin those
  twins with it, then write `scripts/golden.py` on top.
- **DCI-018:** write `PhysicsCDU/spec_entu.md` from the spec's tables and get
  John's pick of where the flagship lesson moves.
- **DCI-023:** write `PhysicsStorage/spec_flash_wear.md` and the seeded
  `gc_sim.py` check of the closed form before touching the engine.
- **DCI-028:** write `PhysicsCompute/spec_fatigue.md` and the pure
  `fatigue.py` (rainflow, closed form, damage) with the worked-number tests.
- **DCI-033:** write `docs/spec_linkphy.md` with the IEEE 802.3 sources and
  settle the 200 Gb/s-lane question, then `twinkit/linkphy.py` against the
  spec's table.
- **DCI-038:** write `PhysicsFabric/spec_rocecc.md` with the DCQCN papers'
  defaults re-checked, then `rocecc.py` and the discrete check pinned to the
  spec's table.
- **DCI-043:** write `NvidiaKyber800VDC/spec_swing.md` with the τ identity
  and the cascade derivations, then `twinkit/swing.py` with both tables
  pinned against the discrete simulation.
- **DCI-048:** write `PhysicsFabric/spec_ecmp.md` with the EGF proof and the
  table, then `ecmp.py` pinned to it before touching the labs.
- **DCI-053:** write `PhysicsDataDomain/spec_index.md` with the SISL
  derivation and the FAST 2008 figures re-checked, then `index_model.py`
  pinned to the spec's miss-rate table.
- **DCI-058:** write `DellIDRAC/spec_memfault.md` with the DDR5 device
  organisation, each platform's ECC coverage and the field-study rates
  cited, then `memfault.py` pinned to the spec's three tables.
- **DCI-063:** write `docs/spec_battery_aging.md` with the Schmalstieg 2014
  forms and constants re-checked with page numbers, an OCV curve and the
  pack mapping, then `twinkit/battery_aging.py` with the closed-form check.
- **DCI-013:** add the fan and PSU drawing to PowerMax's `ChassisView.tsx`
  behind an optional prop.
- **DCI-014:** confirm which GPU engine states are operand loads, then write
  `fetchCounts()` with its test.
- **DCI-010:** move the R760 map's two hard-coded limits into `constants.py`.
- **DCI-034:** write `NvidiaTriton/backend/app/frontier.py` and pin the
  spec's seed-7 table in tests.
- **DCI-039:** add the model-shape constants and `max_context_tokens()` to
  `NvidiaNIM/backend/app/engine.py` with the spec's table as tests.
- **DCI-049:** transcribe NVIDIA's supported H100 MIG combinations into
  `anatomy.SUPPORTED` with the source, then write `planner.py` with the
  four worked cases.
- **DCI-054:** write `PhysicsMX7000/backend/app/fanbill.py` (standalone
  need, airport-game Shapley) and pin the spec's three rows plus a
  brute-force Shapley check.
- **DCI-055:** write `PhysicsLifecycle/backend/app/breakeven.py` and pin the
  spec's six-row break-even table.
- **DCI-064:** cite a fan-law source for `K`, then write
  `fan_noise_dba()` in PhysicsClient with the 15.05 dB-per-halving test.
- **DCI-065:** confirm the R760's own hot-spare thresholds on dell.com,
  then add `psu_mode` and the `spare_awake` state with the table pinned.
- **DCI-004:** write the fan-wear and PSU-noise models as pure functions in
  `DellIDRAC/backend/app/`.
- **DCI-009:** write `balance.py` with its tests.
- **DCI-019:** write `GPU/backend/app/smem.py` and test it against
  `gcd(stride, 32)`.
- **DCI-024:** write `GPU/backend/app/waves.py` with its sum and
  efficiency tests.
- **DCI-029:** write `GPU/backend/app/l2.py` (orders and LRU) and pin the
  spec's capacity table in tests.
- **DCI-040:** write `GPU/spec_32_pipeline_parallel.md`, then
  `pipeline.py`'s `schedule()` and `makespan()` with the 5m/(3m + 2) tests.
- **DCI-044:** add a sourced `smem_bytes_per_sm` to `GpuProfile`, then
  `online_softmax_attention()` with its equality-to-unfused tests.
- **DCI-045:** write `GPU/backend/app/spec_decode.py`
  (`expected_tokens`, `speedup`, `best_k`, the seeded accept rule) and pin
  the speedup table.
- **DCI-052:** add `CapacityTier` and the `dd6410` entry with the white
  paper's Table 3 and the three source disagreements, then the licence and
  shelf events.
- **DCI-011:** re-open the T160 manual pages and fill `sources.json`.
- **DCI-006:** confirm the F910's pool rules from Dell's documents.
- **DCI-017:** read the EB525 spec sheet on dell.com and settle its name.
- **DCI-022:** re-read Dell's P2726DEB page and user's guide to settle the
  camera resolution, microphone count and the USB-C data question.
- **DCI-027:** re-read the R570 US page and technical guide to settle the
  R1S option, the E-core SKUs and the default PSU.
- **DCI-032:** read the R960 manual's memory and PSU pages and Dell's
  technical guide to settle the socket links and the speed at two DIMMs per
  channel.
- **DCI-037:** read the XE7740 manual's power, memory and GPU pages to
  settle the 3 TB or 4 TB maximum and the PSU redundancy scheme.
- **DCI-042:** read the R6725 manual's thermal restriction matrix and
  re-read its environmental and PSU pages, then scaffold from the R7725 twin.
- **DCI-047:** read the H710 and A310 spec sheets to settle the cache SSDs'
  role, the form factor and the PSUs, then scaffold from `DellPowerScale/`.
- **DCI-057:** re-read the HS5610 product page live (PCIe, PSUs,
  dimensions), its thermal restrictions page and the Open Server Manager
  guide, then scaffold with `scripts/new_twin.py`.
- **DCI-062:** re-read the U4025QW page and user's guide live to confirm
  the summarised figures, the backlight type and any DSC statement, then
  add the `u40_*` constants and per-class hub limits.
- **DCI-015:** build the product vocabulary and write `scripts/scan_facts.py`.
- **DCI-020:** draft `docs/NVIDIA_TRACE_DECISIONS.md` and ask John for the
  eight verdicts.
- **DCI-030:** write `twinkit/units.py` and the unit vocabulary, then run
  PhysicsRackPower under quantity mode first.
- **DCI-035:** confirm on a one-page fixture what axe does with SVG text over
  a filled shape, then write the WCAG helper with its test vectors.
- **DCI-050:** write `override()` in `twinkit/testing.py`, then
  `scripts/sensitivity.py` over the eighteen lab twins.
- **DCI-060:** keep each step's figures in `AskContext` with the prompt
  bytes unchanged, then the classifier with the four-sentence `DellIR7000`
  fixture.
- **DCI-059:** write `tourAnswers.ts` (first answer wins, question hash)
  with its Vitest cases, then the progress-file field.
- **DCI-001:** write the die RC derivation with sources and have it checked.
- **DCI-008:** write the MTTDL derivation document with its parameter sources.

## Status notes

- **2026-12-05 20:00 ET slot, thirteenth batch (DCI-061 to DCI-065).**
  This slot's scheduled run could not start, so this run was started
  separately. Carry-over check first: neither branch has moved since the
  twelfth batch (`main` head 651374e, `add-ai-factory-twins` head
  `dd881af`, already reviewed), so no item was started, finished or
  suspended; DCI-025 stays In progress. John's recent messages in the
  channel ask whether the items are built and where to build them; they
  approve, suspend, decline or reprioritise none, so nothing else moved.
  DCI-003 stays first. DCI-061 goes in at P1 after DCI-056: a pure frontend
  change to one map. New items checked against the code: DCI-061,
  `MonitorView.tsx` picks lit zones with a sine hash, so which zones light
  carries no meaning; the README lists halo as not modelled, so the spec
  draws it as a labelled illustration only. DCI-062, the U4025QW is named
  nowhere on either branch; confirmed on dell.com the same day (US product
  page, $1,749.99 with Add to Cart, metadata last modified 12/05/2026, read
  half verbatim and half as a summary, with the summarised figures marked
  to re-read); `PhysicsDisplay` caps the hub at 90 W, and the link budget
  arithmetic is computed, not taken from Dell. Kept clear of
  `DellUltraSharp52`'s KVM story. DCI-063, no battery-aging code exists on
  either branch and PhysicsClient's battery health is a bare slider; the
  worked table and the closed-form check were computed while writing the
  spec with constants recalled from Schmalstieg 2014 and marked
  illustrative until re-read. DCI-064, PhysicsClient's noise is a quadratic
  in decibels; the fan-law table was computed from its own constants.
  DCI-065, the R760 thermal twin always shares load across its 1+1 PSUs and
  its anatomy text says sharing is "often more efficient"; Dell's R7525
  hot-spare manual page (50 % wake, 20 % sleep) and KB 000202926 were read
  the same day; the table was computed from the twin's own efficiency
  curve.

- **2026-12-05 16:00 ET slot, twelfth batch (DCI-056 to DCI-060).** This
  slot's scheduled run could not start, so this run was started separately.
  Carry-over check first: `main` has not moved (head 651374e).
  `add-ai-factory-twins` moved to `dd881af` (John, "The last ten specs:
  labs, glossary, tour questions, progress, ask, levels, tests": future
  enhancements 27 to 32, 38 to 40 and 50, 667 files). Searched it for every
  open item's named functions and files and read the parts nearest the
  open items: the Triton lab "spare-the-lone-request" lets the reader set
  the batch delay on one fixed arrival script, with no sweep or
  recommendation, so DCI-034 stays Proposed; the MIG lab
  "stranded-by-memory" is about one memory-heavy tenant, not request order
  or NVIDIA's supported layouts, so DCI-049 stays Proposed; the Kyber labs
  leave `PathView` untouched (DCI-041); spec 38's Hypothesis property tests
  check engine identities, not which lessons hinge on estimated constants
  (DCI-050); the glossary checks that no term is defined two ways, not
  that product figures agree across twins (DCI-015); `check_budgets.py`
  limits bundle and trace sizes and is not a trace digest (DCI-025 stays In
  progress at `bf67a14`'s scope). Nothing is newly Implemented, In progress
  or Suspended. John's recent messages in the channel ask whether the items
  are built and where to build them; they approve, suspend, decline or
  reprioritise none, so nothing else moved. DCI-003 stays first. DCI-056
  goes in at P1 after DCI-051: three fields projected from lists the engine
  already keeps, plus a drawing on one map. New items checked against the
  code: DCI-056, `ResilienceView.tsx` paints copy blocks with the load
  colour and a count while the engine holds per-copy `(timestamp, clean)`
  lists it never emits. DCI-057, the HS5610 is named nowhere on either
  branch; confirmed on dell.com the same day (product page "PowerEdge
  HS5610 cloud scale server" with Contact Sales, refreshed 10/02/2026, read
  from a stored copy; the InfoHub cold-aisle blind-mate rail article, read
  verbatim, whose install step 3 still sends the technician to the hot
  aisle; the manual's thermal restrictions page, read only as a summary and
  marked to re-read). The spec forbids inventing the cold-aisle build's
  network cabling or any iDRAC9 versus OpenBMC difference. The MX7000's
  Dynamic Power Supply Engagement was considered for an item and dropped:
  Dell documents it for the M1000e and VRTX, and no MX7000 page confirming
  it was found. DCI-058, no CE, fault-mode, post-package-repair or CE-to-UE
  model exists on either branch; the overlap probabilities were checked
  against a seeded Monte Carlo, and both risk tables and the posterior table
  were computed while writing the spec, with illustrative rates the spec
  requires replacing with field-study figures. DCI-059, `TourPlayer` keeps
  tour answers in component state only and the progress file carries none.
  DCI-060, `check_answer` checks citation ids and the word "illustrative"
  but never the quoted number; the worked example uses `DellIR7000`'s
  default trace, run while writing the spec.

- **2026-12-05 12:00 ET slot, eleventh batch (DCI-051 to DCI-055).** This
  slot's scheduled run could not start, so this run was started separately.
  Carry-over check first: `main` (head 651374e) and `add-ai-factory-twins`
  (head bf67a14) have not moved since the tenth batch, so no item was
  started, finished or suspended; DCI-025 stays In progress. John's recent
  messages in the channel ask whether the items are built and where to
  build them; they approve, suspend, decline or reprioritise none, so
  nothing else moved. DCI-003 stays first. DCI-051 goes in at P1 after
  DCI-046: two fields the engine already computes, plus a drawing on one
  map. New items checked against the code: DCI-051, `PipelineView.tsx`
  computes an arrow width `w` it never uses and draws every stage arrow at
  0.5, and the engine discards the after-dedupe and stranded bytes.
  DCI-052, the DD6410 is named on neither branch outside two image captions
  in `RESEARCH_ASSETS.md`; confirmed on dell.com the same day (product page
  last refreshed 2026-11-26, Contact Sales; InfoHub article; white paper
  H04492.1, March 2026; family datasheet), whose logical capacity, cloud
  tier and reduction figures disagree, and the spec says how. DCI-053, the
  ingest knee rests on three estimated constants; the miss-rate closed form
  was checked against a seeded discrete simulation while writing the spec
  (within 4 % for the large-cache form). DCI-054, PhysicsMX7000 books fan
  watts to the chassis only; the table was computed from its own constants.
  DCI-055, PhysicsLifecycle has no break-even or refresh calculation; the
  table was computed from its own constants.

- **2026-12-05 08:00 ET slot, tenth batch (DCI-046 to DCI-050).** This
  slot's scheduled run could not start, so this run was started separately.
  Carry-over check first: `main` (head 651374e) and `add-ai-factory-twins`
  (head bf67a14, already reviewed in the ninth batch) have not moved, so no
  item was started, finished or suspended; DCI-025 stays In progress. John's
  recent messages in the channel ask whether the items are built and where
  to build them; they approve, suspend, decline or reprioritise none, so
  nothing else moved. DCI-003 stays first. DCI-046 goes in at P1 after
  DCI-041: a drawing on one twin's map plus three bookkeeping fields. New
  items checked against the code: DCI-046, `ArrayView.tsx` paints each drive
  by state with a progress strip and no link between drives, and the engine
  never records which failed slot a spare replaces. DCI-047, the H710 and
  A310 are named nowhere on either branch; `DellPowerScale` mentions hybrid
  and archive tiers only in catalog prose; confirmed on dell.com the same
  day (US product pages refreshed 2026-11-19 and 2026-12-03, Contact Sales);
  the pages do not say what the cache SSDs do, disagree on form factor
  wording and carry a template line ("All-flash, all-NVMe NAS") that
  contradicts the H710's drive table, so the spec forbids inventing those.
  DCI-048, PhysicsFabric's three hash-imbalance constants and
  `adaptive_residual` are flagged estimates that ignore the spine count; the
  exact evaluator, its Monte Carlo check and the table were computed while
  writing the spec, and they show the all-to-all guess about eight times too
  high at two spines and the elephant guess about half the computed value at
  eight. DCI-049, NvidiaMIG holds `PROFILES` and `PLACEMENTS` but decides
  nothing with them; 78 maximal layouts were enumerated under the twin's own
  rules, and the spec requires NVIDIA's supported list before any is shown
  as valid. DCI-050, about 377 constants are `estimated=True` across the
  physics twins and eighteen components have graded labs; nothing measures
  which outcomes depend on a guess.

- **2026-12-05 04:00 ET slot, ninth batch (DCI-041 to DCI-045).** This
  slot's scheduled run could not start, so this run was started separately.
  Carry-over check first: `main` has not moved (head 651374e).
  `add-ai-factory-twins` moved to `bf67a14` (John, "Failure scenarios for the
  NVIDIA twins; pilot visuals on every twin they fit": spec 51 scenarios on
  twenty NVIDIA twins, spec 52 charts and ledgers on 91 components). Searched
  it for every open item's named functions, files and model names
  (`useLaneHeat`, `roofline_points`, `node_used_tb`, `link_states`,
  `neutral_amps`, `hxStreams`, `couplings(`, `max_context_tokens`,
  `fetchCounts`, `scan_facts`, `units.py`, `golden.py`, `tune.py`,
  `balance.py`, `smem.py`, `waves.py`, `l2.py`, `frontier.py`,
  `pipeline.py`, rainflow, write amplification, MTTDL, and the new products'
  model numbers) and read its diffs for the Quantum-X800, PowerScale,
  PowerMax, iDRAC, Triton and NIM twins. **DCI-025 is now In progress**: the
  NVIDIA twins' happy paths are pinned by sha256 in their
  `test_scenarios.py` (28 files), which is the item's mechanism on part of
  the repo, without the shared tool, store, diff or full coverage. No other
  item is built: the new `viz.py` charts are whole-trace series
  (`packetsSentWithoutCredit`, `usedPercent`, `fanPercent`), not the
  per-link ledger, per-node gauges or fan drawing that DCI-021, DCI-007 and
  DCI-013 propose; Triton's counterfactual is batching on or off, not
  DCI-034's delay sweep; NIM's `no-profile-fits` scenario keeps the flat
  KV cache DCI-039 replaces. Those four specs have a status line saying so.
  John's recent messages in the channel ask whether the items are built and
  where to build them; they approve, suspend, decline or reprioritise none,
  so nothing else moved. DCI-003 stays first. DCI-041 goes in at P1 after
  DCI-036: a drawing on one twin's map from fields already in its trace.
  New items checked against the code: DCI-041, `PathView.tsx` draws the two
  busbars as strips 0.6 and 8.9 units wide and `PathCounters.tsx` prints the
  cross-sections; the loss figures come from the engine's own
  `busbar_loss_watts` formula, computed while writing the spec. DCI-042,
  the R6725 is named only in `DellPERC13`'s host lists; confirmed on dell.com
  the same day (UK store "Starting at £26,926.21" with Add to Basket, the
  installation manual's configuration, memory and GPU pages, the 17G
  portfolio article); the manual's thermal restriction matrix was not read
  and its memory table has a "6.14 GB" typo, so the spec forbids inventing
  the DLC cut-off or the maximum. The PowerEdge XE8712 was considered first
  and dropped: `DellPowerEdgeXE8812` already teaches the four-GPU NVLink
  island at 144 GPUs per rack. The Dell Pro Max 16 Premium was also
  considered and dropped, because the Alienware, Thunderbolt dock and
  PhysicsClient twins already cover its adapter, Thunderbolt 5 and shared
  thermal budget lessons. DCI-043, the Kyber twin's energy-storage catalog
  is prose only; the τ identity, the closed forms and both tables were
  derived and checked against an Euler simulation while writing the spec.
  DCI-044, `llm.py` runs S, softmax and P·V as separate ops and `GpuProfile`
  has no shared-memory size; the traffic table was computed while writing
  the spec. DCI-045, no draft model or acceptance logic exists; the speedup
  table was computed while writing the spec. DCI-044 and DCI-045 both extend
  `llm.py` but behind separate default-off knobs.

- **2026-12-05 00:00 ET slot, eighth batch (DCI-036 to DCI-040).** Carry-over
  check first: `main` (head 651374e) and `add-ai-factory-twins` (head 41255e5)
  have not moved since the last batch, so no item was started, finished or
  suspended. John's recent messages in the channel (latest: he merged the
  catalog into `add-ai-factory-twins`) give no instruction on any item.
  DCI-003 stays first. DCI-036 goes in at P1 after DCI-031: a self-contained
  drawing in one component that needs no backend change. New items checked
  against the code: DCI-036, `LoopView.tsx` fills the `hx` region with the
  mean of both sides; the four terminal temperatures are already in
  `SimState`; checked against `future_enhancements/10` and `11` and DCI-018.
  DCI-037, the XE7740 is named only as a source link in
  `DellPowerEdgeXE9685L`; confirmed on dell.com the same day (US product page
  refreshed 2026-12-02 with Contact Sales, the May 2025 spec sheet, the
  installation manual); the pages disagree on maximum memory and state no PSU
  redundancy scheme, CPU TDP or NVLink bridging, so the spec forbids
  inventing them. DCI-038, PhysicsFabric's lossless branch pauses on any
  overload through `pause_spread_factor`; no DCQCN, ECN profile, XOFF or
  headroom exists; the peak-queue table was computed with a discrete per-CNP
  simulation and an Euler integration of the fluid model; it supplies the
  fields `TWIN_IMPROVEMENTS.md`'s SN6000 congestion micro-view asks for
  without building that panel. DCI-039, NvidiaNIM's `KV_CACHE_GB = 20` is
  flat and its docstring says weights fitting stands in for "a shorter
  context"; the fit table was computed with an illustrative 30B GQA shape and
  keeps every existing pin. DCI-040, spec_27 refuses `mlp_step` on two dies
  and defers pipeline parallelism; no bubble or microbatch model exists.
  A lockfile item was considered and dropped because
  `docs/IMPROVEMENT_SPEC_2026-09-22.md` item 9 already proposes it.

- **2026-12-04 20:00 ET slot, seventh batch (DCI-031 to DCI-035).** Carry-over
  check first. `main` has not moved (head 651374e). `add-ai-factory-twins`
  moved to 41255e5: John merged this catalog in and added the Visual set
  commit aef1dbd ("Implements future_enhancements 09-24": dark mode, accessible
  maps, shared palette, pan and zoom, posters, thumbnails, TraceCharts, flow
  particles and Sankeys on pilot twins). Searched it for every open item's
  named functions, files and terms (`useLaneHeat`, `roofline_points`,
  `node_used_tb`, `link_states`, `neutral_amps`, `tune.py`, `balance.py`,
  `smem.py`, `waves.py`, `l2.py`, `fetchCounts`, `scan_facts`, `golden.py`,
  `units.py`, rainflow, write amplification, MTTDL, the new products' model
  names) and read its diffs of `DieView`, `FabricView`, `PhaseMeters`,
  `ClusterView`, `ChassisView` and `ThermalChassisView`: it builds none of the
  30 items, so none is marked Implemented or In progress. It does lift every
  "wait for the in-flight Visual set" note, and changes the components that
  DCI-003, 007, 010, 013, 016, 021 and 026 will build on; each of those specs
  has a status line saying how. John's recent messages in the channel give no
  instruction on any item. DCI-003 stays first. New items checked against the
  code: DCI-031, `FactoryView.tsx` draws its couplings as fixed grey lines and
  tints every installed rack alike; its labels fall to 2.18:1 contrast on the
  busy green (computed). DCI-032, the R960 is named nowhere on either branch;
  confirmed on Dell Canada's product page the same day (listed with Contact
  Sales, no online price); the manual's processor page was read through a
  summary and is marked to re-read. DCI-033, no FEC, BER or link-margin model
  exists; the SN6000 gray link's hand-set 40 and 9,000 symbol errors per second
  work out to pre-FEC BERs of about 2e-11 and 5e-9, far from where RS(544,514)
  fails; the chain and table were computed while writing the spec. DCI-034,
  ran the Triton twin's own `run_schedule` over seeded Poisson arrivals while
  writing the spec; complements `future_enhancements/27`'s Triton lab, does not
  build it. DCI-035, `e2e/smoke.spec.ts` fails on axe violations only and
  ignores incomplete results; no check measures SVG text against SVG fills.

- **2026-12-04 16:00 ET slot, sixth batch (DCI-026 to DCI-030).** Carry-over
  check first: `main` (head 651374e) and `add-ai-factory-twins` (head 9c607f4)
  have not moved since the last batch, so no item was started, finished or
  suspended, and John's recent messages in the channel give no instruction on
  any item. DCI-003 stays first. DCI-026 goes in at P1 after DCI-021: its
  backend field and tests can be built now, its drawing waits for the
  in-flight Visual set. New items checked against the code: DCI-026,
  `PhysicsRackPower/frontend/src/components/PhaseMeters.tsx` shows bars and an
  imbalance percentage only, and no neutral current exists on either branch;
  the constants state a 230 V L-N wye feed, so the closed form is exact for
  the twin's single power factor. DCI-027, the R570 appears only in
  `DellPERC13`'s support text; confirmed on dell.com the same day (US store
  page "Starting at $8,599.01" with Add to Cart, the Malaysia overview's spec
  table, the support overview); part of the US page was read through a
  summary and those rows are marked to re-read. DCI-028, no rainflow,
  Coffin–Manson, Norris–Landzberg or thermal-cycling model anywhere; the
  closed-form swing, a rainflow check and the worked-number table were
  computed while writing the spec. DCI-029, the GPU engine charges every
  operand load at memory bandwidth and visits tiles row-major only; no L2
  behaviour, swizzle or tile order exists in specs 02 to 31 or
  `future_enhancements/`; the LRU table was simulated while writing the
  spec. DCI-030, every physics constant has a free-text unit that nothing
  reads, and PhysicsCDU and PhysicsCompute hold water's specific heat in
  different prefixes; no units library or dimension check exists.

- **2026-12-04 12:00 ET slot, fifth batch (DCI-021 to DCI-025).** Carry-over
  check first: `main` (head 651374e) and `add-ai-factory-twins` (head 9c607f4)
  have not moved since the last batch, so no item was started, finished or
  suspended, and John's recent messages in the channel give no instruction on
  any item. DCI-003 stays first. DCI-021 goes in at P1 after DCI-007: a
  self-contained visual change to one twin's own component. New items checked
  against the code: DCI-021, `DellQuantumX800/frontend/src/components/FabricView.tsx`
  draws every link alike and `FabricState` has no per-link data; no
  improvement list names the twin. DCI-022, no conferencing monitor on either
  branch; confirmed on dell.com the same day (US$599.99 on Dell's store page);
  part of the page was read through a summary, and the page itself disagrees on
  the camera (5 MP in its description, 4 MP reported in its table), so the
  spec marks every such row to re-check. DCI-023, no flash wear or write
  amplification anywhere (the only garbage collection modelled is Data
  Domain's cleaning); the closed form and a greedy-cleaning simulation were
  computed while writing the spec. DCI-024, `analyze()` divides total MACs by
  the whole die's rate although `mapping.py` keeps each tile on one SM; no
  wave or stream-K model exists, and spec_10's Gantt covers live CUDA runs
  only. DCI-025, `assert_deterministic` compares two runs in one process and
  `build_static.py`'s snapshots are never committed, so nothing compares
  outputs across commits; checked against `future_enhancements/33`, `34`,
  `36`, `38` and `40`.

- **2026-12-04 08:00 ET slot, fourth batch (DCI-016 to DCI-020).** Carry-over
  check first: `main` (head 651374e) and `add-ai-factory-twins` (head 9c607f4)
  have not moved since the last batch, so no item was started, finished or
  suspended, and John's recent messages in the channel give no instruction on
  any item. DCI-016 goes in at P1 second, because it is small and its own card
  says the chart is missing; the rest go in at P2. DCI-018 sits at the top of
  the P2s because it fixes a defect CLAUDE.md and `future_enhancements/35`
  already record as open. New items checked against the code: DCI-016, the
  Roofline card in `GPU/frontend/src/components/Counters.tsx` says in its
  help text that it does not draw the graph, and spec_15 anticipated a chart.
  DCI-017, no earbuds or EB525 on either branch; confirmed on dell.com the same
  day (Dell's blog, and a store listing at US$168.99 under the name "Dell Pro 5
  Earbuds - EB525", which differs from the blog's "Pro Plus"); Dell's pages
  give no battery or codec figures, so the spec forbids inventing them. The
  PowerCool eRDHx was considered first and dropped, because `DellIR7000/`
  already models it. DCI-018 replaces PhysicsCDU's `UA = 7 kW/K` lump (31 K
  approach) with ε-NTU, calibrated to 3 K (UA_0 about 47 kW/K), and shows that
  the flagship lesson's 30 °C threshold moves to about 59 °C, so the lesson
  needs a new home; `compose/` couples PhysicsCDU and must be re-pinned.
  DCI-019, no shared-memory bank model in the GPU twin (searched specs 02 to
  31 and `future_enhancements/`). DCI-020 turns CLAUDE.md's "open decision" on
  eight NVIDIA traces into verdicts; distinct from DCI-015 and
  `future_enhancements/42`.

- **2026-12-04 04:00 ET slot, third batch (DCI-011 to DCI-015).** Carry-over
  check first: `main` (head 651374e) and `add-ai-factory-twins` (head 9c607f4)
  have not moved since the last batch, so no item was started, finished or
  suspended, and John's recent messages in the channel give no instruction on
  any item. The table is now in build order with a next step for each P1.
  This slot's scheduled run could not start its working session, so this run
  was started separately. New items checked against the code: DCI-011, the T160
  is named nowhere on either branch and was confirmed on dell.com the same
  day (the manual and the configurator disagree on its memory speed); it is
  framed against the T560 twin's redundant PSUs. DCI-012 targets
  `mean_clamp` in `PhysicsCompute/backend/app/engine.py`, which averages
  clamps for what `constants.py` calls a training-throughput proxy; checkpoint
  intervals (PhysicsAIFactory) and the Exascale storage straggler in
  `TWIN_IMPROVEMENTS.md` were checked and do not overlap. DCI-013 and DCI-014
  were checked against `future_enhancements/11` and `24` and the
  `TWIN_IMPROVEMENTS.md` PowerMax list. DCI-015 was checked against
  `tools/check_twins.py`, `scripts/gen_sources.py` and `compose/`. DCI-012,
  DCI-013 and DCI-014 touch frontends in the in-flight Visual set's no-touch
  zone and say to wait for it.

- **2026-12-04, second batch (DCI-006 to DCI-010).** Carry-over check first:
  DCI-001 to DCI-005 are all still Proposed. `add-ai-factory-twins` has not
  moved since the first batch (head 9c607f4), so nothing was started,
  finished or suspended. These five rebuild a scheduled run at 05:45 UTC that
  could not save its files. Code check adjustments: DCI-010 was narrowed,
  because the R760 thermal map already colours each part by temperature and
  already shows throttle-margin bars; it now covers the air between parts,
  margins drawn on the map, and moving two hard-coded limits into the backend.
  DCI-008 replaces PhysicsME5's index, which its own preset calls "not P(loss),
  not AFR-derived". DCI-009 was checked against NvidiaRunAI (job scheduling,
  not factory sizing) and does not overlap. The F910 facts in DCI-006 come
  mostly from a summary of Dell's InfoHub article and are flagged for
  re-reading.
- **2026-12-04, first run.** No earlier items existed, so nothing was carried
  over. An earlier run at 01:45 UTC proposed these same five items but could not
  push them; this run rebuilt them against the code.
- **Where the code is.** Active work lives on the `add-ai-factory-twins` branch
  (115 components, the GPU twin under `GPU/`). `main` holds the older
  single-twin layout (`backend/`, `frontend/` at the root). Specs cite the
  `add-ai-factory-twins` paths and note the `main` equivalent where it exists.
- **Relation to `future_enhancements/`.** That branch already carries fifty
  specs (`future_enhancements/01`–`50`). Each item here was checked against
  them and does not duplicate one. Where an item touches a file that the
  in-flight Visual set (specs 09–24) is editing, its spec says to wait for that
  work to land first.
- **What was checked against the code this run.** DCI-001: the GPU twin has a
  power model (`GPU/spec_25_power_model.md`, `state_power_watts` in
  `GPU/backend/app/models.py`) but no temperature. DCI-002: the R6715 appears
  only as a name in `DellPERC13`'s support list. DCI-003: `DieView.tsx` paints
  each lane from the current state only. DCI-004: `DellIDRAC` has bring-up and
  firmware-rollback scenarios; `DellPowerEdgeR760Thermal` kills fans and PSUs
  outright but never degrades them. DCI-005: no sweep or tuner exists; spec_11's
  diff mode compares two hand-picked configurations.
