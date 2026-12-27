# 46. Customer setups for NVIDIA-centred deployments

- **Category:** Content and provenance
- **Effort:** medium (about a week)
- **Status:** built 2026-11-25 — `NERSC-Doudna/`, `Isambard-3/`, `Lambda-QuantumX-Photonics/`. Two of the three are not Dell deployments and say so; the representative inference-service page the spec proposed was not built, because the section requires a verifiable customer.

## Problem

The seven customer setups are Dell-centred. The NVIDIA twins name sourced deployments (NERSC Doudna, Isambard 3 on Grace, a co-packaged-optics deployment) that no page draws.

## Proposal

Add three setup pages assembled from the NVIDIA and Dell twins together.

## Design notes

- Candidates: NERSC Doudna (XE8812, Quantum-X800), Isambard 3 (Grace), and one inference service built on NIM, Triton and Run:ai marked representative.
- Follow the existing rules: sourced facts only in prose, basis tags per block, a ratio badge where fewer units are drawn.
- Add `sources.json` and walkthrough data for each.

## Acceptance checks

- `CustomerSetup/tests/test_links.py` passes with the new folders.
- Every block is tagged sourced, inferred or representative.

## Risks and open questions

- Public detail on some sites is thin; draw less and label more.
