# CloudIQ / Dell AIOps — inside the platform

A digital-twin web app for **CloudIQ** (renamed APEX AIOps Infrastructure Observability in 2024,
then **Dell AIOps** in 2025) — Dell's cloud-native AIOps observability SaaS. It follows the same
pattern as the hardware twins in this repo (`GPU/`, `DellPowerStore/`, ...): a
pure FastAPI engine that emits a deterministic trace as data, and a React/Vite
frontend (Dell clean-design skin) that plays it back.

The twist: CloudIQ is **software, not a box**, so the metaphors are adapted the
way the iDRAC and PowerSwitch twins adapted theirs:

- The **"anatomy"** is the platform **architecture diagram** — the
  telemetry-to-insight pipeline, drawn left (telemetry in) to right (insights
  out): monitored Dell systems → Secure Connect Gateway → cloud ingest → ML
  analytics + cybersecurity → insights, AIOps Assistant, and notifications.
- The **"power-on trace"** is the **lifecycle of telemetry becoming an
  actionable insight** (`idle → collect → transmit → ingest → analyze →
  detect → surface → assist → notify`). The signature **Health Score** starts
  at 100, drops when a risk is detected, and recovers only when a later
  collection shows the issue cleared (the final step's clock jumps about an hour;
  a ticket does not move the score).

Written for a technically skilled reader new to AIOps: what CloudIQ observes,
how telemetry reaches Dell's cloud (one-way, over an outbound-initiated
Secure Connect Gateway connection),
what the machine learning does with it, and what real workflows look like.

## Run

```bash
./DellCloudIQ/scripts/start_all.sh    # backend :8007 (background) + frontend :5180 (foreground)
./DellCloudIQ/scripts/stop_all.sh     # stop both
```

Backend tests: `cd DellCloudIQ/backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd DellCloudIQ/frontend && npm run build`

Vite proxies `/api` → `http://localhost:8007`, so open http://localhost:5180.
Ports are offset from the other twins so they can run alongside. If :8007 is
taken, run the backend elsewhere and point Vite at it:
`API_TARGET=http://localhost:8017 npm run dev`.

## Pages

- **Pipeline** — play the telemetry-to-insight trace; the architecture blocks
  light up per step (collect → Secure Connect Gateway → cloud ingest → ML
  analyze → detect → surface → AIOps Assistant → notify). Watch the Health
  Score drop when a risk is detected and recover at a later collection, after
  the fix.
- **Architecture** (`#architecture`) — the annotated platform diagram;
  hover/click each block (monitored systems, gateway, ingest, ML analytics,
  cybersecurity, insights & app, AIOps Assistant, notify & integrate).
- **Capabilities** (`#capabilities`) — the capability menu: monitored systems,
  connectivity, health monitoring, capacity analytics, performance analytics,
  cybersecurity, sustainability, the AIOps Assistant, integrations &
  notifications, access & licensing.
- **Use cases** (`#usecases`) — predict/prevent a capacity shortfall, find and
  fix a performance anomaly (noisy neighbor), and watch cybersecurity posture
  across the fleet — each with the capabilities it leans on.

## Days to full, with the error left in

`#capacity` forecasts when an array fills and turns that into the decision an
operator makes: when to order, given a lead time. The forecast carries the
daily noise and the error in the estimated growth rate. On simulated arrays
(600, 45-day lead) ordering at 5% predictive risk runs out 2.3% of the time;
ordering when "days to full" reaches the lead time runs out 45.7% of the time.
`#capacity/growth-step` triples growth on day 200 and shows a CUSUM change
detector restarting the estimate. Derivations, tables and limits are in
`spec_capacity.md`. Every input is illustrative, and this is the twin's model,
not a description of how Dell AIOps forecasts.

API: `GET /api/capacity?series=capacity-forecast|growth-step` (45 days, 5%) and
`POST /api/capacity/forecast` with `{series, leadDays, alpha}`.

## What a plain threshold would flag

`#alarms` (TI-049) counts the false alarms a band of mean plus or minus k
sigma raises on healthy data across a fleet: 500 systems by 10 metrics by 288
five-minute samples is 1,440,000 samples a day. With independent Gaussian
samples, 3 sigma flags about 3,900 of them; three in a row cuts that to 0.03.
The price depends on the change: a 5 sigma jump waits about 11 minutes, a 2
sigma shift about 25 hours on average. With rho = 0.8 between successive
samples, three in a row still leaves about 350 flags a day.
`#alarms/daily-cycle` adds a daily swing and compares a flat baseline with one
that follows it. The detect step of the pipeline page links here.

`backend/app/alarms.py` is pure: exact powers at rho = 0, quadrature over the
AR(1) kernel otherwise, and a Markov chain for the delays.
`tools/cloudiq_alarm_check.py` checks them by simulation and imports nothing
from the app. It is a textbook detector. Dell does not publish the one Dell
AIOps runs; the page quotes only what Dell's 2019 CloudIQ paper for storage
(H15691.4, read from a third-party mirror) says about historical ranges and
seasonality. Fleet size, rho and the change sizes are the reader's estimates,
and real metrics are heavier-tailed than this.

API: `GET /api/alarms?systems=&metrics=&sigma=&persist=&rho=&cycle=&shift=&spike=`
and `POST /api/alarms/check` with the same fields (the hosted build uses the
second for anything but the defaults).

## Failure scenario: connected, but no data

The onboarding failure people report most (see the Dell Community thread "OME
not updating anything to APEX AIOps" in `RESEARCH_ASSETS.md`): the system says
connected and nothing arrives. Pick it from the Scenario menu on the Pipeline
page, or deep-link it. The link composes with the phase and step links:
`/#scenario=connected-no-data`, `/#scenario=connected-no-data&phase=stale`,
`/#scenario=connected-no-data&step=3`.

The trace (`backend/app/scenarios.py`, pure and AST-checked like the engine):
`register → handshake → collect → blocked → starved → stale → repair → backfill
→ analyze → resume`. A new array is registered, the Secure Connect Gateway
passes its own connection test, and the customer's outbound proxy refuses the
telemetry upload (Dell's connectivity uses more than one port and destination;
which one is refused here is illustrative). Failing blocks are
drawn dashed in the error colour. The counter to watch is **minutes without
data**.

What it copies from the real product, with sources served by
`GET /api/scenarios` and shown under the counters:

- A system with no delivered telemetry has no Health Score. CloudIQ draws a
  grey dash, and a grey number means "connectivity issue, uncertain score".
  It is never green (CloudIQ detailed review, H15691).
- CloudIQ's Connectivity view defines Connected as successfully sending data,
  a stricter claim than the gateway's own status. A system that has never sent
  sits under Not Set Up, known from the install-base record; Lost Connection
  is for systems that were sending and stopped (same paper). The cloud does
  not infer this failure from missed sends. The stale step dwells because
  onboarding can take up to an hour (KB 000181685), so a grey dash is a fault
  only after that, and the listing is passive: someone has to look.
- The causes and the fix are on the customer side: blocked outbound 443, a
  proxy rule, DNS, or collection disabled on the array (Dell KB 000181685; a
  gateway port change does the same to the Collector, KB 000196110). Dell's
  cloud has no inbound path, so it cannot repair this itself.

Invariants (`backend/tests/test_scenarios.py`): analytics, cybersecurity, the
Assistant and notifications never run while the cloud holds no data from the
system; the score state is `no-data` and never in the green band until a score
has been computed from delivered telemetry; the stale step is the unique
longest stage and lights only the app; collected = delivered + backlog on
every step; the repair step lights only customer-side blocks; and the healthy
trace is byte-identical in every original field (pinned by hash).

Illustrative: every count and timing, and the full backfill in particular.
How much a system or gateway retains while egress is blocked varies by
product, and a long real outage can leave a gap in the charts.

API: `GET /api/pipeline?scenario=connected-no-data` (no parameter returns the
healthy trace, as before; an unknown id is a 404) and `GET /api/scenarios`.
The guided tour narrates the healthy trace only.

**On the map (DCI-350).** While the scenario plays, `PlatformView` draws what
the counters only numbered. A column of notches stands on the customer's side
of the gateway-to-cloud link, one per five-minute batch waiting
(`backlogPoints / pointsPerInterval`: 1, 1, 3, 24, 30 on `collect`, `blocked`,
`starved`, `stale`, `repair`); past twelve it folds into groups of six with a
count. Each cloud block (ingest, analytics, insights) carries "newest data N
min old" while `minutesWithoutData > 0`, in the failed tint while `scoreState`
withholds the score. At `backfill` the notches stand on the cloud's side with
"31 batches delivered (161,200 measurements)", the count read from that step's
rise in `dataPoints`. The caption keeps "a real system may keep less" at every
reading level. `GET /api/pipeline` gained `pointsPerInterval` (5,200,
illustrative) so the frontend copies no constant; the trace itself is
unchanged. The arithmetic and layout are `frontend/src/backlogGlyphs.ts`
(`npm test`), fed by a fixture `backend/tests/test_frontend_fixture.py` keeps
equal to the engine. With no `state` prop, or on a step with nothing waiting
and nothing stale, the map's SVG is the same markup as before.

See `initial_spec.md` for architecture, data models, and invariants. Content
is grounded in Dell's AIOps product page and support docs, cited in the
Architecture page's sources.

## Photos

None. The subject is software or a service, and Wikimedia Commons, searched by product name on 2026-11-27, holds no openly licensed image of it. A photograph of some other hardware would not show the product, so the tour keeps the schematic (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
