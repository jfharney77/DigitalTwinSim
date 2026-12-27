# DCI-210 Two nodes and a witness across DellNativeEdge's 400 sites: a second node cuts site downtime from about 2,500 to 6.9 site-hours a year, three quarters of what is left is a node failure while the witness link is down, a 99.99 % link does more than a twice-as-fast repair, and the fleet still needs about 70 repair visits a year

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

The NativeEdge twin's idea is "nobody touches the device": `operatorActions`
is 1 (power and a network cable) and never moves, across four hundred
sites with no IT staff. Dell now sells the platform as Dell Distributed
Private Cloud, "formerly NativeEdge", with "two-node high-availability
clusters" (Dell press release, May 2026), and Dell's knowledge base
article 000457924 describes the witness node that NativeEdge two-node
clusters need. The twin says nothing about what happens after deployment,
when hardware fails at a site nobody visits. This item adds an
availability model for one site and the fleet: one node, two nodes, two
nodes with a witness, and which lever (witness link, repair time, node
reliability) moves the fleet's downtime most.

## Model

Per site: two nodes, each failing at rate λ = 1/MTBF and repaired in mean
time R (a visit, since nobody is on site); a witness reached over the WAN,
up a fraction a_w of the time with mean outage 4 h. Quorum is 2 of 3
votes (two nodes and the witness), the standard rule for two-node
clusters; step 1 confirms it for NativeEdge. The site is down when both
nodes are down, or when one node is down and the witness is unreachable
(the survivor holds 1 of 3 votes and stops). A continuous-time Markov
chain over (nodes up ∈ {2, 1, 0}) × (witness reachable or not) gives the
exact steady state; the first-order form is

U ≈ u² + 2u(1 − a_w), u = λR,

against u for a single-node site. Repair visits per year across S sites:
2 · S · 8,760 / MTBF. Site-hours on one node (exposed): 2 · S · u · 8,760.

## Worked table (estimates labelled: MTBF 100,000 h, R 72 h, a_w 99.9 %, S = 400)

| Case | Site down (fraction) | Per site, h/yr | 400 sites, site-h/yr |
|---|---|---|---|
| One node | 7.2 × 10⁻⁴ | 6.3 | 2,521 |
| Two nodes + witness (Markov) | 1.96 × 10⁻⁶ | 0.017 | 6.9 |
| of which both nodes down | 5.2 × 10⁻⁷ | | 1.8 |
| of which one node down, witness unreachable | 1.44 × 10⁻⁶ | | 5.0 |

First-order formula: 1.958 × 10⁻⁶ against the chain's 1.956 × 10⁻⁶.

Which lever (two nodes + witness, from the base case):

| Change | 400 sites, site-h/yr |
|---|---|
| Base | 6.9 |
| Witness link 99.99 % | 2.3 |
| Repair 24 h instead of 72 h | 1.9 |
| MTBF halved to 50,000 h | 17.3 |

Fleet side, base case: about 70 repair visits a year (two nodes per site),
and about 5,000 site-hours a year running on one node, during which the
witness link is the only thing between the site and an outage.

## Motivation

The twin's "nobody touches the device" is true of deployment. The model
shows the two things that follow from it: a second node buys about 365
times less downtime, and most of what remains is the witness's network,
not the hardware, so the witness link deserves the same attention as the
second server. It also puts a number on the visits that "no IT staff"
still implies, which is the cost a reader should weigh against the second
node.

## Current state

- `DellNativeEdge/backend/app/engine.py`: the deployment trace (device
  wakes, proves identity, asks the orchestrator, becomes its role);
  `operatorActions` hero counter; 400-site framing in the README.
- No availability, failure, witness or quorum model in this twin; the
  catalog mentions DellNativeEdge only as a source in DCI-107 and DCI-152.
- Dell KB 000457924 (version 5): the witness node "serves as a critical
  component in the NativeEdge distributed architecture", is needed "for
  NativeEdge 2-Nodes Clusters", runs on Ubuntu 24.04 LTS with at least
  2 cores, 4 GB and 20 GB, and is normally installed from Dell's free
  blueprint; "the cluster primary nodes handle the witness node's
  Lifecycle Management".

## Proposed design

- `backend/app/availability.py` (pure): `site_chain(mtbf_h, repair_h,
  witness_avail, witness_mttr_h)` returning the steady state of the
  six-state chain and its down probability split by cause;
  `first_order(...)`; `fleet(sites, ...)` with visits per year and
  exposed site-hours; `levers(...)` for the four-row table.
- `GET /api/availability` and an `AvailabilityPanel`: three bars (one
  node, two nodes, two nodes + witness) in site-hours per year on a log
  scale, the two causes stacked, and sliders for MTBF, repair time and
  witness availability, each labelled as an estimate.
- A use-case note tying it to the twin's 400 sites and to where the
  witness runs (on site or central), which changes whether WAN outages
  hit many sites at once; the first version treats sites as independent
  and says so.

## Implementation steps

1. Read Dell's NativeEdge / Distributed Private Cloud HA documentation
   for the quorum rule and where the witness may run; record what it says
   in `sources.json`, and adjust the chain if the rule differs from 2 of 3.
2. Write `availability.py` with both tables pinned; test the chain against
   the first-order form (within 1 % at the base case) and that the down
   probability is the sum of its two causes.
3. Add the endpoint, the panel and the use-case note; label every input
   as an estimate unless sourced.
4. Leave the deployment trace and its golden digest unchanged.

## Acceptance criteria

- Both tables reproduced in tests; one-node and two-node rows differ by
  more than 300×.
- The panel states the quorum rule and its source.
- Deployment trace, `operatorActions` and golden digest unchanged.

## Effort estimate with reasoning

M: a six-state chain solved by linear algebra, a sweep, an endpoint and
a panel. About 4 hours, plus the documentation read in step 1.

## Risks

- MTBF, repair time and witness availability are estimates; the lesson
  (the witness's link is most of the remaining downtime) holds across the
  ranges in the table but the absolute hours do not.
- A central witness shared by many sites makes WAN outages correlated;
  independence understates fleet-wide bad days. Named as a follow-up.

## Status history

- 2026-12-11: Proposed (04:00 ET slot). The twin's README and engine read
  on `add-ai-factory-twins` 5a22ed8; Dell's May 2026 press release and KB
  000457924 read 2026-12-11; tables from a deterministic scratch script
  (Markov chain and first-order form).
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
