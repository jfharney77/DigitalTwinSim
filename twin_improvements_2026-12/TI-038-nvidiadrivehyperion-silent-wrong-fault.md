# TI-038 NvidiaDRIVEHyperion: two computers can notice that they disagree, but two cannot vote on which one is wrong
- **Category:** Scenario
- **Priority:** P1
- **Status:** Proposed
- **Effort:** L
- **Added:** 2026-12-12

## Summary
Both of the twin's faults are fail-silent: the bad computer stops talking and everyone knows which
one it was. Add the harder fault, a computer that keeps sending well-formed wrong commands.

## Current state
- `NvidiaDRIVEHyperion/backend/app/engine.py`: the script faults channel A at a known instant;
  `HANDOVER_GAP_MS = 120` covers detection and switch.
- `doublefault.py` (`both-computers-fault`) is two silent faults.
- `anatomy.py`'s cross-check region says it acts when the driving channel "goes silent or reports a
  fault". Nothing covers a channel that does neither.

## Proposed design
New pure module `wrongoutput.py`, scenario `silent-wrong-answer`, same state shape plus
`commandErrorMm` (lateral drift from the intended path) and `disagreeMs`.

Steps: cruise; A's steering output goes wrong while its heartbeat stays good; the cross-check sees
two different commands; neither side can prove the other wrong; an arbiting rule decides; stop.

Offer three rules as data, chosen by query parameter, all labelled illustrative:
1. `self-check`: the faulty channel's own monitor catches it (fast, but it is the broken part).
2. `plausibility`: each channel's classical safety stack vetoes commands outside an envelope.
3. `third-voter`: a small third judge, drawn as a ghost region Hyperion's material does not name.

Drift for a constant wrong lateral acceleration a over time t is a t^2 / 2. With a = 2 m/s^2
(estimate): 0.25 m at 0.5 s, 1.0 m at 1 s. A 1.9 m car in a 3.5 m lane has 0.8 m each side, gone
after 0.89 s, about 22 m of road at 90 km/h.

UI: the VehicleView draws the drift against the lane edge; `#scenario=silent-wrong-answer`.
The default trace and `both-computers-fault` stay byte-identical.

## Implementation steps
1. Write the module and the drift arithmetic in integer millimetres, like `gap_millimetres`.
2. Register it in `GET /api/scenarios`; unknown rule or id returns 404.
3. Add the lane-edge strip to the frontend and the scenario to `smoke.json`.
4. Level the step prose at five levels.
5. Add one sentence to the cross-check region: detecting disagreement is not locating the fault.

## Acceptance criteria
- With no arbiting rule the trace never assigns authority by "the other one is wrong".
- Drift equals a t^2 / 2 at each step and crosses 800 mm at 894 ms for a = 2 m/s^2.
- Each rule has a distinct detection time and a distinct failure it cannot catch.
- The faulted channel's heartbeat flag is true through detection.
- Default digests in `tests/test_scenarios.py` are unchanged.

## Sources to confirm
- Reread the Autonomous Vehicles Safety Report and the Halos page (both in the README) for what
  they say about diverse stacks and monitors; quote only what is there.
- Lateral acceleration, detection times and vehicle width are estimates. NVIDIA publishes no
  arbitration.

## Risks
- It could read as a claim that Hyperion cannot handle this. The copy must say NVIDIA publishes no
  mechanism and the twin is comparing designs.
- A constant wrong acceleration is the simplest error shape; real faults may be intermittent.
