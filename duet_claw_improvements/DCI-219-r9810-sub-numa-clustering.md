# DCI-219 Sub-NUMA clustering in DellPowerEdgeR9810: split the one socket into 2 or 4 memory domains and the same workload crosses a domain on 35 % or 52.5 % of accesses, yet its mean latency falls (2.1 % and 3.0 % in the base case) because SNC off already spreads every access over all channels, and SNC only loses once load balancing moves more than half (SNC2) or three quarters (SNC4) of the threads

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

The R9810 twin's README names its own first limit: sub-NUMA clustering
(SNC) can split one large Intel socket into several NUMA nodes, so "one
node" is a firmware setting, and the twin models it off. Its hero counter
counts *socket* crossings, which stay 0 either way. But a reader who turns
SNC on sees a new crossing counter appear, and the natural reading ("now
it crosses, so it is slower") is wrong for this workload.

The twin already has the right machinery. `cross_socket_accesses_m`
spreads the shared pool evenly over `k` nodes and counts private pages
left behind by migrated threads; run with `k` domains instead of sockets,
it gives the domain crossings directly:

| Mode | Domain crossings (of 6,400 M/s) | After migration | Mean latency, SNC on | SNC off (same die) | Change |
|---|---|---|---|---|---|
| SNC off | 0 | 0 | — | — | — |
| SNC2 | 2,240 (35.0 %) | 2,624 (41.0 %) | 1.0525 / 1.0615 | 1.0750 | −2.1 % / −1.3 % |
| SNC4 | 3,360 (52.5 %) | 3,744 (58.5 %) | 1.0788 / 1.0877 | 1.1125 | −3.0 % / −2.2 % |

Latency is relative to a near-domain access, with an on-die far-domain
ratio `r_d = 1.15` (estimate). With SNC off the memory controllers
interleave every address over all channels, so the average access already
pays `1 + (k − 1)/k · (r_d − 1)`. With SNC on and first-touch placement,
the private 30 % stays near and the shared 70 % pays the same average as
before. So SNC wins whenever the migrated share `m` is below `(k − 1)/k`,
for any `r_d > 1`; the size of the win scales with `r_d − 1` (SNC4: 2.1,
3.0 and 4.7 % at `r_d` 1.10, 1.15 and 1.25).

## Motivation

The one-socket R9810 and the four-socket R960 (DCI-032, DCI-216) teach the
same placement lesson at two scales, and SNC is the bridge: it shows that
NUMA is a property of distance, not of sockets. It also corrects a likely
misreading of the twin's counters by putting latency beside crossings.

## Current state

- `DellPowerEdgeR9810/backend/app/engine.py` (`add-ai-factory-twins`
  `5a22ed8`): `CORES = 192`, `MEMORY_CHANNELS = 16`, `MEMORY_MTS =
  12_800`, `MEMORY_GB = 1_024` (illustrative), `THREADS = 160`,
  `ACCESSES_PER_THREAD_M = 40`, `SHARED_PERMILLE = 700`, `MIGRATE_EVERY
  = 5`; `numa_nodes(sockets)` returns the socket count "with sub-NUMA
  clustering off"; `cross_socket_accesses_m(now, home, sockets)`.
- Running the engine's own functions with `k` = 2 and 4 gives the
  crossing figures above; `k = 2` equals the twin's two-socket
  counterfactual (35 % and 41 %), as it should.
- The twin has no latency figure at all; it counts crossings only.

## Proposed design

1. **`snc` setting**: `off` (default, today's trace), `snc2`, `snc4`,
   labelled "to confirm": Dell and Intel have not published which SNC
   modes Diamond Rapids supports.
2. **Domain model**: `k` domains of `16/k` channels, `192/k` cores and
   `1,024/k` GB. `initial_placement` and `migrate` are reused with `k`.
   Capacity check: the 768 GB workload puts 192 GB in each SNC4 domain,
   inside its 256 GB; a pytest pins that, and a warning appears if a
   reader's workload exceeds a domain.
3. **Latency field**: `meanLatencyMultiple = 1 + x (r_d − 1)` with `x`
   the crossing share, and `sncOffLatencyMultiple = 1 + (k − 1)/k ·
   (r_d − 1)` beside it, `r_d` an illustrative constant with a slider
   from 1.05 to 1.30.
4. **Break-even line**: `m* = (k − 1)/k` drawn on a migration slider (50 %
   for SNC2, 75 % for SNC4), using `MIGRATE_EVERY` as the default (20 %).
5. **Bandwidth stays flat**: each domain's 409.6 GB/s carries its own 40
   threads; total 1,638.4 GB/s with SNC on or off. A test pins that the
   setting changes latency and crossings only.
6. The hero counter `crossSocketAccessesM` stays 0 in every mode; a new
   `crossDomainAccessesM` appears only when SNC is on.

If DCI-220 lands first, the latency and crossing functions come from
`twinkit/numa.py` instead of new code here.

## Implementation steps

1. Look for Intel's or Dell's statement of Diamond Rapids SNC modes;
   record it, or the absence of one, in `sources.json`.
2. Add the setting, the fields and pytests pinning the table above (2,240
   / 2,624 / 3,360 / 3,744; 1.0525, 1.0615, 1.0788, 1.0877 against 1.075
   and 1.1125 at `r_d` 1.15) and the break-even (a 50 % migration in SNC2
   ties exactly at 1.075).
3. `SncControl` beside the existing controls, a latency counter beside
   the crossing counters, and the domains drawn as four tinted quadrants
   on the processor in the anatomy when SNC4 is on.
4. Tour beat: "more crossings, less waiting", with the question first.

## Acceptance criteria

- With `snc = off` the trace is unchanged (golden digest).
- `crossSocketAccessesM` is 0 in every mode.
- Every table value above is reproduced; SNC on is never slower than SNC
  off unless the migration share reaches `(k − 1)/k`.
- `r_d` and the SNC modes are labelled illustrative / to confirm.

## Effort estimate with reasoning

M, about 5 hours: the crossing function exists and only needs a domain
count; the new work is one latency formula, one setting threaded through
the trace, two counters, a slider and the tests.

## Risks

- Diamond Rapids may not offer SNC4 (or may offer SNC3); keep the modes
  as data.
- Real SNC-off interleaving may not be perfectly uniform over all
  channels, and SNC can also change L3 sharing; both are outside this
  model and must be stated.
- `r_d` is a guess; the sign of the result does not depend on it, the size
  does.

## Status history

- 2026-12-11: Proposed (12:00 ET slot). `DellPowerEdgeR9810` README and
  `engine.py` read on `add-ai-factory-twins` 5a22ed8; crossing figures
  from running the engine's own functions with 2 and 4 domains; latency
  from a scratch calculation. First item that changes DellPowerEdgeR9810.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
