# DCI-290 Fingers, tries and the false-accept budget in DellSafeID: Microsoft's sensor limits (FAR under 0.001 % or 0.002 %) multiply by every finger enrolled and every try allowed, so ten fingers and five tries on a small sensor is about 1 in 1,000 for a stranger, worse than a random four-digit PIN with the same five tries; and bad-finger days, not the average reject rate, set how often people fall back to the PIN

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

DellSafeID's one idea is where the fingerprint secret lives: on the
ControlVault chip, never on the host (`credentialBytesOnHost` = 0). It
says nothing about how good a fingerprint match is, and that is the other
half of the security story an administrator sets policy on: how many
fingers to let users enrol, how many tries before lockout, and what the
help desk will see.

Microsoft's Windows Hello biometric requirements set the sensor limits:

| Sensor | FAR | Effective real-world FRR |
|---|---|---|
| Large area (≥ 160 × 160 px at ≥ 320 dpi) | < 0.001 % | < 10 % with anti-spoofing |
| Small area (< 160 × 160 px) | < 0.002 % | < 10 % |
| Swipe | < 0.002 % | < 10 % |

A FAR is per comparison. An impostor's attempt is compared against every
enrolled finger, and they get several attempts:

```
P(impostor in) = 1 − (1 − FAR)^(m · k)     m fingers enrolled, k tries
```

## Motivation

| Sensor | Fingers | Tries | Chance a stranger gets in |
|---|---|---|---|
| Large | 1 | 1 | 1 in 100,000 |
| Large | 1 | 5 | 1 in 20,000 |
| Large | 2 | 5 | 1 in 10,000 |
| Large | 10 | 5 | 1 in 2,000 |
| Small | 2 | 5 | 1 in 5,000 |
| Small | 10 | 5 | 1 in 1,000 |

A random four-digit PIN with five tries is 5 in 10,000, 1 in 2,000. So
"enrol all ten fingers for convenience" on a small sensor is twice as easy
to beat by chance as that PIN, which is a policy lesson the twin can teach
with numbers it already half carries.

The reject side is a fleet lesson. With 1,000 users signing in 8 times a
day:

- At a flat 10 % FRR, there are about 800 retries a day, and five
  failures in a row (a fall back to the PIN) is about 1 in 100,000 sign-ins:
  0.08 a day.
- Real failures cluster: a dry, wet or cut finger fails for the whole
  day. With 5 % of user-days "bad" at a 50 % reject rate and the rest at
  5 % (same 7.25 % average), PIN fallbacks become about 12.5 a day, about
  780 times what the average rate predicts. Policy and help-desk sizing
  must use the clustered model.

## Current state

- `DellSafeID/backend/app/engine.py`: the trace follows one enrolment
  and one sign-in, then a compromised host; holdings ledgers compute
  `credentialBytesOnHost` and `sessionBytesOnHost`. Match quality, error
  rates, enrolled-finger count and lockout are absent (no "FAR", "FRR",
  "false accept" anywhere in the twin).
- DCI-186 draws the link traffic on `VaultView`; no other item or
  `future_enhancements` spec touches biometric error rates.

## Proposed design

### `DellSafeID/backend/app/biometrics.py` (pure)

```python
def impostor_accept(far: float, fingers: int, tries: int) -> float
def pin_guess(digits: int, tries: int) -> float           # tries / 10**digits
def fallback_rate(users: int, signins: int, tries: int,
                  frr_good: float, frr_bad: float, bad_day: float) -> dict
    # returns retries/day, fallbacks/day (clustered) and fallbacks/day
    # (if the same average FRR were independent), for the comparison
```

Sensor classes and their limits are data with Microsoft's page as the
source. `frr_good`, `frr_bad` and `bad_day` are estimates and say so.

### Twin changes

- `GET /api/biometrics` returns both tables for the default policy.
- A "Policy" panel beside the trace: sliders for sensor class, fingers
  (1 to 10) and tries (1 to 10); a bar of the impostor odds on a log
  scale with the four- and six-digit PIN marks drawn on the same axis;
  and the fleet card (retries a day, fallbacks a day, both models).
- One added tour step after the sign-in: "The chip keeps the template
  safe. How often it says yes to the wrong finger is a policy choice."

## Implementation steps

1. Re-read Microsoft's Windows Hello biometric requirements page (FAR and
   FRR quoted above), and find Windows Hello's documented lockout for
   fingerprint attempts and the TPM anti-hammering for the PIN; record
   sources. If the attempt limit is not published, keep `tries` as a
   slider and say so.
2. Find what Dell publishes for ControlVault's fingerprint sensors
   (sensor class per laptop model, enrolled-finger limit) in the
   ControlVault or SafeID documentation; use it to set the default
   sensor class, or mark it as an assumption.
3. Write `biometrics.py` with tests pinning both tables.
4. Add the endpoint, panel and tour step; the existing trace and its
   hero counters stay as they are.

## Acceptance criteria

- `impostor_accept(1e-5, 10, 5)` = 1 in 2,000 and `(2e-5, 10, 5)` =
  1 in 1,000 (within 1 %); `pin_guess(4, 5)` = 1 in 2,000.
- `fallback_rate` gives about 0.08 (independent, 10 %) and about 12.5
  (clustered defaults) fallbacks a day for 1,000 users at 8 sign-ins.
- No existing DellSafeID test changes.
- The copy says FAR and FRR are Microsoft's limits for certified sensors,
  not measured values for a Dell model, unless step 2 finds one.

## Effort estimate with reasoning

M (about 3 to 5 hours): small closed-form module, one endpoint, a panel
with three sliders and a log-scale bar, one tour step and the reading.

## Risks

- FAR limits are maxima for certification; real sensors may be much
  better, which would make the "worse than a PIN" lesson overstated. The
  panel must present them as the guaranteed floor.
- The independence assumption across tries is generous to the attacker
  in one way (a stranger's finger is the same finger each try) and the
  twin should say it is an upper bound.
- The clustered-FRR constants are estimates; the lesson is the ratio, and
  the panel should let the reader move them.

## Status history

- 2026-12-13: Proposed (20:00 ET slot). Microsoft's Windows Hello
  biometric requirements page read 2026-12-14 UTC (stored copy dated
  2026-10-28); `DellSafeID/README.md` and `engine.py` read on
  `add-ai-factory-twins` `5f368ec`. Tables from a scratch script.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
