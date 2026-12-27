# 26. Failure scenarios for the NVIDIA twins

- **Category:** Teaching
- **Effort:** large (several weeks)
- **Status:** superseded 2026-12-04 by spec 51, which built a failure scenario on all twenty NVIDIA twins.

## Problem

Ten Dell twins serve a failure trace beside the happy path. None of the NVIDIA twins does, though several were built around a fault and have an obvious second case.

## Proposal

Add one failure scenario each to five twins, on the established pattern (`?scenario=<id>`, `GET /api/scenarios`, 404 for unknown ids, `#scenario=` in the UI).

## Design notes

- Candidates: RTX 5090 `half-seated-connector` (sense pins read no power); BlueField-3 `left-in-dpu-mode` (the host changes policy); NIM `no-profile-fits`; Run:ai `non-preemptible-over-quota`; MIG `uncontained-memory-error` (the whole GPU is reset).
- The happy path is pinned byte-identical or by digest in each twin, as the existing ten do.
- Each scenario states where it is the twin's reading and where it is documented behaviour.

## Acceptance checks

- Each scenario has its own test file asserting its invariant and the unchanged happy path.
- Each gets a "When it goes wrong" stop in the course.

## Risks and open questions

- Three of the five rest on behaviour the agents found undocumented; research first.
