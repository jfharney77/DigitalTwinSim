# TI-012 DellProMaxGB10: two boxes make one node and also one failure domain, so losing either stops the big model

- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
A layer split has no spare half. If the second box reboots or the cable comes out, the surviving unit holds 71 GB of a 141 GB model and can generate nothing. Show the outage, what comes back on its own, and the choice to fall back to a model one box can serve.

## Current state
- `DellProMaxGB10/backend/app/engine.py` traces power through steady state and ends healthy. `main.py` has no scenarios.
- The trace gives the pieces of a recovery: boot, link training, the split load (elapsed 190 to 237 s) and both rates (54.6 tokens/s for the 60 GB model on one box, 13.5 for the pair).
- `split.py` (DCI-145) compares tensor and layer splits, not failure.

## Proposed design
- Scenario `peer-lost`: steady, cable pulled, request fails, peer back, link retrains, model reloads, steady again. Then a branch step: serve the 60 GB model on the surviving box.
- State fields: `tokensLost` (against the healthy rate), `unitsAbleToServe`, `partialModelGb` (71 sitting useless).
- Outage estimate from the trace's own durations: boot, link train and split load, about a minute and a half; at 13.5 tokens/s that is on the order of 1,200 tokens not produced.
- Fallback: the drive read of 60 GB takes about 20 s in the trace and then 54.6 tokens/s of a smaller model. It is a different model and the step says so.
- Map: the cable and the dead unit drop out; the surviving pool is drawn holding half a model, hatched.
- `switchesBetweenUnits` stays 0: there was no second path either.

## Implementation steps
1. Read NVIDIA's DGX Spark clustering guide for behaviour on link loss and any auto-restart.
2. Add scenario support with `GET /api/scenarios` and 404.
3. Script the steps through the engine's existing `fits` and `seconds_per_token`.
4. UI states and `#scenario=peer-lost`.

## Acceptance criteria
- Default trace byte-identical.
- While the link is down, `tokensPerSecond == 0` for the split model and `memoryPoolGb == 128`.
- The fallback step satisfies `fits(60, 1)` and uses the computed single-box rate.
- No step serves the 141 GB model with one unit.
- `tokensLost` equals outage seconds times 13.5 within rounding.

## Sources to confirm
- Whether the runtime keeps the surviving half resident or must reload both; assume reload of both and label it.
- Durations are illustrative trace timings.

## Risks
- Behaviour depends on the serving software (vLLM, llama.cpp RPC, NVIDIA's stack). Name one assumption and keep the claim to "no half can serve alone".
- A reader may think a switch would fix it. A switch adds no copy of the weights; say that once.
