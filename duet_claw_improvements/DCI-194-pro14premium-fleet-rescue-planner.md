# DCI-194 When a bad update hits the whole fleet, in DellPro14Premium: the twin's truth table turned into a share of laptops that can be rescued out-of-band, a help-desk script ("plug it in before you call") that lifts that share from 46 % to 73 % in the worked case, and the 37 technician-minutes a rescue costs, which decide how many of the rest go in a box

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

The twin tells one laptop's story: an update leaves it in a boot loop, IT
reaches it out-of-band through Intel AMT, and `devicesShipped` stays 0
where `shippedWithoutOob` would be 1. The same update usually reaches
thousands of laptops at once. This item scales the story to a fleet with
two pieces the twin already has, `engine.reachable()` and the per-step
`durationMinutes`, and answers the help desk's questions: how many can we
fix remotely, how long will that take with c technicians, and how many go
in a box?

## The model

For a laptop in the boot loop (Windows not running), `reachable()` gives
out-of-band reachability as

  OOB = provisioned ∧ network == "wifi" ∧ (host_on ∨ on_ac).

Over a fleet with independent shares p_prov (AMT provisioned), p_wifi
(on Wi-Fi rather than cellular), p_on (left powered on) and p_ac (on AC
when off), the reachable share is

  r = p_prov · p_wifi · (p_on + (1 − p_on) · p_ac).

The user in the twin powers the laptop off before calling (step 2), so the
worked case takes p_on = 0 and r = p_prov · p_wifi · p_ac.

Technician time per rescue is the sum of the trace's out-of-band steps
(3 connect 1 min, 4 read 3, 5 power on 2, 6 consent 1, 7 repair 25,
8 reboot 3, 9 hand back 2): **S = 37 minutes**, read from the unchanged
engine. With c technicians working identical jobs, rescuing n laptops
takes ⌈n / c⌉ · S minutes. Laptops not reachable, or not reached before a
deadline H, are shipped (or visited).

## Worked case (fleet shares are estimates; S is the trace's)

N = 2,000 laptops in the boot loop, p_prov = 0.90, p_wifi = 0.85,
c = 20 technicians.

| Help-desk script | p_ac | Reachable share r | Rescued remotely | Shipped | Rounds | Technician wall time |
|---|---|---|---|---|---|---|
| as today | 0.60 | 45.9 % | 918 | 1,082 | 46 | 1,702 min (28.4 h) |
| "plug it in before you call" | 0.95 | 72.7 % | 1,454 | 546 | 73 | 2,701 min (45.0 h) |

Two working days of 8 hours give each technician ⌊960 / 37⌋ = 25 rescues,
so 20 technicians rescue at most **500** laptops by the end of day two,
whatever the script. The script matters for the week, not for day one:
it halves the boxes (1,082 to 546) at the price of 17 more hours of
technician time. If the 25-minute repair step can be scripted (for
example a One-Click Recovery action run without a live KVM session), S
falls toward 12 minutes and the same team clears all 1,454 in
⌈1,454 / 20⌉ · 12 = 876 minutes (14.6 h).

## Motivation

The twin's argument is that out-of-band management saves a shipment.
For a fleet manager the question is how many shipments, and the answer
turns on facts the truth table already encodes: Wi-Fi only (the
management engine cannot drive the 5G modem) and AC when off. Showing
that the cheapest lever is a sentence in the help-desk script, not more
technicians, is the kind of insight the twin exists for.

## Current state

- `DellPro14Premium/backend/app/engine.py`: `reachable(...)` truth table
  (line ~51), `FLEET = dict(provisioned=True, on_ac=True,
  network="wifi")`, per-step `durationMinutes` and `elapsedMinutes`,
  `shippedWithoutOob`.
- No fleet-level module; no scenario varies the fleet shares.

## Proposed design

- `backend/app/fleet.py` (pure):
  - `FleetShares(provisioned, wifi, on, ac)`;
    `reachable_share(shares) -> float` computed by **enumerating
    `reachable()` over the 2⁴ cases** with their probabilities, so the
    formula cannot drift from the truth table.
  - `rescue_minutes() -> int` summing the trace's out-of-band steps
    (asserted 37).
  - `plan(n, shares, technicians, deadline_h=None, repair_minutes=None)
    -> FleetPlan(reachable, rescued, shipped, rounds, wall_minutes)`.
- `GET /api/fleet` with query parameters; a `FleetPanel` with four
  sliders and the two-row table.

## Implementation steps

1. Write `fleet.py`; tests: enumeration equals the closed form for random
   shares (seeded); r = 0.459 and 0.72675 for the table; rounds 46 / 73;
   wall minutes 1,702 / 2,701; deadline of 16 h gives 500 rescued.
2. Add the endpoint and `FleetPanel`; copy marks every share as "your
   fleet's number, illustrative default".
3. Read Intel's AMT documentation on One-Click Recovery and remote
   scripting before stating the 12-minute scripted case as more than an
   illustration.

## Acceptance criteria

- `reachable_share` is computed from `reachable()`, not a second copy of
  its logic.
- The table above pinned in tests; the default single-laptop trace and
  its golden digest unchanged.
- Panel shows shipped count updating live with the AC slider.

## Effort estimate with reasoning

M: one small pure module, one endpoint and one panel, with arithmetic
tests. About 4 hours.

## Risks

- Real shares are correlated (a site on cellular backup, a region where
  AMT was never provisioned); the panel should say the product form
  assumes independence.
- Repair time varies; a single S is a mean. A later item can add a
  distribution.

## Status history

- 2026-12-10: Proposed (16:00 ET slot). S = 37 min read from the unchanged
  engine on `add-ai-factory-twins` 5a22ed8; fleet shares and N, c are
  illustrative.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
