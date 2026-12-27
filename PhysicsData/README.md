# PhysicsData — data pipeline & observability simulator

Seventh app of the physics suite (`physics_specs/06-data-and-observability.md`,
plan in `physics_specs/BUILD_PLAN.md`). Two halves of one loop, tick =
one sim-hour, deterministic throughout (noise is a fixed sinusoid mix, or
seeded Gaussian noise from a hash when `noiseMode` is `"gaussian"`).

- **Dell AI Data Platform** — theory of constraints as a sim:
  throughput = min(stage rates), backlog piles up ahead of the
  constraint, freshness lag = backlog ÷ throughput (Little's law in the
  explain tab), and fixing the bottleneck relocates it (×6 GPU toggle —
  Dell's "up to 6x" May 2026 claim on the analytics engine, an estimate
  on the process stage). The KV-cache offload trades a ~12% token
  tax for ×4 long-context sessions; GPU-idle-due-to-data is the north
  star — PhysicsCompute's feed slider and PhysicsStorage's Exascale
  gauge, unified.
- **Dell AIOps (formerly CloudIQ, then APEX AIOps)** — the meta-instrument, graded: injected
  issues are ground truth, so the anomaly k-knob earns
  precision/recall/MTTD scores (same ROC trade as PhysicsResilience's
  sensitivity slider — the rhyme is deliberate). The days-to-full
  forecast converges on steady slopes and is confidently wrong for one
  window after every change; acting on it averts the outage the
  no-action run records. The gray failure stays status-green for the
  whole trace while the trend catches it — both halves asserted.

The map draws the constraint (DCI-081). The top row is a pipe: each
connector is as thick as the rate of the stage it leaves, on a scale taken
from the whole trace, with the actual throughput as a green line inside it
from the limiter onwards. Backlog is a stack in front of the stage that
holds it, the crown sits on whatever sets the pace (the sources when no
stage does), a stage that is the slowest but not binding gets a dotted
outline, and one line under the row reads Little's law with the frame's own
numbers. The geometry is `frontend/src/pipeLayout.ts`, a pure helper;
`cd frontend && npm test` checks it against frames saved from the engine,
and `backend/tests/test_frontend_fixture.py` keeps those frames current.
The console product draws no pipe.

The forecast checks itself (DCI-085). A 24-hour fit runs beside the
168-hour one, with the same first-and-last slope rule. When the two differ
by more than 1.5× the console keeps the 168-hour headline, reports the
range between them and the status `rate-changed`, and the hours it took to
say so are scored against the planted change (`rateChangeDetectH`: 4 h for
the 0.3 to 2.5 %/day step, 14 h for a doubling). An expansion is a level
shift, not a slope: both fits restart at the event, the last slope is
carried for the one tick that has a single point, and the status reads
`rebaselined` for the 24 hours in which the two fits share the same points.
The 24 h window and the 1.5 ratio are estimates; the fill is noise-free, so
the ratio rule is the teaching version of what a real console does with a
noise-aware test. The tile's words and bar come from
`frontend/src/forecastRange.ts`, tested against frames saved from the
`days-to-full` scenario; `#scenario=<id>&h=<hour>` opens a guided scenario
paused at that hour.

The detector can run on real noise (DCI-099). By default
(`noiseMode: "timetable"`) a benign flag is booked every `48 · k` hours and
an issue is caught when its noise-free drift passes k: the right direction
with the wrong numbers, kept so every existing trace, lab and digest stands.
`noiseMode: "gaussian"` replaces both. The console watches three hourly
metrics, one per planted issue (capacity, gray, fan); each is unit white
noise from a counter-based hash of (hour, channel, `noiseSeed`), so a run is
still a pure function of its scenario, plus 1.2σ/day once its issue starts
(that slope is still an estimate). White noise is a simplification: real
metrics are autocorrelated and a real console watches many more of them,
which shortens the false-alarm interval further. The `detector` is one of:

- `threshold`: flag `|x| > k`, one flag per excursion. One metric
  false-alarms at `p = 2(1 − Φ(k))` per hour, so every `1/p` hours: 7.5 h at
  k = 1.5, 22 h at 2, 370 h at 3, 15,800 h at 4 (three metrics: a third of
  that).
- `cusum`: two-sided, κ = 0.25σ, reset on a flag.
- `ewma`: λ = 0.05, reset on a flag.

CUSUM's `h` and EWMA's `L` are set so their in-control mean time to a false
alarm (ARL₀) equals the threshold's `1/p` at the same k: the three cost the
same false alarms. The ARL₀ tables are in `backend/app/detector_tables.py`,
solved once by `scripts/make_detector_tables.py` (a Nyström solution of the
run-length integral equation; the script also checks k = 2 and 3 by 10,000
simulated runs with the engine's own generator, all within 1.2 %). At k = 3,
h = 8.01. On a 1.2σ/day drift the threshold takes about 30 h to flag and
CUSUM or EWMA about 20 h (600 seeded drifts in `tests/test_detect.py`). The
old timetable said 61 h. The guided scenario `same-alarms-sooner` runs CUSUM
on seed 8 (picked because its numbers sit near those means): MTTD 21.7 h,
against 29.3 h for the threshold on the same draw (preset `console-noisy`,
whose A/B foil is `console-cusum`), and no benign flag for either. Below
k ≈ 2.75 the three-metric false-alarm interval is shorter than the time a
drift takes to reach k, and the build panel says detections there are
mostly luck. The two scored labs still grade the timetable mode; moving them
to Gaussian noise waits for the owner.

The health line says what it computes. The console scores three components
out of 100 (capacity, performance, config), each 100 minus a risk; the risk
sizes (up to 100 for capacity above a 70% fill, 40 and then 20 for the gray
link, 30 for the fan) are estimates. `healthScoreWorst` is the lowest of the
three and no weight enters it. `healthScoreMean` is 100 minus the weighted
mean risk. An undetected gray link at the default 40/40/20 weights reads
worst 60, mean 84. **The two columns changed meaning on 2026-12-12**: in
`#run=` links and CSV exports made before then, `healthScoreWorst` held
today's mean and `healthScoreMean` held the number halfway between it and
100. A `#run=` link stores the request, so reopening one shows the new
numbers; an already exported CSV keeps the old ones. The device status light
now turns red while the array is 100% full, and stays green through the gray
link and fan drift. The map's fleet and console colouring is unchanged.

## Run

```
./scripts/start_all.sh     # backend :8037 background, frontend :5210 foreground
./scripts/stop_all.sh
```

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`

## Companions

`DellCloudIQ/` (:5180) narrates the telemetry-to-insight pipeline;
`DellExascale/` (:5184) and `PhysicsStorage/`'s Exascale meta-sim are
the storage under this pipeline; `PhysicsFabric/`'s gray-failure toggle
is the wound this app's console diagnoses. Dashboards are the data
layer a digital twin binds to — the suite's closing loop.

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.
