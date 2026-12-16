# TI-073 NvidiaGeForceNOW: the stream is also a data bill, and 100 hours of 4K at 120 fps is about 1.9 TB
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
A planner that turns the stream's bitrate into monthly data: hours played times
gigabytes an hour, against a connection's data cap. At the twin's 42 Mbit/s one hour is
18.9 GB, so the 100 hours a month the trace quotes for the membership come to 1.89 TB.
On a 1.2 TB cap (a user input, not a claim about any provider) the cap runs out after
about 63 hours. The buyer's decision is mode and hours, not only latency.

## Current state
`NvidiaGeForceNOW/backend/app/engine.py` holds `BITRATE_4K = 42_000_000`,
`BITRATE_ADAPTED = 18_000_000` and the 100 hours a month in the `connect` step's prose.
The `steady` prose and `usecases.py` say "about 19 GB an hour". Nothing multiplies the
two: no field, endpoint or control holds a monthly total or a cap, and a grep for "data
cap" finds nothing. `jitter.py` (DCI-140) and the path-collapse scenario are about
latency and drops.

## Proposed design
Add `backend/app/datacap.py`, pure:
- `gb_per_hour(bitrate_bps) = bitrate_bps * 3600 / 8 / 1e9`;
- `month_gb(hours, bitrate)`, `hours_to_cap(cap_gb, other_household_gb, bitrate)`;
- a table over the stream rungs the engine already has (4K120, the adapted rung, the
  720p floor in `scenarios.py`).
`GET /api/datacap?hours=100&capGb=1200&otherGb=0&level=` returns the rows and the
binding one. A small panel on the stream page with two sliders (hours, cap) and an
"other household use" input; the bar shows the month against the cap and marks the hour
it runs out. The happy-path trace and digests do not change.

## Implementation steps
1. Write `datacap.py` and `tests/test_datacap.py` (purity, the arithmetic, the rows).
2. Add the model, route and leveled copy (levels 1, 3, 5).
3. Add the panel and a `smoke.json` selector.
4. Label the bitrate illustrative on the panel itself, beside NVIDIA's connection
   requirement (45 Mbit/s for 4K120), which gives 20.25 GB an hour as the upper figure.

## Acceptance criteria
- `gb_per_hour(42_000_000) == 18.9`; 100 hours is 1,890 GB.
- `hours_to_cap(1200, 0, 42_000_000)` is 63.49 (two decimals).
- Lowering the rung never raises the month's total.
- `GET /api/stream` is byte-identical.
- The panel names both the illustrative bitrate and NVIDIA's requirement.

## Sources to confirm
The stream's bitrate is the twin's estimate; NVIDIA publishes the connection it asks
for, not the rate it sends. Recheck the 100-hour allowance on NVIDIA's memberships page
and the rollover rule (`VERIFICATION.md` records 15 hours). The 1.2 TB cap is only a
default input; cite no provider unless a current page is read.

## Risks
A real encoder's rate varies with the game, so a single figure can be far off. Showing
the requirement as a ceiling and the twin's figure as a typical value keeps that
visible.
