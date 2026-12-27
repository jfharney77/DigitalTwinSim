# TI-063 DellPowerSwitchZ9964F: A bigger radix means fewer parts to fail and more endpoints behind each one, and which matters depends on whether the job spans the fabric
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin counts switches, hops and link ends as cost. They are also failure sources and blast radii. Add a panel that turns the same counts into interruptions per week and endpoints stranded per failure.

## Current state
- `DellPowerSwitchZ9964F/backend/app/engine.py` computes, at 131,072 endpoints: 768 switches and 524,288 link ends on two tiers, against 2,560 and 786,432 on three.
- No rate, failure or blast radius exists in the twin.
- DCI-158 covers optics temperature and fan power, not failures.

## Proposed design
- Pure functions over the existing counts:
  - `endpoints_per_leaf = radix / 2`: 256 here, 128 for the 51.2T design.
  - `leaves = endpoints / endpoints_per_leaf`: 512 against 1,024.
  - `interrupts_per_day = switches × 24 / mtbf_switch + link_ends × 24 / mtbf_end`.
  - `stranded_endpoint_hours_per_year`, from leaf failures only.
- Results with estimated MTBFs of 200,000 h a switch and 5,000,000 h a link end:

| | Two tiers | Three tiers |
|---|---|---|
| Switch failure, one every | 260 h | 78 h |
| Link-end failure, one every | 9.5 h | 6.4 h |
| Endpoints cut off by one leaf | 256 | 128 |

- Two results that do not depend on the MTBFs: a job spanning the whole fabric is interrupted less often in proportion to part count; and with equal per-switch rates, leaf failures strand the same endpoint-hours either way, in half as many, twice as large pieces.
- Sliders for both MTBFs. Link ends dominate, so the optics count is the reliability story.
- The trace stays byte-identical.

## Implementation steps
1. Add `reliability.py` using `switches_needed`, `optics_needed` and `radix_for`.
2. Route `GET /api/reliability` and a panel under the counters.
3. Highlight one leaf's pod on the map with its endpoint count.
4. Tests for the two MTBF-independent results.

## Acceptance criteria
- At 131,072 endpoints the counts match the trace's fields exactly.
- `leaves × endpoints_per_leaf == endpoints` for both radices.
- The stranded endpoint-hours are equal for both designs at any MTBF.
- The switch-interrupt ratio is 2,560/768 at any MTBF.
- Every rate shown is labelled an estimate.

## Sources to confirm
- Neither MTBF is sourced. Dell may publish a switch MTBF in a spec sheet; if read, use it for this switch and keep the other as an estimate.
- Real builds group eight 200G links per 1.6T module, so one module failure takes several link ends; note this changes the absolute rate, as the README already says for optics counts.
- Spine failures reduce bandwidth (1 of 256 paths here); state it, do not count it as an interruption.

## Risks
- Higher-power chips may fail more often than smaller ones; the equal-rate assumption must be on screen.
- Checkpoint-restart cost is what turns interrupts into lost time; leave that to the training-pace work in DCI-012.
