# DCI-305 One laptop charge model in twinkit, in pack-relative rates: PhysicsClient and DellAlienware both push a fixed 90 W into any ExpressCharge pack, so PhysicsClient's 68 Wh pack reaches 80 % in about 36 minutes instead of Dell's "about an hour" and a 45 Wh pack would take 24; one CC/CV model fitted to Dell's two stated points (80 % in about 60 min, 35 % in about 20 min with Boost) fixes both and serves the new laptop twins

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-14

## Summary

Two twins charge a laptop pack, and both use a constant in watts:

- `DellAlienware/backend/app/engine.py`: `CC_EXPRESS_W = 90.0`,
  `CC_STANDARD_W = 60.0`, with the comment "inferred from '~80% in 1 h' on a
  97 Wh pack". 80 % of 97 Wh in an hour is 77.6 W, not 90 W, so even on its
  own pack it reaches 80 % in about 52 minutes.
- `PhysicsClient/backend/app/constants.py`: `charge_rate_max_w = 90`
  ("ExpressCharge-class ceiling", estimate), tapering linearly to zero above
  `charge_taper_pct = 80`. PhysicsClient's packs are 68, 90, 96 and 97 Wh
  (`BATTERY_WH`).

A fixed wattage makes small packs charge too fast:

| Pack | C-rate at 90 W | Minutes to 80 % at 90 W | Dell's ExpressCharge figure |
|---|---|---|---|
| 45 Wh (DCI-302's Chromebook) | 2.00 C | 24.0 | about 60 |
| 68 Wh | 1.32 C | 36.3 | about 60 |
| 90 Wh | 1.00 C | 48.0 | about 60 |
| 96 Wh | 0.94 C | 51.2 | about 60 |
| 97 Wh | 0.93 C | 51.7 | about 60 |

Dell states its charge modes as times to a state of charge, which are
pack-relative by construction (the Alienware twin cites Dell KB 000123069:
ExpressCharge "about 80 % in an hour with the computer off", ExpressCharge
Boost "0 to 35 % in roughly 20 minutes"). So the shared model should be in
C-rates: ExpressCharge's constant-current stretch is 0.8 C to 80 %, Boost's
is 1.05 C to 35 %, and above the knee the charge is constant voltage.

PhysicsClient's linear taper is also a shape question: power falling
linearly to zero at 100 % makes the state of charge approach 100 %
exponentially, so from 80 % a 68 Wh pack takes 27 minutes to 99 % and 48 to
99.9 % and never finishes. A CV phase whose current falls exponentially to
a termination current (3 to 5 % of rated, as the Alienware twin's
`TERMINATION_FRAC` cites) ends at a definite time and matches how chargers
stop.

## Motivation

- The same physical rule is written twice, differently, and neither scales
  with the pack; every new laptop twin (DCI-287, DCI-292, DCI-302) will
  need it a third time.
- It follows the pattern of other shared-physics items John approved
  (DCI-125 coolant table, DCI-220 memory placement, DCI-275 80 PLUS
  curves).
- Not a duplicate: DCI-063 models aging (health), not the charge curve;
  DCI-287 adds sink limits for a USB-C charger to PhysicsClient, which this
  model takes as an input.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellAlienware/backend/app/engine.py`: `_cc_rate(profile, adapter)`
  returns `min(target, adapter.watts − EC_STANDBY_W)`; `topup()` reports
  stage `"cc"` below 80 % and `"cv"` above; `HOLD_BAND_PCT = 94`.
- `DellAlienware/backend/app/diagnostics.py`: `TAPER_KNEE_PCT = 80`,
  `TERMINATION_FRAC = 0.05`, the 45 °C charge-inhibit with resume at 42 °C.
- `PhysicsClient/backend/app/engine.py` (lines 329 to 361): surplus-limited
  charge power with the linear taper.
- `twinkit/` has no charge or battery module.

## Proposed design

`twinkit/charge.py`, pure:

```python
class ChargeMode(CamelModel):
    name: Literal["standard", "express", "boost"]
    cc_c_rate: float      # fitted to Dell's stated time to a state of charge
    knee_pct: float       # where constant current hands over to CV
    source: str
    estimated: bool

class Pack(CamelModel):
    wh: float
    health_pct: float = 100
    termination_frac: float = 0.05

def charge_power_w(pack: Pack, soc_pct: float, mode: ChargeMode,
                   available_w: float, temp_c: float) -> float: ...
def time_to_pct(pack: Pack, start: float, target: float, mode: ChargeMode,
                available_w: float) -> float: ...
```

- CC stretch: power = `cc_c_rate × wh × health`, capped by the adapter's
  surplus (so an undersized adapter still binds, as both twins show today).
- CV stretch: current decays as exp(−(t − t_knee)/τ), with τ chosen so that
  current at 100 % equals `termination_frac` of the CC current; in state of
  charge this gives a closed form for the time from the knee to any target.
- Modes: `express` fitted so 0 → 80 % takes 60 min (cc 0.80 C, knee 80);
  `boost` fitted so 0 → 35 % takes 20 min (cc 1.05 C), then express;
  `standard` an estimate (cc 0.5 C), labelled.
- Temperature: the 0 to 45 °C window and the 42 °C resume, from the
  Alienware twin's cited figures, as an inhibit.

Ports: Alienware's `_cc_rate` and stage logic, and PhysicsClient's charge
block, call `charge_power_w`. Each twin gets a regression note of what its
traces change (the Alienware 97 Wh pack moves from 52 to 60 minutes to
80 %; a 68 Wh pack in PhysicsClient from 36 to 60), and goldens are updated
deliberately, in the same commit, with the note.

## Implementation steps

1. Re-read Dell KB 000123069 (and Dell's ExpressCharge page if one is
   current) for the exact wording of both figures and any per-model
   exceptions.
2. Write `twinkit/charge.py` and tests: the two fitted points within 1 %;
   time to 80 % independent of pack size in `express`; CV ends at a finite
   time with current at the termination fraction; a 65 W adapter under a
   40 W system load caps CC at 25 W less standby.
3. Port DellAlienware, then PhysicsClient; regenerate goldens with the
   regression note in each twin's README.
4. Offer the module to DCI-287, DCI-292 and DCI-302 in their specs' next
   revision.

## Acceptance criteria

- Both twins import one charge rule; neither keeps a watt constant for the
  CC rate.
- Every pack in `BATTERY_WH` reaches 80 % in 60 ± 1 min on an ample adapter
  in `express`, and 35 % in 20 ± 1 min in `boost`.
- Golden changes are listed and explained; no other trace field moves.

## Effort estimate

M (about 5 hours): a small pure module with closed forms, two ports, and
golden updates that must be explained one by one.

## Risks

- Dell's figures are typical, "computer off" times; with the system running,
  the adapter's surplus binds and the model must keep that rule first.
- Some packs may not support Boost; the mode list per profile stays data.
- Changing goldens in two twins needs John's eye on the regression notes.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-first batch). Table from the two
  twins' constants and `BATTERY_WH`, computed this run; Dell's figures as
  the Alienware twin cites them.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **In progress.** The shared charge curve is built on HarneyHome. Still missing: moving Alienware and Chromebook14 to it, which would change served numbers and waits on John. From HarneyHome's build reports; the code is not on GitHub.
- 2026-12-29: **In progress.** DellAlienware gains `chargeRule: "shared"`, off
  by default, beside PhysicsClient's `chargeCurve`. Dell's KB 000123069 (80 %
  in about an hour), the AC16250 manual (Boost 35 % in about 20 minutes) and
  the WD19 dock guide (Boost 35 % in 15 minutes) were read. Still missing: the
  first criterion, that neither twin keeps a watt constant for the charge rate.
  It needs the shared rule made the default, which changes served numbers and
  waits on John.
- 2026-12-30: **Implemented.** John answered "yes" to "Should the charging
  rule go on?". The rule is the default in both twins and the opt-in settings
  are gone: `charge_rate_max_w` and `charge_taper_pct` leave PhysicsClient,
  `CC_EXPRESS_W`, `CC_STANDARD_W` and `Scenario.chargeRule` leave
  DellAlienware, and the failure walk's taper is the module's. Every pack in
  `BATTERY_WH` reaches 80 % in 60 minutes in express and 35 % in 20 in boost
  (`test_every_pack_the_builder_offers_takes_the_stated_hour`). Three labs
  were re-set or re-worded because the old rate was in their targets. Each
  README has the before and after. Two things follow from the charge that the
  third criterion does not name: the battery level after a charge, and what is
  read from that level. DellChromebook14 keeps its own charge model, which is
  outside the acceptance criteria.
