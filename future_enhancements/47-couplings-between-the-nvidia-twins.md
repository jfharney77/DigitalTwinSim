# 47. Couplings between the NVIDIA twins

- **Category:** Content and provenance
- **Effort:** large (several weeks)
- **Status:** one of three built 2026-11-25 — `c9` (MIG partition → Run:ai pool). Triton → NIM and Kyber → PhysicsRackPower were refused for having no quantity that crosses; `compose/tests/test_not_admitted.py` pins why.

## Problem

`compose/` couples eight pairs of Dell and physics engines with an asserted identity across each seam. The NVIDIA twins describe a stack whose layers feed one another and are coupled only in prose.

## Proposal

Add couplings where a real quantity crosses: MIG's partition into Run:ai's pool, Triton's batches into a NIM's GPU time, and Kyber's busbar watts into `PhysicsRackPower`.

## Design notes

- Each coupling needs an identity or it is not admitted, per the house rule: for example GPU-seconds requested equals GPU-seconds granted plus queued.
- Depends on the narrative twins accepting parameters (spec 27).
- Add one preset chain: quota, partition, serve.

## Acceptance checks

- Each coupling has a `compose/tests/test_c*.py` with a stated tolerance.
- `test_determinism.py` and `test_seam_integrity.py` pass.

## Risks and open questions

- Time bases differ (microseconds to hours); use the integral-conserving resampler.
