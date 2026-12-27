# TI-013 DellProMaxGB300: a 1,600 W supply does not fit a 15 A office outlet, and the twin's wording suggests it does

- **Category:** Correctness
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The copy says 1.6 kW is about what a North American 120 V outlet sustains. 1,600 W is the supply's output; the wall delivers more than that to it. A 15 A circuit carries 1,440 W continuously (80% of 1,800), and a 20 A circuit 1,920 W. Separate output from input and add a circuit check.

## Current state
- `DellProMaxGB300/backend/app/anatomy.py` (`psu` region), `tour.py` (about line 124) and `catalog.py` ("About the most a North American 120 V outlet sustains") state the sentence, citing ServeTheHome. They also say NVIDIA asks for a 20 A circuit.
- The trace's `powerWatts` peaks at 1,450 (prefill) and holds 1,150 in decode. Neither is labelled wall or DC.
- No counter or table relates the figures to a circuit. DCI-154 is about memory placement.

## Proposed design
- Pure `circuit_table(dc_watts, efficiency=0.92)` for 120 V 15 A, 120 V 20 A and 230 V 16 A: wall watts, amps, continuous limit, margin.
- Declare `powerWatts` as DC load (and say so in the model) and derive `wallWatts`.
- Figures at an estimated 92%: nameplate 1,600 W is 1,739 W and 14.5 A; prefill 1,450 is 1,576 W and 13.1 A; decode 1,150 is 1,250 W and 10.4 A.
- So the trace's sustained load fits a 15 A circuit with about 190 W to spare for everything else on it; the peak and the nameplate do not.
- Rewrite the three strings: a 20 A circuit is what NVIDIA asks for, and why.
- A "shared circuit" slider (other load on the same breaker, default 0).
- UI: a small gauge per circuit on the inference page. Tour script keeps its beat with the corrected sentence.

## Implementation steps
1. Re-read the ServeTheHome sentence, NVIDIA's DGX Station power note and Dell's specification for input current.
2. `circuit_table`, the `wallWatts` field, endpoint.
3. Edit strings at all five levels and the tour.
4. Gauge component; golden accept with the reason.

## Acceptance criteria
- `wallWatts == powerWatts / efficiency` rounded, 0 when off.
- The 15 A continuous limit is 1,440 W and the table marks the nameplate over it.
- No served string says 1,600 W is what a 15 A or unspecified 120 V outlet sustains.
- Step labels, tokens per second and memory figures are unchanged.

## Sources to confirm
- The 80% continuous rule (US NEC) and Dell's published maximum input current. The 92% efficiency is an estimate, as is every trace wattage.

## Risks
- If Dell's trace watts were meant as wall watts, amps drop slightly (1,450 W is 12.1 A, still above 12). State the choice.
- Do not turn this into electrical advice beyond the ratings.
