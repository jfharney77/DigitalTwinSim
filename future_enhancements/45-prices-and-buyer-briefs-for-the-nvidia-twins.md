# 45. Prices and buyer briefs for the NVIDIA twins

- **Category:** Content and provenance
- **Effort:** small (a day or two)
- **Status:** built 2026-11-25 — twenty NVIDIA prices, recurring prices with `termYears`, and the `robot-startup` and `gpu-pool` briefs.

## Problem

A twin joins the buying scenarios only when it has a `prices.json` entry. None of the twenty NVIDIA twins has one, so a buyer cannot put a Jetson, a DPU or a software licence in a basket.

## Proposal

Add illustrative prices and two new buyer briefs that need them.

## Design notes

- Briefs: a robotics start-up choosing an edge module and a safety platform; a platform team sharing a GPU pool among three groups.
- Software twins need a per-GPU-per-year price type; extend `evaluate.js` to handle a recurring price.
- Regenerate `catalog.js` with `gen_catalog.py`.

## Acceptance checks

- `pytest scenarios` passes.
- Both briefs have at least one passing and one failing basket in the tests.

## Risks and open questions

- Every price is illustrative and the page must keep saying so.
