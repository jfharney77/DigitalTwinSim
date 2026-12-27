# TI-133 DellPowerMax: with SRDF/Metro, losing the link and losing the preferred site look the same to the other array, so without a witness a site fire can stop both
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** L
- **Added:** 2026-12-12

## Summary
The use case promises that losing a whole site "moves nothing but path
traffic". That depends on something outside both arrays deciding which side
may keep writing. Show the two failures with and without it.

## Current state
- `DellPowerMax/backend/app/usecases.py` ("Mission-critical database with
  zero-RPO SRDF/Metro") and `catalog.py` describe active/active volumes on two
  arrays and commit at both before acknowledging.
- No file in `backend/app` mentions a witness or bias (searched 2026-12-12).
- The trace is a cold power-on of one array; `?scenario=battery-aging` is the
  only scenario.
- PhysicsStorage models SRDF distance latency, not link or site failure.

## Proposed design
- A pure `metro.py` and a second page panel, not a change to the power-on
  trace: `GET /api/metro?failure=link|preferred-site|other-site&arbiter=bias|witness`.
- State per step: each site's serving flag, `acked_writes_divergent` (hero
  counter, always 0), `rpo_writes_lost` (0), and `service` (up or stopped).
- Cases:
  - link lost, bias: preferred side serves, the other stops. Service up.
  - preferred site destroyed, bias: the survivor cannot tell this from a link
    loss, so it stops. Service stopped until an operator forces it.
  - preferred site destroyed, witness at a third site: witness reaches the
    survivor, which serves.
  - other site destroyed: preferred side serves under either arbiter.
- A counterfactual row "both sides keep writing" shows the divergence counter
  rising, to explain why stopping is chosen.
- Drawing: two array boxes, a link, and a witness above; the cut element is
  crossed out; each side is marked serving or stopped.
- Use-case text gains one sentence: a witness is part of the zero-downtime
  design, and belongs in a third failure domain.

## Implementation steps
1. Write `metro.py` as a small state machine with AST purity and the table of
   six outcomes as tests.
2. Add the endpoint through `apiFetch`, the panel on `#usecases`, and levels
   1, 3 and 5.
3. Add the witness to the use case's build sheet as a catalog option.

## Acceptance criteria
- Six combinations (three failures, two arbiters) produce the table above.
- `acked_writes_divergent == 0` on every step of every real case.
- Exactly one case ends with both sides stopped: preferred site destroyed
  under bias.
- The witness is never drawn inside either site.
- `GET /api/poweron` with and without `battery-aging` is byte-identical.

## Sources to confirm
- Dell's SRDF/Metro technical notes: bias, Witness (array) and vWitness,
  and what happens when the witness is also unreachable. The six outcomes
  above are this spec's reading of the standard quorum problem and must be
  checked against them before building.
- Timings are not modelled.

## Risks
- PowerMax may re-evaluate which side is preferred before a planned event, or
  apply further witness criteria; the model must say what it leaves out.
- A two-site diagram invites latency questions; link to the PhysicsStorage
  `sync-distance` scenario and do not repeat it.
