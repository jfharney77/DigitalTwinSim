# TI-004 Dell14S: the hours for a mix of work are 70 divided by the mixed watts, which is less than the average of Dell's hours

- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
A buyer reads 24, 18 and 39 hours for the 14S and expects something near their average, 27. Time split equally across the three gives 24.4 hours, because the pack is spent in watts and the light workload cannot repay the heavy one hour for hour. Let the reader set their own mix.

## Current state
- `Dell14S/backend/app/power.py` has `claim_watts(hours) = 70 / hours` and `claim_for`.
- `engine.py` runs one fixed day of six stretches; the reader picks configuration, not durations.
- `compare.py` puts the six claims side by side and never combines them.
- DCI-207 (the spec the twin was built from) has no mix planner.

## Proposed design
- Pure `mix_hours(machine, shares, nits, panel)`: `70 / sum(share_i * watts_i)` over productivity, streaming and local video, shares summing to 1.
- Two modes, labelled:
  - "Dell's figures only": the three claim wattages, 150 nits, no estimate used.
  - "My screen": platform remainder plus `panel_watts` for the chosen panel and brightness, estimates marked.
- Equal thirds: 14S 2.87 W and 24.4 h against a plain average of 27.0; 16S 3.37 W and 20.8 h against 23.0.
- Show the share of energy each workload takes beside its share of time.
- A second question on the same panel: "I need H hours away from a socket", answered with the largest productivity share that still reaches H.
- API: `GET /api/mix`. UI: a panel on `#compare` with three linked sliders. The day trace is unchanged.

## Implementation steps
1. `mix_hours` and `max_share_for(hours)` in `power.py`.
2. Endpoint and response model, with a `testedOn` string per row.
3. Sliders and the two stacked bars (time, energy).
4. Route added to `smoke.json`; golden accept.

## Acceptance criteria
- A mix of one workload at 100% returns Dell's claim hours exactly.
- For any mix the result is at most the share-weighted mean of the hours, with equality only for a single workload.
- Equal thirds returns 24.4 and 20.8 within 0.1.
- The response names the different test processors whenever the mixed claims differ (productivity does on both machines).
- "Dell's figures only" reads no `LCD_W_PER_M2_NIT`.

## Sources to confirm
- The six claims and their footnote configurations are in the twin already, read 2026-12-11.
- Re-read the footnotes for brightness and whether each test ran 100% to shutdown; a reserve would lower every figure.
- Panel coefficients and picture levels are estimates.

## Risks
- The claims were tested on different processors and memory, so a mix describes no single shipped unit. The panel must say that in its first line, not in a footnote.
- MobileMark is already a mix internally; calling it "productivity" keeps Dell's word and nothing more.
