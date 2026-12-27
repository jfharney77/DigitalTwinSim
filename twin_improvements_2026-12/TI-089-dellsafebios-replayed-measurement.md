# TI-089 DellSafeBIOS: deciding off the host is only half the guarantee, because a host that owns the measuring agent can send yesterday's measurement
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The reference and the comparison live in Dell's cloud, but the README says the
measurement is taken by an agent in Windows. An attacker with administrator rights who
patches the firmware could also answer each check with the saved good hash. The verdict
is then a pass, decided off the device, about an image nobody measured. A freshness
challenge bound to the read would close replay; whether the product has one is
unpublished.

## Current state
`DellSafeBIOS/backend/app/engine.py`: `measure(image)` is a SHA-512 over fixed blocks
and `REFERENCE` is held off device; the check compares strings, so any sender of
`REFERENCE` passes. The tamper step changes 54 bytes. `scenarios.py` (DCI-155) is the
offline laptop. No scenario attacks the agent, and a grep for "replay" or "nonce" finds
nothing.

## Proposed design
Add scenario `lying-agent` after the tamper step, with `?challenge=none|nonce|rooted`:
- none: the cloud accepts the hash; the replayed value passes; `verdictsDecidedOnHost`
  is still 0 and ground truth says 54 bytes differ.
- nonce: the answer must be a hash over nonce plus image; a saved value fails, but an
  agent holding a clean copy of the image computes it and passes.
- rooted: the measurement and signature come from hardware below the OS (a design
  option, named as not a claim about SafeBIOS); the replay fails.
The three rows are computed by running the comparison, with a counter `falsePasses`. The
trust map marks the agent as inside the attacker's reach.

## Implementation steps
1. Search Dell's Trusted Device documentation for signing, nonce or anti-tamper
   statements about the agent and result; record found or not found.
2. Add functions beside `measure` without changing it; add the scenario and tests,
   including purity.
3. Leveled copy; say that the scenario is a threat model, with no known exploit claimed.

## Acceptance criteria
- none: a pass with `differingBytes == 54`, `falsePasses == 1`.
- nonce with saved hash: fail. Nonce with a retained clean image: pass.
- rooted: fail in both attacker variants.
- `verdictsDecidedOnHost == 0` in every row.
- Default and offline-laptop traces are byte-identical.

## Sources to confirm
Nothing about the product's anti-replay measures may be asserted either way until step
1. The attacker's abilities are assumed. No URL has been read for this spec.

## Risks
This can read as a vulnerability claim against a named product. Title the panel "what
the twin cannot confirm", state the assumption in the first step, and drop to the
generic design comparison if Dell documents protection.
