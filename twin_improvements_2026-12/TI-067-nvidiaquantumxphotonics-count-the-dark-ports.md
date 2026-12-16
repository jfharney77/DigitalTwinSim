# TI-067 NvidiaQuantumXPhotonics: With no module to swap, the number of ports that fail together is the first clue to which part failed
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
A technician's usual first move on a bad optical port is to swap the transceiver and see whether the fault moves. Co-packaged optics removes that move. Add a fault-finding scenario that works from the count and pattern of dark ports.

## Current state
- `NvidiaQuantumXPhotonics` fails a laser module (8 ports, `laserswap`) and a sub-assembly (6 ports, `enginefault`). The trace names the failed part from the start.
- `engine.py` holds the counts: 144 ports, 4 lanes a port, 8 lanes an engine, 8 lasers a module each serving one port's lanes, 6 ports a sub-assembly.
- DCI-126 draws each part's blast radius; DCI-130 counts port-hours a year. Neither covers diagnosis or a single-port fault.

## Proposed design
- A decision table computed from the counts:

| Ports down together | Candidates | First action | Field repair |
|---|---|---|---|
| 1 | connector, fibre, far end, one laser | clean and reseat at the faceplate | yes for the first three |
| 2 | one optical engine, or two coincidences | loopback test | none documented |
| 6 | one sub-assembly | loopback test | none documented |
| 8 | one laser module | replace the module | yes, by NVIDIA service |

- `GET /api/lightpath?scenario=one-port-dark`: `steady → one port errors → clean connector → still down → move fibre → loopback → verdict`. A control picks the true cause, and the same steps give different verdicts.
- Beside it, the pluggable build's sequence, which is one step shorter because the module swap isolates the switch side.
- Port-to-part wiring is not published; draw the grouping as counts and say which ports are a twin's choice.
- The default trace stays byte-identical.

## Implementation steps
1. Read NVIDIA's hardware manual and troubleshooting pages for the Q3450-LD: loopback tools, per-port diagnostics, what a user may clean or replace.
2. Add `diagnosis.py`: `candidates(ports_down)` from the constants.
3. Add the scenario branches to `scenarios.py`.
4. UI: a cause picker and the table; deep link; tests; `smoke.json`.

## Acceptance criteria
- `candidates(n)` derives 2, 6 and 8 from engine constants, not literals.
- Every scenario branch ends on the true cause or states that it cannot be separated further.
- A connector fault is fixed with no part replaced and one port affected.
- No branch invents a repair for an engine fault.
- Happy path and `laser-source-fails` unchanged.

## Sources to confirm
- Per-port optical power or error telemetry on a co-packaged switch may well exist and would shorten the sequence; read before writing the steps.
- Whether one laser failing inside a module darkens exactly one port depends on the fibre map, which is not published; label it.
- Contamination being a common optical fault needs a cited source before the page says "common".

## Risks
- Overstating what is lost: the switch has diagnostics, only the swap test is gone. Word the lesson that way.
- The table looks authoritative; mark it as the twin's reasoning from part counts.
