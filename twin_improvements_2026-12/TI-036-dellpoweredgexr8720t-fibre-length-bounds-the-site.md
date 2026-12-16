# TI-036 DellPowerEdgeXR8720t: one sled can serve a cell site only if its radios are close enough, because light in fibre spends about 5 microseconds a kilometre of a fixed fronthaul delay budget
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin sizes a site by ports and cores and gets one server. A Cloud RAN planner also has to decide where that server sits: at the mast, or at a hub serving several masts. Fronthaul (the link from DU to radio) has a tight one-way delay budget. With a 100 microsecond budget (to confirm) and about 4.9 microseconds per kilometre in fibre, the radios can be at most about 20 km of fibre away, less for every switch on the way.

## Current state
- `DellPowerEdgeXR8720t/backend/app/engine.py`: `SITE` is 3 sectors, 6 radios per sector, 16 cores per sector; `servers_needed(SITE, SLED)` is max of the port and core quotients.
- `holdover.py` and the timing scenarios (DCI-144) cover time error, not path delay.
- I found no distance, fibre or latency budget in the app's data; "fibre" appears in prose only.

## Proposed design
- Pure module `backend/app/reach.py`: `max_km(budget_us, hops, us_per_hop)` and `placement(distances_km)` giving which masts a hub sled can serve.
- Extend the calculation to pooling: a hub serving k sites needs `servers_needed` of the summed demand, so ports run out first (18 radio ports per site against 24 per sled): report sleds for 1 to 6 sites under direct fibre and under an aggregation switch (stated as an assumption that changes the port count).
- `GET /api/reach`. UI: a `#reach` page with masts on a line, a draggable hub, the reach circle, and the sled count.
- The counter for one site stays 1; the trace is unchanged.

## Implementation steps
1. Read the O-RAN fronthaul delay categories (or eCPRI/IEEE 802.1CM) and 3GPP split 7.2x material; record the budget used.
2. Write `reach.py` with tests; endpoint; leveled prose; page; smoke route.

## Acceptance criteria
- At 100 us, 0 hops and 4.9 us/km the reach is 20.4 km.
- Each hop strictly reduces reach by us_per_hop/4.9 km.
- With direct fibre, two sites of 20 ports each need 2 sleds; the figure matches `servers_needed`.
- A mast beyond reach is reported unservable, not served by adding sleds.
- `GET /api/cellsite` and its scenarios are byte-identical.

## Sources to confirm
- The 100 us budget and per-hop delay are not read yet; show them as inputs with estimate labels.
- 4.9 us/km follows from a group index near 1.47.
- That the sled's ports can terminate an aggregated fronthaul is not stated by Dell beyond port types.

## Risks
- Budgets differ by radio and vendor category; let the reader choose it.
- Do not imply Dell specifies a maximum distance.
