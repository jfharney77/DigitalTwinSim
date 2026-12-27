# PhysicsFleet — cloud & edge fleet-operations simulator

Fifth app of the physics suite (`physics_specs/04-cloud-edge-automation.md`,
plan in `physics_specs/BUILD_PLAN.md`). One Archetype-D fleet engine —
sites × nodes, N+1 placement math, deterministic wear faults (one per
3,000 node-days), monthly release waves against a 16 h/day ops budget,
config drift — with the **admin-hours ledger** as the teaching
instrument. Tick = one sim-day.

Five personalities, each pinned by tests:

- **VxRail** — the lifecycle bundle: rolling updates under N+1 with
  zero outage minutes vs manual mode's sawtooth version currency;
  the 3-node trap opens an exposure window a fourth node would close.
- **Private Cloud** — a second stack adds ~25% to the patch wave under
  one control plane (100% under manual ops); every whole VM of growth is
  a workload deploy charged to the ledger at the catalog (0.25 h) or
  hand-built (16 h) rate. All estimates. Guided scenarios may carry
  `variants`, which the UI runs side by side in a table by the diagram.
- **APEX** — pure Archetype F: as-a-service (base + 1.5× overage) vs
  ownership that must buy the demand peak. Spiky demand flips the
  $/VM-hour ranking to as-a-service; steady flips it back — both
  directions asserted. The buffer prices outage-vs-air.
  The 1.5× overage is a generic consumption model, not Dell's rate
  card: Dell states APEX Infrastructure (Flex on Demand) bills
  committed plus metered buffer at a single rate with no overage fees.
- **NativeEdge / Distributed Private Cloud** — 0.5 h zero-touch vs
  8 h site visits (the 500-store bill ≈ 15×); single-node faults are
  truck-roll days, 2-node HA makes them failovers; WAN outages mean
  autonomy + drift, reconciled on reconnect.
- **Automation Studio** — the same bad change costs 0 minutes gated
  and 240 ungated; pipelines double as drift enforcement.

The automation gap lives in the constants table itself
(`test_the_automation_gap_is_an_order_of_magnitude_in_the_table`).

## Faults belong to a site (TI-077)

Every fault strikes one site, rotating around the fleet. Headroom, tolerance,
capacity and exposure are judged at that site, so a spare node in one store
cannot take another store's VMs, and two faults in two 2-node sites are two
failovers. With more than one site, **outage minutes and exposure days are per
average site** (a site that is down counts its 1/sites share), availability is
1 minus those minutes over the elapsed minutes, and each tick carries
`exposedSites`. A one-site fleet's trace is unchanged.

Across sites the weekly 120-minute capacity charge applies only when demand is
above installed capacity; a fault's shortfall is charged once, on the day it
lands. A one-site fleet keeps the older rule (demand above healthy capacity).
Two recorded findings are still open and kept as strict xfails in
`tests/test_properties.py`: negative availability at a single-node edge site on
day 0, and a truck roll counted twice under manual ops.

## Staged rollouts (DCI-083)

`config.rollout` decides how a bad change's release reaches the fleet. The
default, `all-at-once`, is the original model: the bad change costs a fixed
240-minute outage, and every existing trace and digest is unchanged. The
other modes (`constant-rate`, `stages`, `optimal`) send the release out
along a path n(t), count the evidence as exposure in node-days, stop on the
first symptom (or not, with `stopOnSymptom: false`), and scale the outage by
the nodes reached. The math is `backend/app/rollout.py`; the derivations
and both of the spec's tables are in [`spec_rollout.md`](spec_rollout.md).
The release's hazard (`scenario.release`, 0.05 symptoms per node-day,
optionally under a Gamma prior) is illustrative, and the page says so.

The trace places the symptom at the median exposure (ln 2 / λ = 13.9
node-days) so it stays deterministic, and the summary reports the expected
blast radius beside it. The guided scenario `widen-on-evidence` runs the
500-store fleet five ways: constant rate 50.1 expected (47.1 in the trace),
a 10-store canary for 3 days 19.0, the optimiser's five stages over 12.5
days 10.2, no stop rule 500.

One correction to the spec: the patch budget (80 stores a day, 16 h ÷
0.2 h) is a floor on time. A rollout inside the 6.25-day patch window must
patch at full speed throughout, so there the constant rate is the only
feasible plan. The spec's 12.6 for "the optimal shape over the same 6.25
days" assumes instant patching; it is shown as the bound it is
(`respectPatchBudget: false`, 12.9 in five stages, flagged as not
feasible). The monthly patch wave is not staged: its hours and version
currency are as before, including the small fleets that show 100 % current
every tick (the open DCI-066 question).

## Run

```
./scripts/start_all.sh     # backend :8035 background, frontend :5208 foreground
./scripts/stop_all.sh
```

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`
Frontend unit tests: `cd frontend && npm test` (node --test)

## The Nodes band

The map's Nodes band is one tile per node, bucketed above 48 nodes (the
legend states the bucket, for example "1 tile = 11 nodes"). A tile is green
when healthy and red with a slash when it holds a failed node. A blue stripe
across the top marks the tiles the monthly release has reached
(`versionCurrentPct`), a dashed blue outline marks the next tile while an
update is in progress, and an amber dot marks drift (`driftCount`, with "+k"
on the last dot when there are more drift items than tiles). While
`exposure` is true a red bracket above the band reads "one more failure
loses service" with the exposure days so far.

The engine counts nodes and does not track each one, so the tiles are ordered
for reading: failed first, then the updated ones, then the rest, with drift
dots filled from the right. A tile's position means nothing from one day to
the next, and the caption under the band says so. All of it comes from
`frontend/src/nodeTiles.ts`, tested in `frontend/test/nodeTiles.test.ts`
against traces saved by `backend/tests/test_frontend_fixture.py`.

`#scenario=<id>&day=<N>` opens a guided scenario paused on day N, for example
`#scenario=three-node-trap&day=20`, the day the trap's exposure opens.

## Companions

Narrated twins: `DellVxRail/` (:5179), `DellPrivateCloud/` (:5198),
`DellNativeEdge/` (:5187) — their invariants (controlPlanes==1,
operatorActions≤1) reappear here as line items on the hours ledger.

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.
