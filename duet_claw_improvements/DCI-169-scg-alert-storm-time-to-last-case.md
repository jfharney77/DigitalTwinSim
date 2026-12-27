# DCI-169 An alert storm through DellSecureConnectGateway: when 400 servers raise the same alert, the last case opens after the collections, not the uplink, and the gateway's concurrency sets the wait

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

The Secure Connect Gateway twin follows one failed drive: one alert, one
collection (about 12 MB, illustrative), one case. A real site sends its
alerts through the same gateway, and the hard day is many at once: a
firmware fault, a power event or a cooling failure that makes hundreds of
servers alert within minutes. This item adds an alert-storm scenario that
asks how long the last affected server waits for its case, and what sets
that wait.

The answer is a two-stage tandem queue. Stage 1 pulls a collection from
each server's iDRAC with c collections at a time, each taking D minutes;
stage 2 uploads the collections over the site's outbound link of B Mbit/s,
shared. For N alerts arriving together the last case opens after about

  T_last ≈ max( ⌈N/c⌉·D + S·8/B,  N·S·8/B + D )   (minutes, S in MB, B in Mbit/s, divided by 60)

With S = 12 MB and D = 4 min (both estimates):

| N | B | c = 5 | c = 20 |
|---|---|---|---|
| 10 | 20 Mbit/s | 8 min | 5 min |
| 100 | 20 Mbit/s | 80 min | 20 min |
| 400 | 20 Mbit/s | 320 min | 80 min |
| 400 | 100 Mbit/s | 320 min | 80 min |

Even at 20 Mbit/s the upload of 400 collections (4.8 GB) takes 32 min, so
the collection stage, not the link, sets the wait in every row: a faster
uplink changes nothing, more concurrency changes everything. The scenario
also shows the case for suppressing repeats: if the backend groups the 400
into one incident, the first case tells Dell what it needs, and the
collections that follow add little.

## Motivation

The twin's lesson is the direction of connections; its honest cost is a
person's approval wait. Neither says what a site owner most often asks of a
support gateway on a bad day: how long until every affected system is
known to Dell, and is one gateway enough. The queue gives a clear, checkable
answer with the knobs a reader can act on.

## Current state

- `DellSecureConnectGateway/backend/app/engine.py`: `_steps()` builds one
  fault's trace; flows as data (`ANATOMY.flows`), `connection_ledger()`
  classifies them; the collection is "About 12 MB in this twin, which is an
  illustrative size"; `STANDING_FLOWS = ["mqtt-out"]`.
- Counters: `inboundConnectionsFromDell` (0), `sessionsWithoutPolicyApproval`
  (0), `approvalWaitMinutes` (the allowed non-zero).
- No scenario with more than one alert; no queue anywhere in the twin.
  DCI-150 (OpenManage Enterprise maintenance windows) and DCI-070 (storage
  p99 from the queue) are different twins and different questions.

## Proposed design

New pure module `DellSecureConnectGateway/backend/app/storm.py`:

```python
class StormConfig(BaseModel):
    alerts: int                    # N, arriving together (or over a short spread)
    arrival_spread_min: float      # 0 = all at once
    collection_mb: float           # S, estimate unless Dell publishes it
    collection_min: float          # D, time to gather on the iDRAC
    concurrency: int               # c, gateway's parallel collections
    uplink_mbps: float             # B
    dedupe_incident: bool          # backend groups identical alerts

class StormResult(BaseModel):
    first_case_min: float
    last_case_min: float
    bound_by: Literal["collection", "upload"]
    bytes_out_gb: float
    timeline: list[tuple[float, int]]   # minutes, cases open (for the chart)
```

`simulate_storm(cfg)`: an event-driven, deterministic simulation (no
randomness): c collection servers, a processor-sharing link, cases opening
when a collection lands. The closed form above is the test oracle for the
all-at-once case; with a spread the simulation is the answer and the
closed form an upper bound.

Scenario `alert-storm` beside `engine.simulate()`, using the same map and
flows (every connection still opened from the inside, so
`inboundConnectionsFromDell` stays 0 on every step). Frontend: a small
chart of cases open against minutes, with sliders for c and B, and the
`bound_by` verdict in words.

## Implementation steps

1. Read Dell's SCG 5.x user guide and support matrix for: devices per
   gateway, collection behaviour (automatic on alert, per-device
   throttling, duplicate suppression), and any published collection size
   or duration. Record what is found with section names; keep S, D and c
   labelled estimates otherwise.
2. Write `storm.py` and `tests/test_storm.py`: closed form equals the
   simulation for spread 0 on a grid of (N, c, B); `last_case_min` is
   non-increasing in c and in B; `bound_by` flips where the two terms of
   the max cross; bytes out equal N·S (or one collection per incident with
   `dedupe_incident`).
3. Add the `alert-storm` scenario and the inbound-connection check over it.
4. Frontend chart and controls; golden digest for the new endpoint only.

## Acceptance criteria

- The table above reproduces from `storm.py` with its stated estimates.
- With the default settings the UI says "collection-bound" and shows that
  raising B from 20 to 100 Mbit/s leaves the last case unchanged.
- No inbound connection in the scenario; existing trace digests unchanged.

## Effort estimate with reasoning

M (4 to 6 hours). A small deterministic simulation, a closed-form oracle,
one scenario and one chart. Reading Dell's guide for real limits is the
uncertain part.

## Risks

- If SCG throttles collections per device type or suppresses duplicate
  alerts itself, the queue's parameters change; step 1 decides them.
- Collection size varies widely by device (a storage array's log bundle is
  far larger than a server's); the twin offers a device mix later, not in
  this item.

## Status history

- 2026-12-09: Proposed (20:00 ET slot). `engine.py` read on `5a22ed8`;
  every table entry from the closed form in a scratch script; S, D and c
  are estimates.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
