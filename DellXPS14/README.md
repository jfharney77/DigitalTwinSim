# DellXPS14 — thin-laptop battery-day digital twin

Same architecture as the other twins in this repo, applied to the **Dell XPS
14 (2026)**: the XPS revival Dell announced at CES in January 2026, a 14.6 mm,
roughly 1.36 kg laptop on **Intel Core Ultra Series 3 ("Panther Lake")** with
LPDDR5X, an FHD+ LCD or 2.8K tandem OLED panel, and a 70 Wh battery. It is on
sale and has been widely reviewed.

The one idea: **the big cores sleep.** Panther Lake's compute tile carries
three kinds of core. On the Core Ultra X7 358H: four Cougar Cove P-cores and
eight Darkmont E-cores on a ring bus with 18 MB of shared L3, and four Darkmont
LP E-cores in a *low-power island* that is on the same die but not on the ring.
Because the island reaches memory without the ring, the P-cores, the E-cores,
the ring and the L3 can all be power-gated while the island carries light work:
an idle desktop, a video call (with the NPU running the camera effects),
streaming playback. The big cores wake only for a burst. That is where the
battery life comes from. The hero counter is `pCoresAwake`, which exists to be
zero in every light phase.

The trace is not a power-on but a **day on battery**, and its arithmetic is
genuine even though its watts are illustrative: each step is a stretch of time
at a constant package + platform draw, the battery ledger subtracts watts x
time from the 70 Wh pack, and the runtime shown at every step is the charge
left divided by the draw right now.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{BoardView,AnatomyPage,
           CatalogPage,UseCasePage,DayControls,DayCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8053 background, frontend :5226
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8053` (override with `API_TARGET`).
  Trace endpoint is `GET /api/day` returning `DayResponse`; also
  `/api/anatomy`, `/api/claims`, `/api/machines`, `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`,
  `/api/scenarios`, `/api/health`. Pages: `/` (the day), `#anatomy`, `#components`, `#usecases`,
  `#tour`, `#tour/<stepId>`, `#scenario=hot-bag`, and `#phase=<name>` /
  `#step=N` deep links.

Phase order: `lid → boot → idle → call → burst → settle → standby`.

| Step | Phase | What runs | Package W | System W | Runtime at this draw |
|---|---|---|---|---|---|
| 0 | lid | EC wakes the SoC rails | 0.6 | 1.8 | — |
| 1 | boot | every cluster (a burst) | 30 | 35 | ~2 h |
| 2 | idle | LP island; P/E/ring/L3 gated | 0.7 | 3.2 | ~21 h |
| 3 | call | LP island + NPU + ISP + media | 2.8 | 6.4 | ~10 h |
| 4 | burst | P + E cores at PL2 (max dwell) | 40 | 45.5 | ~1.4 h |
| 5 | burst | P + E cores at PL1 (25 W base power) | 25 | 30 | ~2 h |
| 6 | settle | LP island, streaming playback | 1.0 | 3.4 | ~18 h |
| 7 | standby | Modern Standby, Wi-Fi associated | 0.05 | 0.15 | ~395 h |

All watts are illustrative; 25 W is Intel's processor base power for the X7
358H and 70 Wh is Dell's battery figure.

Key invariants (enforced in `backend/tests/`):

- **The big cores sleep in every light phase** — `pCoresAwake` and
  `eCoresAwake` are 0 in idle, call, settle and standby, and no P-core or
  E-core region is lit; the foreground cluster is the island (or nothing).
- **P-cores wake only for bursts** — awake in exactly the `boot` and `burst`
  phases, always all four together. (The boot counts as a burst: firmware and
  sign-in do run on the big cores, and the tested claim is that they are asleep
  for everything light, not that they never run.)
- **The ring powers down with the big cores** — `ring-l3` is lit exactly when
  a P-core or E-core is awake.
- **Light-phase package power stays under 5 W** (the twin's stated,
  illustrative ceiling).
- **The energy ledger closes** — at every step, Wh drawn equals the running
  integral of package + platform watts over each step's duration; the day fits
  on one charge.
- **Runtime is charge divided by draw** — `hoursRemaining =
  batteryWhRemaining / systemWatts` on every step. The averaged figure beside
  it (DCI-375, below) is a second estimate and does not replace it.
- **The burst is the honest cost** — the PL2 step holds the unique max
  `cycleCost` and the highest draw; one minute of it costs at least ten minutes
  of idle, and the whole burst (just over three minutes) costs more Wh than the
  half hour of idle.
- **Fans spin only with the big cores**; the **NPU lights only in the call**.
- **Geometry carries the lesson** — the ring spans every P-core and E-core
  cluster; the LP island sits on the compute tile but below and apart from the
  ring with a visible gap, beside the memory-side cache; the package is three
  separate tiles (compute, graphics, platform) and the LPDDR5X sits on the
  board, off the package; the battery is the largest thing drawn.

The signature tour step is `big-cores-sleep` (trace step 2, the idle desktop).

Cross-references: `DellAlienware/` (the plugged-in power path: adapter
handshake, budget, charge ramp — this twin is the other half, on battery),
`PhysicsClient/` (client-device physics: PL2 → PL1 burst-then-fade and battery
arithmetic as an interactive simulator), `DellProMaxPlus/` (another client
twin, whose discrete NPU is the opposite choice to this integrated one).

## A night in a bag

`GET /api/day?scenario=hot-bag` (`#scenario=hot-bag`, composable with
`machine=`) keeps the day up to the lid closing and splits the eight hours
into hourly stretches of deep idle (0.15 W) and stretches awake (8 W, the
island running a task). `deep_idle_share_pct` (default 50; `#deep=` in the UI)
sets the split, and is left off every other answer. It is what happens when
Windows' guard is off or does not fire, not the normal night.

| XPS 14, 60.5 Wh when the lid closes | Wh left in the morning |
|---|---|
| 100% deep idle (the default day) | 59.3 |
| 90% deep idle | 53.0 |
| 50% deep idle (the scenario's stated share) | 27.9 |
| 0% deep idle | flat after about 7.6 h |

The pack empties exactly by morning when the laptop is awake
(R / 8 h - 0.15) / (8 - 0.15) of the night: 94.4% on the XPS 14 and 66.8% on
the XPS 13. So "flat by morning" at 8 W needs a machine that almost never
sleeps; at half and half it spends more than half of what was left.

Two other lines come from the same function (`night.run_night`): the drain
guard (hibernate after 5% of the pack, not before 15 minutes, battery only)
and the same night on mains.

Assumptions, not read from Dell: the 8 W, the awake share, hibernate as 0 W,
the 5% taken as a share of the full pack. The 5% is Microsoft's last
documented default; a November 2026 Microsoft post says Windows 11 24H2 and
later replace the fixed setting with an adaptive policy, with no figure read.
There is no temperature model.

- https://learn.microsoft.com/en-us/windows-hardware/customize/power-settings/adaptive-hibernate (read 2026-12-12)
- https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/modern-standby-wake-sources (read 2026-12-12)
- https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/optimizing-modern-standby (read 2026-12-12)
- https://techcommunity.microsoft.com/blog/windowsosplatform/a-dynamic-approach-to-sleep/4572688 (read 2026-12-12)

## What the claims say

The twin also holds a second machine, the **XPS 13 (2026, DX13260)**: 52 Wh,
13.4-inch 2.5K LCD, Intel Core 5 320 or Core Ultra, 1 kg. A battery claim is a
wattage (watt-hours divided by hours), and Dell's two streaming claims give:

| Machine | Claim | Tested on | Average draw |
|---|---|---|---|
| XPS 13 | 17 h | Core 5 320, 2.5K LCD, 150 nits, 4K Netflix | 52 / 17 = 3.059 W |
| XPS 14 | 27 h | Core Ultra 7 355, 2K LCD, 250 nits, 4K Netflix | 70 / 27 = 2.593 W |

The smaller laptop draws 1.18 times as much. At the XPS 14's draw its pack
would last 20.1 h; at the XPS 13's draw the XPS 14's would last 22.9 h.

The claim ledger (`GET /api/claims`, `#claims`) splits the 0.466 W gap. Pack
size contributes nothing to a draw. The panel was smaller (-0.084 W) and the
test dimmer (-0.665 W) on the XPS 13, both sized with the twin's own estimate of
backlit panel power (0.117 W per m2 per nit; no datasheet was read). The
remainder, 1.215 W, is labelled unexplained: it is larger than the gap itself.
Without the estimate, the sourced figures account for none of the 0.466 W.

Intel ARK gives the Core 5 320 two P-cores and four LP E-cores, so the lesson
that the XPS 13 might lack a low-power island does not hold by core count.

`GET /api/day?machine=xps13` (`#machine=xps13`) runs the same eight stretches on
52 Wh. Its playback total is Dell's claim; its burst steps are drawn at Intel's
35 W and 15 W limits; the rest is illustrative. The board map is the XPS 14's,
with the blocks the XPS 13 lacks faded. The tour stays on the XPS 14.

Where the XPS 13's documents differ: the product page shows the Thunderbolt 4
line "with Intel Core Ultra processors" under a Core 5 320 heading, while the
setup document and launch blog give the Core 5 320 USB 3.2 Gen 2; the price was
$699 at launch and $749.99 on 2026-12-11; ARK rates the Core Ultra 7 355 at
25 W base and Dell's XPS 13 setup document lists 15 W. The setup document read
is the Polish edition (July 2026, rev A01) from a retailer's site. It gives a
65 W USB-C adapter, 0 to 35 C operating and two more facts the product page
lacks. XPS 13 sources:

- https://www.dell.com/en-us/shop/dell-laptops/new-xps-13-laptop/spd/xps13dx13260laptop (read 2026-12-11)
- https://www.dell.com/en-us/blog/the-new-xps-13-a-commitment-delivered/ (read 2026-12-11)
- https://www.mediaexpert.pl/products/files/13/13013291/Instrukcja-obslugi-DELL-XPS-13-DX13260.pdf (read 2026-12-11)
- https://www.dell.com/en-us/blog/this-is-xps-now/ (read 2026-12-11)
- https://www.intel.com/content/www/us/en/products/sku/246018/intel-core-5-processor-320-6m-cache-up-to-4-60-ghz/specifications.html (read 2026-12-11)

## Sources

- Dell newsroom, *Dell Technologies at CES 2026: XPS returns* — the 27-hour
  Netflix and 40+-hour local-video claims, and their test conditions (Core
  Ultra 7 355, 2K LCD, 16 GB, 250 / 150 nits).
- Dell XPS 14 (DA14260) product and tech-specs page — 70 Wh 3-cell battery,
  displays, 3x Thunderbolt 4, weight.
- Intel ARK, Core Ultra X7 358H and Core Ultra 7 355 — core counts, clocks,
  25 W base / 80 W max turbo / 15 W minimum assured power, NPU 50 TOPS, Arc
  B390 12 Xe cores.
- Chips and Cheese (Panther Lake at ITT 2025), HWCooling, PCWorld, TechPowerUp —
  tile layout, the LP E-cores off the ring with the ring and L3 able to power
  down, Thread Director placing work on the LP E-cores first.
- Windows Central (XPS 14 vs XPS 16) — memory speeds and prices.
- Notebookcheck, Tom's Guide, TweakTown — reviews and measured battery results.

Dell's battery-life figures are Dell's claims; reviewers' results range from
about 16.75 hours (Notebookcheck, Wi-Fi browsing) to 43 hours (1 Hz refresh,
150 nits), depending on conditions.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).

## Time remaining, two ways (DCI-375)

`hoursRemaining` is the charge left divided by the draw right now. It answers
"how long at exactly this load", and on this day it falls from 9.9 h to 1.4 h
when the compile starts and returns to 17.8 h twenty minutes into the film.
The Day page now shows a second figure beside it: the same charge divided by
an exponentially weighted average of the draw, with a 30-minute averaging
time. `backend/app/estimate.py` (pure) holds the arithmetic and
`GET /api/estimate` (`machine=`, `scenario=`, `level=`) serves the table; the
day trace is not changed. The page computes the same figures from the trace
it already holds (`frontend/src/estimate.ts`), and `npm test` checks that file
against the backend's answers.

Over a stretch of `d` seconds at a constant `P` watts the average is updated
exactly, `avg <- avg * exp(-d/tau) + P * (1 - exp(-d/tau))`, seeded with the
first stretch's draw. Hours left at the end of each stretch of the XPS 14's
day:

| Stretch | Draw | Now | 5 min | 30 min | 60 min |
|---|---|---|---|---|---|
| lid | 1.8 W, 3 s | 38.9 | 38.9 | 38.9 | 38.9 |
| boot | 35 W, 20 s | 2.0 | 17.7 | 32.2 | 35.2 |
| idle | 3.2 W, 30 min | 21.3 | 21.3 | 24.2 | 27.7 |
| call | 6.4 W, 45 min | 9.9 | 9.9 | 11.3 | 14.0 |
| compile at PL2 | 45.5 W, 28 s | 1.4 | 6.4 | 10.1 | 13.0 |
| compile at base power | 30 W, 170 s | 2.1 | 3.3 | 7.4 | 10.2 |
| video | 3.4 W, 20 min | 17.8 | 16.4 | 10.2 | 11.5 |

"Now" is the figure for the next task. Five minutes of averaging still falls
to 3.3 h after a three-minute compile. Thirty minutes holds the compile to a
dip of about a third (11.3 to 7.4 h) and then trails the film: 10.2 h where
the film's own draw would last 17.8 h. Sixty minutes does not catch up
within the day. No averaging time is right for both, so the page shows
"at this load" and "typical (last 30 min)" side by side, with a slider from 0
to 60 minutes under the map. The compile itself spends 1.58 Wh more than the
film would have in the same 198 seconds, which is 0.47 h of film. Standby is
shown in days (59.3 Wh at 0.15 W is 16.5 days).

The page prints the trace's own two-place `hoursRemaining`, so the base-power
row reads 2.0 h there (2.05 printed to one place) where the unrounded 2.054
is 2.1 in the table above.

All of this is an estimate on the twin's illustrative watts. Windows'
battery figure uses its own averaging, which neither Dell nor Microsoft
publishes; nothing here is a claim about what Windows shows.
