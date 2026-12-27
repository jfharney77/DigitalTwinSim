# DCI-074 A spares kit for PhysicsXR's edge site: how many fans, PSUs and drives to leave in the cabinet, and how dust and heat change the answer

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

PhysicsXR shows what one failed fan or one failed PSU does to a rugged edge
server at a hostile site, but not the decision an edge operator actually
makes before anything fails: what to leave in the cabinet. A cell site is
visited every few months; between visits, a failure with no spare on hand
means either an emergency truck roll or running degraded (N−1 fans, one
PSU) until the next visit. This item adds a small, exact planner: failures
between visits are Poisson, a kit of `S` spares runs out only when more
than `S` fail, and the twin's own physics decides what "running degraded"
costs and how fast parts wear. The headline: on a clean, cool site one
spare fan for six servers almost never runs out; on a dusty, hot site the
same kit runs out on about one visit in fourteen, because dust drives fan
rpm up and heat shortens bearing grease life.

## Motivation

- It turns the twin's best mechanism (dust → rpm) into a cost the operator
  feels in a different place: trips and spares, not only watts.
- It reuses the fan kill switch and the single-PSU case the twin already
  models, so "what does a stock-out cost?" is answered by the trace, not by
  a guess.

## Current state

All on `add-ai-factory-twins` at `8a5be8a`:

- `PhysicsXR/backend/app/constants.py`: `fan_count` 4, `fan_pmax_w` 18,
  `fan_cfm` 16, fouling rates per dust class, altitude derating; `models.py`:
  `ServerConfig.psu_count` 1 to 2, drives configurable, `Environment.dust`
  and `filter_months`.
- `ThermalChassisView.tsx`: clicking a fan kills it (`deadFans`); the
  engine then runs on `alive_fans` with higher rpm and may throttle.
- The README's ride-through arithmetic covers a sagging feed with one or two
  PSUs.
- No failure rates, spares, visit interval or truck-roll cost exist in the
  twin (searched "spare", "truck", "lead time"; "spares" appears only in
  "vibration spares SSDs").

## Proposed design

### Wear rates from the twin's own state (all coefficients illustrative until sourced)

Per part, an annual failure rate at reference conditions `AFR_ref`, scaled
by the conditions the trace already reports:

    AFR_fan = AFR_fan,ref · (rpm_mean / rpm_ref) · 2^((T_fan − T_ref)/ΔT_half)
    AFR_psu = AFR_psu,ref · 2^((T_inlet − T_ref)/ΔT_half)
    AFR_drive = AFR_drive,ref · 2^((T_drive − T_ref)/ΔT_half) · vib_factor

The rpm term follows bearing rating life, which for a given load is
inversely proportional to speed (ISO 281's basic rating life in hours,
`L10h = (10⁶ / 60n) · (C/P)^p`); the temperature term follows the common
rule that bearing grease life halves for every 10 to 15 K rise. Both must be
cited from a bearing or fan-maker reference before coding; `ΔT_half` = 15 K
is the illustrative default. `rpm_mean`, temperatures and the vibration
class come from the scenario's settled trace.

### Stock-out arithmetic

`n` servers at the site, `c_p` parts of type `p` per server, visit interval
`T`. Demand between visits `D_p ~ Poisson(μ_p)`, `μ_p = n · c_p · AFR_p · T`.
With `S_p` spares:

    P(stock-out before the visit)  = P(D_p > S_p) = 1 − Σ_{k=0}^{S_p} e^{−μ} μ^k / k!
    expected parts short            = Σ_{k>S_p} (k − S_p) · P(D_p = k)

Cost per visit interval, for a choice of kit:

    cost = h_p · S_p  +  P(D_p > S_p) · R  +  E[days degraded] · d_p

with holding cost `h_p`, truck-roll cost `R` (if the operator rolls on a
stock-out), or the degraded-day cost `d_p` (if it waits), where the twin
computes what degraded means by running the scenario with one fan dead or
one PSU out: extra fan watts, throttled performance percent, or loss of
ride-through margin. The planner picks `S_p` per part by direct enumeration
over 0 to 5 (the cost is convex in `S_p` for Poisson demand, so the search
can stop at the first increase; enumeration is kept for clarity).

### Worked table (computed while writing this spec)

Six servers, a 90-day visit interval, illustrative `AFR_ref` of 1.5 % per
year for a fan, 1.0 % for a PSU, 0.5 % for an SSD. "Clean" is a clean filter
with fans at 40 % rpm and 25 °C; "dusty and hot" is fans pinned at 100 %
and 40 °C, which multiplies fan wear by 5.0 (2.5 for rpm × 2.0 for
temperature) and PSU and SSD wear by 2.0.

| Part | Site | μ per visit | P(run out), S = 0 | S = 1 | S = 2 |
|---|---|---|---|---|---|
| Fan | clean | 0.089 | 8.49 % | 0.37 % | 0.01 % |
| Fan | dusty and hot | 0.444 | 35.84 % | 7.37 % | 1.05 % |
| PSU | clean | 0.030 | 2.92 % | 0.04 % | 0.00 % |
| PSU | dusty and hot | 0.059 | 5.75 % | 0.17 % | 0.00 % |
| SSD | clean | 0.030 | 2.92 % | 0.04 % | 0.00 % |
| SSD | dusty and hot | 0.059 | 5.75 % | 0.17 % | 0.00 % |

Reading: at the dusty site one spare fan leaves a 7.37 % chance per visit
of a stock-out (about one visit in fourteen), and a second fan cuts it to
about one in a hundred. Changing the filter more often attacks the same
risk from the other side, which the panel shows as a second lever.

### Outputs

`SparesPlan` in the summary: per part `mu`, the recommended `S`, the
stock-out probability at `S` and `S − 1`, expected cost, and the degraded
consequence quoted from the N−1 trace. A table in the instrument panel and
one Explain entry.

## Implementation steps

1. Cite `AFR_ref` per part (or keep flagged as estimates), the bearing-life
   speed relation and a grease-life temperature rule; record in
   `PhysicsXR/MODEL.md`.
2. `backend/app/spares.py`: pure `wear_multiplier(state_summary, part)`,
   `poisson_tail(mu, s)`, `expected_short(mu, s)`, `plan(site, costs)`.
3. Run the N−1 fan and single-PSU variants of the current scenario (the
   engine is pure, so this is two extra calls) to price degraded days.
4. Tests: Poisson tail against a direct sum and against `scipy`-free
   recurrences; the worked table pinned; monotone in `T`, `n` and dust;
   cost convex in `S`; a zero failure rate recommends `S = 0`.
5. Frontend: a "Spares kit" table under the instruments with the visit
   interval, server count and roll cost as inputs; an Explain entry.

## Acceptance criteria

- The worked table's rows reproduce to two decimals from the module.
- Switching the site from clean to heavy dust raises the recommended spare
  fans for the default inputs, and the reason line names rpm and
  temperature.
- The degraded-day cost quoted in the plan matches the N−1 trace's own
  numbers.
- Engine tests and golden digests for existing scenarios are unchanged
  (the planner reads the trace; it does not alter it).

## Effort estimate with reasoning

**M (3 to 5 hours).** Closed-form Poisson arithmetic, two extra pure engine
runs for degraded costs, one table and copy. The time goes to sourcing
three or four reliability figures honestly.

## Risks

- Field failure rates for specific fans and PSUs are rarely published; the
  numbers may stay illustrative, and the page says so.
- Real failures are not independent (one dusty site wears all its fans
  together). The Poisson model understates the tail for correlated wear;
  the Explain text notes it and the dusty scenario shows the direction.

## Status history

- 2026-12-06: Proposed. `PhysicsXR` README, `constants.py`, `models.py`,
  `engine.py` and `ThermalChassisView.tsx` read on `add-ai-factory-twins`
  at `8a5be8a`; the worked table computed with a short script while
  writing the spec.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/spares.py, app/lesson.py, SparesPanel.tsx and tests. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
