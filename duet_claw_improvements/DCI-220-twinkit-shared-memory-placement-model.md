# DCI-220 One memory-placement model in twinkit: the R960's local share, latency and two-ceiling bandwidth, the R9810's crossing count and the R7725's tiered mean latency are one weighted-access formula written three ways, so a shared `twinkit/numa.py` pins all three twins' numbers and shows that the R7725 treats every DIMM access as local on a two-socket server

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

Three server twins each carry their own placement arithmetic:

| Twin | What it computes | Its numbers today |
|---|---|---|
| `DellPowerEdgeR960` | local share `1/n` or `1 − s`; latency `p + (1 − p) r`; bandwidth `min(B, C (n − 1)/(1 − p))` | 1.525 x and 160 GB/s (links bind) interleaved; 1.07 x and 281.6 GB/s (channels bind) NUMA-aware; the limiter flips at 42.6 % remote |
| `DellPowerEdgeR9810` | accesses crossing a socket: the shared pool `(n − 1)/n` remote plus migrated threads' private pages | 0 on the R9810; 35 % and 41 % (after migration) on its two-socket counterfactual |
| `DellPowerEdgeR7725` | mean access `Σ share × latency` over DIMM (100 ns) and CXL (300 ns) tiers | 133 ns at 16.7 % on CXL; 105 ns at 2.5 % after tiering |

All three are the same model: an access lands on a tier (near, far
socket, far domain, CXL) with some share, and the mean cost is the
share-weighted sum of the tiers' costs; bandwidth is the least of each
path's capacity divided by the share of traffic that uses it. Written
once in `twinkit/numa.py`, with each twin's current figures pinned as
tests, the three twins stop drifting apart, DCI-219's sub-NUMA clustering
becomes a parameter, and one inconsistency becomes visible: the R7725 is
a two-socket server, yet its model sends every DIMM access to local
memory at 100 ns.

## Motivation

DCI-110 and DCI-125 did this for thermal-restriction tables and coolant
properties: the same physics typed three times drifts. Here the drift has
already happened in vocabulary (`local_per_10k`, `cross_socket_accesses_m`,
`cxl_access_share`) and in assumptions (the R960 counts shared data as
fully remote, the R9810 as `(n − 1)/n` remote, the R7725 ignores sockets).
A shared module makes those choices explicit parameters instead of
hidden differences.

## Current state

On `add-ai-factory-twins` `5a22ed8`, from each twin's `engine.py`, run
2026-12-11:

- R960: `local_per_10k(policy, sockets, shared_per_10k)`,
  `latency_milli(local, ratio_milli=1700)`, `bandwidth_mbs(local, sockets,
  channel_peak_mbs=281600, link_capacity_mbs=40000)` returning the bound
  and its name. Trace steps 5 and 7: 2,500 / 1.525 / 160.0 and 9,000 /
  1.07 / 281.6.
- R9810: `cross_socket_accesses_m(running_on, first_touched_on, sockets)`
  with `SHARED_PERMILLE = 700`, `MIGRATE_EVERY = 5`, 160 threads of 40 M
  accesses a second: 0, and 2,240 / 2,624 for the two-socket
  counterfactual.
- R7725: `cxl_access_share(hot_in_cxl_gb, cold_in_cxl_gb)` and
  `mean_access_ns(cxl_share)` with `DIMM_NS = 100`, `CXL_NS = 300`. Steps
  `spill` and `tier`: 16.7 % / 133 ns and 2.5 % / 105 ns. `SOCKETS = 2`,
  but no socket term enters the latency.
- `twinkit/` has no placement module.

## Proposed design

`twinkit/numa.py`, pure functions in integer or exact units where the
twins use them, so each twin's golden digest stays identical:

```python
@dataclass(frozen=True)
class Tier:
    name: str            # "near", "far-socket", "far-domain", "cxl"
    cost: float          # latency multiple or ns
    capacity_gbs: float | None  # path capacity, None if not modelled

def mean_cost(shares: dict[str, float], tiers: dict[str, Tier]) -> float
def interleaved_shares(nodes: int) -> dict[str, float]        # 1/n near
def first_touch_shares(nodes, shared, migrated, shared_rule) -> dict[str, float]
#   shared_rule: "all-remote" (R960 today) or "spread" (R9810 today)
def bandwidth(near_peak_gbs, path_capacity_gbs, paths, remote_share) -> tuple[float, str]
def flip_remote_share(near_peak_gbs, path_capacity_gbs, paths) -> float
```

- **R960** keeps `shared_rule="all-remote"`; pinned: 1.525, 1.07, 160.0,
  281.6, flip 0.426.
- **R9810** keeps `shared_rule="spread"`; pinned: 0 / 35.0 % / 41.0 %; with
  `nodes` as domains it gives DCI-219's 35 / 52.5 %.
- **R7725** keeps its two tiers; pinned: 133 and 105 ns.
- **The R7725 question**, surfaced as a test marked `xfail(strict=True)`
  with a reason, not a change: if its DIMM tier were split by socket with
  the R960's interleave rule (half of an interleaved pool on the other
  socket) and the R960's illustrative ratio 1.7, the DIMM tier would
  average 135 ns, `spill` would read 162.5 ns and `tier` 139.1 ns. Whether
  to model that is John's call: the R7725's lesson is the CXL tier, and the
  first-touch placement it describes may keep most DIMM accesses local.
  The module makes the choice one argument.

## Implementation steps

1. Write `twinkit/numa.py` with docstrings that state each rule and its
   source twin, and `twinkit/tests/test_numa.py` pinning every figure in
   the table above.
2. Port the R960 engine to it: its functions become one-line wrappers;
   golden digest unchanged.
3. Port the R9810 and the R7725 the same way; golden digests unchanged.
4. Add the xfail test for the R7725 two-socket question and a line in
   `CATALOG.md`'s "waiting on John" list.
5. Note in `docs/CLAUDE_REFERENCE.md` that new memory twins use the
   module.

## Acceptance criteria

- All three twins' traces are byte-identical before and after (golden
  digests, DCI-025).
- Every figure in the Summary table is pinned in `twinkit/tests/`.
- No twin keeps its own copy of the weighted-access arithmetic.
- The R7725 question is visible as a strict xfail with the three numbers,
  and nothing in that twin changes until John decides.

## Effort estimate with reasoning

M, about 5 to 6 hours: one small module and its tests, three mechanical
ports guarded by golden digests, and the xfail case. The integer rounding
in the R960's per-10k fields is the only place a port could change a
digit, and the digest catches it.

## Risks

- A shared model invites "fixing" the twins' differing assumptions in the
  port; the port must preserve them as parameters and change nothing.
- If DCI-219 lands first it will add its own latency function; port it
  in the same pass.

## Status history

- 2026-12-11: Proposed (12:00 ET slot). The three twins' `engine.py`
  read on `add-ai-factory-twins` 5a22ed8 and their traces run unchanged;
  the R7725 what-if from a scratch calculation. Companion to DCI-216 and
  DCI-219.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
