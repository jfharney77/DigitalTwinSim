# DellPowerEdgeR6715

A twin of Dell's 1U one-socket AMD EPYC 9005 server. Its one idea: **the second DIMM on a memory channel doubles the capacity that channel holds and lowers the speed the memory bus runs at.** The processor has twelve DDR5 channels and the board puts two slots on each. The trace fills the 24 slots in the order Dell's manual gives and shows capacity and the bandwidth ceiling rise together to twelve DIMMs and move against each other after it.

Specs: `duet_claw_improvements/DCI-002-poweredge-r6715-twin.md`; the upgrade planner is `twin_improvements_2026-12/TI-101-*.md`.

## Start it

```bash
scripts/dev.sh DellPowerEdgeR6715        # backend :8114, frontend :5287
```

Trace endpoint: `GET /api/populate` (13 steps). Also `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, all with `?level=1..5`. The tour's signature step is `capacity-doubles-speed-drops` (`#tour/capacity-doubles-speed-drops`); the beat before it, `sixteen-is-eight-doubled`, carries the question.

## The trace

| Step | Build | Capacity | Bus | Ceiling |
|---|---|---|---|---|
| 0 | empty | 0 | none | 0 |
| 1 to 6 | 1, 2, 4, 6, 8, 10 x 64 GB, one per channel | 64 to 640 GB | 5,200 MT/s | 41.6 to 416.0 GB/s |
| 7 | 12 x 64 GB, one on every channel | 768 GB | 5,200 MT/s | 499.2 GB/s |
| 8 | 13 x 64 GB: not allowed by Dell, unbalanced | 832 GB | 4,000 MT/s (modelled) | 384.0 GB/s |
| 9 | 16 x 64 GB: eight channels, two each | 1,024 GB | 4,000 MT/s | 256.0 GB/s |
| 10 | 20 x 64 GB: ten channels, two each | 1,280 GB | 4,000 MT/s | 320.0 GB/s |
| 11 | 24 x 64 GB: two on every channel | 1,536 GB | 4,000 MT/s | 384.0 GB/s |
| 12 | 12 x 128 GB, one on every channel | 1,536 GB | 5,200 MT/s | 499.2 GB/s |

Beside the trace the response carries `kits` (every module Dell lists at 12 and 24 DIMMs) and `contrast` (the same 1,536 GB on this machine two ways, on the R7725 and on the R9810, each linked to its twin).

## The model

All of it is in `backend/app/engine.py::evaluate(slots, dimm_gb)`.

- **Capacity** = DIMMs installed x module size.
- **Bus speed** = 0 with no memory; 5,200 MT/s while no channel holds two DIMMs; the module's two-per-channel speed (4,400 MT/s for the 16 GB 1R module, 4,000 MT/s for 2R and 8R modules) once any channel does.
- **Bandwidth ceiling** = populated channels x MT/s x 8 bytes. A DDR5 channel carries 64 data bits, 8 bytes, per transfer, so one channel at 5,200 MT/s moves at most 5,200 x 10^6 x 8 = 41.6 x 10^9 bytes a second. Hand checks: 12 x 41.6 = 499.2 GB/s; 12 x 4,000 x 8 / 1,000 = 384.0; 8 x 32.0 = 256.0; 384.0 / 499.2 = 0.769, a 23.1% loss; 422.4 / 499.2 = 0.846, a 15.4% loss.
- **Balanced** = every populated channel carries the same number of DIMMs.
- **Allowed by Dell** = the count is one Dell's table lists and the slots are the first n of Dell's list for it.

What the model does not capture: real throughput (always below the ceiling, and dependent on the workload, the processor model, rank count and BIOS profile); latency; the cost of interleaving across unequal channels beyond the flag; power and price; processor models that cap the speed below 5,200 MT/s (Dell notes the maximum depends on the processor); the NUMA-per-socket settings.

## The upgrade planner (`#upgrade`)

The trace fills an empty board. The planner starts from a part-filled one (any allowed count of one module size) and lists every Dell-allowed build that holds at least a target, with the modules kept, bought, pulled and moved, the bus speed, the bandwidth ceiling and whether the module needs the HPR Silver fans. Mixing sizes stays refused, so a change of size keeps nothing. Order: highest ceiling, then fewest bought.

- `GET /api/upgrades?count=12&dimm=64&target=1024` (`engine.upgrades`); without `target`, every build. A starting build Dell does not allow is a 404. A target above 6,144 GB returns an empty list and a sentence. Numbers only, so it takes no `level`; the page's prose is `GET /api/upgrade-notes?level=`.
- From 12 x 64 GB: 16 x 64 GB is 1,024 GB at 256.0 GB/s (4 bought, 4 moved); 20 x 64 is 320.0; 24 x 64 is 384.0; 12 x 96 GB is 1,152 GB at 499.2 (12 bought, 12 pulled).
- **Assumption:** the upgraded server is laid out in Dell's order for a fresh fill. The manual's installation guidelines (opened again 2026-12-12) state no rule for adding to a populated server, so "moved" is this twin's consequence of that assumption, not a Dell procedure.
- The 16 and 20 DIMM layouts carry the same "twin's reading" label as in the trace. No price or availability. The ceiling is not application throughput.
- `frontend/static.json` enumerates the 60 starting builds for static hosting; the page filters by the target itself, which `test_a_target_filters_the_full_list_without_reordering` keeps equal to the engine.

## Channel lanes and the sweep time (DCI-366)

The trace page's map draws a lane from the processor to each of the twelve
channels' slot pairs, and a bar under it for the time one pass over all
installed memory would take.

- **A lane is one channel's share of the ceiling**: bus MT/s × 8 bytes, so
  41.6 GB/s at 5,200 MT/s and 32.0 at 4,000, and a thin dashed trace when
  the channel is empty. Its width follows that figure, the lanes add up to
  `bandwidthGbps` on every step, and every lane below the fastest speed in
  the trace turns the same grey. A ring marks a channel holding two DIMMs.
- **The sweep is capacity over the ceiling**, on a fixed 0 to 5 second axis
  with the twelve-DIMM build (1.54 s) as a tick. It is a ceiling like the
  bandwidth it is built from, not a measurement, and the bar says so.

| Step | DIMMs | Lanes (ringed) | Bus MT/s | Lane GB/s | Ceiling GB/s | Capacity GB | Sweep s |
|---|---|---|---|---|---|---|---|
| 1 to 7 | 1 to 12 × 64 GB | 1 to 12 (0) | 5,200 | 41.6 | 41.6 to 499.2 | 64 to 768 | 1.54 |
| 8 odd | 13 | 12 (1) | 4,000 | 32.0 | 384.0 | 832 | 2.17 |
| 9 | 16 | 8 (8), 4 empty | 4,000 | 32.0 | 256.0 | 1,024 | 4.00 |
| 10 | 20 | 10 (10), 2 empty | 4,000 | 32.0 | 320.0 | 1,280 | 4.00 |
| 11 | 24 | 12 (12) | 4,000 | 32.0 | 384.0 | 1,536 | 4.00 |
| 12 | 12 × 128 GB | 12 (0) | 5,200 | 41.6 | 499.2 | 1,536 | 3.08 |

On a balanced build the channel count cancels, so the sweep is the memory
on one channel over one lane: 64 ÷ 41.6 at one DIMM per channel however many
channels are filled, and 128 ÷ 32.0 = 4.00 s at two per channel whatever the
count. The thirteenth DIMM adds 64 GB (8.3%) and takes 115.2 GB/s (23.1%)
from twelve lanes, and one lane holds the cause.

`/api/anatomy` now carries `channels` (channel to its two slot region ids,
from Dell's channel table as the engine holds it) and `processorRegionId`.
`engine.lane_gbps` and `engine.sweep_seconds` are the arithmetic, pinned in
`tests/test_lanes.py`; no trace field changed. `frontend/src/channelLanes.ts`
is the pure drawing helper; `npm test` checks it against
`frontend/test/fixtures/lanes.json`, which the backend test keeps equal to
the engine (`WRITE_FIXTURES=1 pytest DellPowerEdgeR6715` rewrites it). The
lanes are behind `ServerView`'s optional `lanes` prop: the tour, the upgrade
planner and the anatomy page do not pass it and draw as before.

## Invariants (pytest)

`backend/tests/test_engine.py`:

- Capacity never falls along the trace (`test_capacity_never_falls_along_the_trace`).
- A channel with two DIMMs never runs faster than 4,400 MT/s, on every step and for every module and allowed count (`test_a_channel_with_two_dimms_never_runs_faster_than_4400`).
- Bandwidth at 24 DIMMs is lower than at 12, for every module, by the ratio of the speeds, while capacity is exactly double (`test_bandwidth_at_24_dimms_is_lower_than_at_12`).
- A population with some channels at two and some at one is flagged unbalanced and not allowed; every other trace step is balanced and allowed (`test_an_unbalanced_population_is_flagged`).
- Bandwidth is channels x speed x 8 bytes on every step, against hand-calculated values.
- Only Dell's counts are accepted (0, 1, 2, 4, 6, 8, 10, 12, 16, 20, 24); the right count in the wrong slots is not an allowed population.
- The channel table covers every slot once, and a channel's second slot is its first plus twelve.
- Twelve DIMMs is the bandwidth peak of the trace; sixteen DIMMs carry less than eight.
- The slot ledger (first slots filled + second slots filled + empty) is 24 on every step; lit slots are exactly the slots holding a DIMM.
- Prose that quotes a capacity or a ceiling quotes its own step's; the modelled speed is labelled as the twin's.
- The R7725 and R9810 figures in the contrast match those twins' engine constants.
- Trace invariants, determinism and engine purity from `twinkit.testing`; the default trace is pinned by digest.

`test_anatomy.py` pins the geometry: 24 slots, twelve adjacent pairs, each pair one channel of Dell's table, equal sizes, six channels either side of the one processor, supplies at opposite ends of the rear. `test_tour.py` pins the signature step to the 24-DIMM trace step by label and the question to the beat before it. `test_viz.py` checks the declared charts and the slot stack.

## Sourced, illustrative, unpublished

**Sourced, from Dell pages opened on 2026-12-05** (`sources.json` has the claims per URL):

- Product page: one EPYC 9005 with up to 160 cores, 24 DDR5 slots, RDIMM only, "RDIMM 6 TB max", "Up to 5200 MT/s", drive bays, supplies, 42.8 mm height and the other dimensions, PCIe slots, three 75 W accelerators, iDRAC10.
- Installation and Service Manual, System memory guidelines: the channel-to-slot tables (channel A is A1 and A13, and so on) and the supported memory matrix: 16 GB 1R at 5,200 MT/s (one per channel) and 4,400 MT/s (two); 32, 64, 96, 128 GB 2R and 256 GB 8R at 5,200 and 4,000 MT/s; all rated 6,400 MT/s.
- Manual, General memory module installation guidelines: "1, 2, 4, 6, 8, 10, 12 DIMMs are allowed" in A1 to A12; "16, 20, 24 DIMMs are allowed" in the order A1, A13, A2, A14 and so on; white tabs first; "Unbalanced or odd memory configurations result in a performance loss"; no mixing; three DIMMs not supported.
- Manual, thermal restriction matrix (processor list to the 160-core 9845 and 400 W; HPR Silver fans for 96, 128 and 256 GB RDIMMs), fan, PSU and rear-view pages.

**Resolved from the spec's open question.** The maximum is 6 TB: 24 x 256 GB, and the manual lists the 256 GB module at two per channel. The 3 TB figure seen in a search excerpt of an older copy of the spec sheet is the one-per-channel ceiling, 12 x 256 GB.

**Different from the spec, because of what Dell's manual says:**

- The spec gave 4,400 MT/s at two DIMMs per channel. Dell's matrix gives 4,400 only for the single-rank 16 GB module and 4,000 for every other module. The trace uses 64 GB modules, so it shows 4,000; the 4,400 case is in the kit table and the prose.
- The spec populated one DIMM at a time (13, 14, ...). Dell allows only the counts above, so the trace visits those, plus one 13-DIMM step that is flagged as not allowed and unbalanced.

**The twin's readings, labelled as such in the UI:**

- 16 and 20 DIMMs are read as the first 16 and 20 slots of Dell's second list, which makes them eight and ten channels with two DIMMs each. Dell gives the order and the counts and does not spell out the result. Lenovo's guidance for the same processors (search excerpt) says populated channels should number 1, 2, 4, 6, 8, 10 or 12 and be configured alike, which agrees. The page text read for this twin omits A9 and A21 from that list; they are assumed from the pattern.
- The 13-DIMM step applies the two-per-channel speed to the whole bus. Dell's guidelines speak of one memory bus speed ("The memory bus may operate at speeds of 5200 MT/s or 4000 MT/s"), and publishes no speed for a count it does not allow. The spec had only the doubled channel slow down.
- The map's left and right banks (channels A to F, G to L) are logical. The manual's slot-location figure could not be read.

**Illustrative:** the choice of 64 GB and 128 GB modules for the trace; the three use cases and their workloads; the R7725 row's module size in the contrast. Every GB/s figure is an arithmetic ceiling and the UI says so wherever it shows one.

**Unpublished or not opened:**

- Dell's R6715 Technical Guide and spec sheet PDFs returned HTTP 403 and were not read. Nothing in the twin rests on them. The spec's statement that Dell will not support CXL on this server comes from that guide and is therefore **not stated in the twin**; the twin says only that Dell's product page and manual list RDIMM as the only memory type.
- The announcement date (October 2024) is from a search excerpt of Dell's press release.
- The R9810 has no published capacity or module list, so its contrast row has none.
- No measured memory bandwidth for any build. No prices.

No photographs: none are licensed.
