# 27. Graded labs for the narrative twins

- **Category:** Teaching
- **Effort:** large (several weeks)
- **Status:** built 2026-12-05 on the five named twins — NvidiaTriton, NvidiaRunAI, NvidiaMIG, NvidiaKyber800VDC and NvidiaGSync take inputs through a `POST` on the trace endpoint and carry three graded labs each (`#labs`, `twinkit/labs.py` unchanged; the default `GET` is byte-identical). The course has four lab stops, not five, because MIG and Run:ai share a module and a module carries one. Kyber's efficiency budget and G-SYNC's ranges are exercise rules and say so.

## Problem

Labs exist only in the sixteen scenario-driven physics apps. The narrative twins play one fixed trace, so a learner can watch and never has to decide anything.

## Proposal

Give selected narrative twins a small set of inputs and three graded labs each, using `twinkit/labs.py` unchanged.

## Design notes

- Start where the engine already computes from parameters: Triton (delay and batch size), Run:ai (quotas), MIG (the partition), Kyber (voltage and stage efficiencies), G-SYNC (panel range).
- Expose the parameters through a `POST` on the trace endpoint; `GET` keeps returning today's default trace.
- Delivered work is always a criterion and every stated constraint is measured from the trace, per `docs/LAB_PATTERN.md`.

## Acceptance checks

- `assert_lab_invariants` passes for each new lab.
- The default `GET` response is byte-identical to today's.

## Risks and open questions

- Parameterising a hand-authored trace can break its leveled prose; keep prose keyed to phases, not numbers.
