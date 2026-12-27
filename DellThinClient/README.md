# DellThinClient — thin-client session digital twin

Same architecture as the other twins in this repo, applied to Dell's
thin-client stack: the **Dell Pro Micro Thin Client** (model Q9M1260: Intel
N150, N250 or Core 3 N350, 8 or 16 GB of DDR5, one M.2 2230 slot for UFS or
PCIe storage, passively cooled, powered over USB Type-C), **Dell ThinOS 10**
(the closed endpoint operating system Dell formerly sold as Wyse ThinOS; first
released February 2025), and **Wyse Management Suite** (WMS, the console that
pushes policy, packages and firmware to devices in groups).

A thin client is an endpoint whose job is to show a desktop that runs
somewhere else. The one idea: **nothing lives on the endpoint.** A user signs
in through a connection broker (Citrix, Omnissa Horizon, or Microsoft Azure
Virtual Desktop and Windows 365), the desktop runs in a datacentre or a cloud,
keystrokes go up the network link and pixels come down, and a saved file lands
on storage beside the desktop. After sign-out, a link failure or a power cut,
the device holds an operating system image and a policy, and none of the
user's data. The hero counter is `userDataOnDeviceMb`, which exists to be zero
on every step.

The zero is computed. Each trace step declares what it writes as
`(kind, megabytes)` pairs and `engine.data_ledger()` routes each write to where
that kind of data is kept: documents, recovery files and the profile to the
datacentre, the picture on screen to volatile memory, and any kind with no
route to the device's own storage, which is what an ordinary PC does with
everything. The tests check both halves: the session demonstrably does work
(one file saved, 4.5 MB written, all counted on the far side), and an unrouted
write really would move the device's counter.

The honest cost is the link. Every keystroke pays its latency, and when it
drops the user cannot work, because the desk has no local applications or
files to fall back on. `workPausedSeconds` is the counter that is allowed to be
non-zero, and the link drop is the trace's longest stage. What the drop does
not cost is the work: the session stays in the datacentre, marked
disconnected, with the unsaved keystrokes held.

This is the deliberate inverse of `DellProMaxPlus/`, where the point is that
everything stays on the device.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main,
                drops,drops_panel,thermal,calls,call_panel}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{StackView,AnatomyPage,
           CatalogPage,UseCasePage,SessionControls,SessionCounters,LevelControl,DropsPanel,
           HeatPanel,CallPanel}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8062 background, frontend :5235
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8062` (override with `API_TARGET`).
  Trace endpoint is `GET /api/session` returning `SessionResponse`; also
  `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`,
  `/api/health`, `/api/scenarios`, `/api/drops` and `/api/thermal?room=&mount=`. Pages: `#drops`,
  `#anatomy/heat`, `/` (the session), `#anatomy`, `#components`,
  `#usecases`, `#tour`, `#tour/<stepId>`, and `#phase=<name>` / `#step=N` deep
  links, `#scenario=call-offloaded` / `call-not-offloaded` (joined with
  `&step=N` or `&phase=call`).

Phase order:
`off → boot → checkin → signin → connect → work → drop → resume → powerloss → empty`.

| Step | Phase | What happens | On device (MB) | In datacentre (MB) | Files saved | Unsaved keystrokes | Paused (s) |
|---|---|---|---|---|---|---|---|
| 0 | off | flash holds the OS image and 240 KB of policy | 0 | 0 | 0 | 0 | 0 |
| 1 | boot | Secure Boot verifies the ThinOS image | 0 | 0 | 0 | 0 | 0 |
| 2 | checkin | WMS confirms policy, packages, firmware | 0 | 0 | 0 | 0 | 0 |
| 3 | signin | identity provider verifies; broker names the desktop | 0 | 0 | 0 | 0 | 0 |
| 4 | connect | display protocol up; profile loads | 0 | 1.5 | 0 | 0 | 0 |
| 5 | work | 1,800 keystrokes typed | 0 | 1.9 | 0 | 1,800 | 0 |
| 6 | work | save: the file lands in the datacentre | 0 | 4.3 | 1 | 0 | 0 |
| 7 | work | 900 more keystrokes, unsaved | 0 | 4.5 | 1 | 900 | 0 |
| 8 | drop | link down (max dwell); session disconnected, alive | 0 | 4.5 | 1 | 900 | 40 |
| 9 | resume | broker reattaches the same session | 0 | 4.5 | 1 | 900 | 40 |
| 10 | powerloss | plug pulled; the frame in RAM is gone | 0 | 4.5 | 1 | 900 | 40 |
| 11 | empty | device holds what it held at step 0 | 0 | 4.5 | 1 | 900 | 40 |

All megabytes, rates, latencies and seconds are illustrative.

Key invariants (enforced in `backend/tests/`):

- **No user data ever lives on the device** — `userDataOnDeviceMb == 0` on
  every step, and the session demonstrably does work (`filesSaved >= 1`,
  `sessionDataMb > 4`).
- **The zero is not a copy** — `sessionDataMb` is recomputed from each step's
  writes; a write of an unrouted kind lands on the device in `data_ledger()`.
- **What the device holds is configuration, and it never changes** —
  `deviceConfigKb` is the same on every step; the first and last steps light
  the same single endpoint region, the flash.
- **The frame is volatile** — one 1920 x 1080 frame (8.3 MB) in device memory
  while a session is shown, zero the moment power is lost.
- **Nothing uses the network before the image is verified**; policy, then
  identity, then desktop.
- **WMS configures and then stands aside** — lit in `checkin` and no other
  phase. The broker is lit in exactly `signin` and `resume`.
- **Pixels down and keystrokes up only in a live session**, and the input
  stream is a small fraction of the pixel stream.
- **The link drop pauses the work without losing it** — pixels and input fall
  to zero and `workPausedSeconds` rises, while session data, files saved and
  unsaved keystrokes are unchanged; the session is `disconnected`, not gone.
  Only the drop adds to work paused, and it is the unique longest stage.
- **The same session comes back**; **a power cut takes the frame and nothing
  else**; work is never undone.

Geometry carries the lesson (`anatomy.py`, stylized 100 x 60, pinned in
`tests/test_anatomy.py`): the network link is a narrow full-height strip;
every desk region is strictly left of it and every other region strictly
right; the only region of kind `userdata` is on the right; the virtual desktop
is the largest thing drawn and the device's flash is less than half the size
of the datacentre's storage; WMS sits in the control row above the session
path, never in it; the gateway stands between the link and the desktop.
`StackView.tsx` derives the zone outlines from each region's `zone` field and
draws the keystrokes-up and pixels-down arrows only while the link and the
gateway are both lit.

Catalog (10 categories) and use cases (3) are backend data: endpoint hardware,
endpoint operating system (ThinOS 10 versus Windows 11 IoT Enterprise, where
the claim does not transfer automatically), boot integrity, Wyse Management
Suite (Standard, Pro on premises, Pro public cloud, automatic discovery),
connection broker, sign-in and certificates, network link, where the desktops
run, profile and file storage, monitors and peripherals. Use cases: a hospital
ward where the desktop follows the nurse, two thousand contact-centre seats
managed by three administrators, and a branch office on a link that is not
good enough (the case that shows the price). The organisations are
representative, not named customers.

Reading levels: the anatomy overview, the session intro and all 12 trace steps
are authored at all five levels; the tour intro and its 10 scripts at 1, 3 and
5. Tour signature step: `nothing-on-the-endpoint`, pinned to trace step 6 (the
save).

## Sourcing and what is not published

- Hardware facts are from Dell's Pro Micro Thin Client product pages and
  Notebookcheck's coverage (April 2026). The 128 GB UFS option is on Dell's
  Canadian listing; other regions list different storage.
- ThinOS claims (closed architecture, zero rights by default, no public APIs
  or command shell, only Dell-certified applications, firmware designed to
  exclude local files and user data, Secure Boot and AES encryption, images
  validated by checksum and digital signature) are Dell's, from its ThinOS
  page and its July 2025 security blog post, and are labelled as Dell's in the
  copy. "The most secure thin client operating system" is Dell's claim, based
  on its own January 2025 comparison.
- Dell does not publish how the ThinOS image is laid out on flash, and the
  sources read for this twin do not use the phrase "read-only file system".
  The twin says the image is verified before it runs and that the firmware is
  designed without local user storage, and does not claim a partition scheme.
- Whether the Q9M1260 carries a TPM was not verified, so the twin draws
  Secure Boot only.
- ThinOS 10 has had security advisories (for example DSA-2025-454). The copy
  says so: closed does not mean it never needs patching.
- The broker list is from the ThinOS 10.x administrator's guide's section
  headings (Citrix, Omnissa, Azure Virtual Desktop, Windows 365, Microsoft
  RDS, Leostream, Parallels RAS, Systancia) and Dell's ThinOS page (Amazon
  WorkSpaces).
- Every session number (megabytes, Mbit/s, kbit/s, 28 ms, 40 s, 240 KB of
  policy) is illustrative.

## A video call

`GET /api/session?scenario=call-offloaded|call-not-offloaded` plays the first
five steps and then `invite`, `call`, `end`. Without the parameter the answer
is unchanged. `userDataOnDeviceMb` is still zero (frames are volatile), and the
map has a `meeting-service` region outside the datacentre.

| On the call step | Offloaded | Not offloaded |
|---|---|---|
| Camera up, Mbit/s | 1.5 | 1.5 |
| Call video direct from the service, Mbit/s | 1.5 | 0 |
| Display stream, Mbit/s | 0.3 | 4.0 |
| Whole link, Mbit/s | 3.3 | 5.5 |
| Desktop cores | 0.2 | 2.0 |
| Thin client processor | 55 % | 30 % |

- Arithmetic: raw 720p30 at 16 bits a pixel is 442 Mbit/s.
- Read: [Microsoft's recommended 1,500 kbit/s each way for one-to-one
  video](https://learn.microsoft.com/en-us/microsoftteams/prepare-network);
  [offloaded media goes direct and an unoptimised call is processed in the
  virtual machine](https://learn.microsoft.com/en-us/microsoftteams/vdi-2);
  [Citrix compresses a redirected webcam on the client and does not transcode
  it on the host](https://docs.citrix.com/en-us/citrix-virtual-apps-desktops/multimedia/webcam-compression.html).
- Estimates: the display stream's rates, the redirected camera's rate, every
  processor figure. The not-offloaded link carries more only while the display
  stream's video costs over 1.8 Mbit/s. The Citrix page also gives 350,000
  bit/s as a default for webcam video, which would lower that path's uplink and
  leave the ordering as it is (4.35 against 3.3).
- **Not read:** which call plugins ThinOS 10 ships. Dell's release notes PDF
  returned 403, so no plugin is named.
- **Assumption:** the plugin stores nothing on the device. Microsoft's Windows
  plugin keeps logs and settings on the endpoint (it says user data can grow to
  about 100 MB). What a ThinOS plugin keeps was not read, so the zero on the
  call steps rests on Dell's general design claim.

## What a link drop costs

"A drop costs time but not work" is true for the 40 s drop the trace plays,
and it has a condition: **the drop must end before the broker logs the
disconnected session off**. `drops.py` puts an outage against three timers
(the hold, the automatic reconnect, the logoff); the logoff counts from the
end of the hold, so work is lost only past hold + logoff. The drop step
carries `dropBand` (`hold`).

Under the worked policy (Citrix's 180 s and 120 s defaults, and a one-hour
logoff that is an estimate, not anyone's default), with lognormal outages of
median 6 s and log-spread 1.6 (estimates): 98.32 % of drops are held, 0.95 %
sign back in by themselves, 0.72 % (about 1 in 140) need a sign-in by hand and
0.003 % lose work. Mean outage 21.6 s, mean pause 21.9 s. Shortening the hold
to 60 s adds 0.72 s to the mean pause and takes hand sign-ins to 1.67 %.

Citrix as shipped does not log disconnected sessions off at all. Azure Virtual
Desktop retries for about 30 s and then asks. Omnissa's pages refused the
read, so its row is a placeholder, hatched on screen.

## The fanless box

`twinkit/thermal/passive.py` (physics) and `thermal.py` (this box) model three
guesses: an aluminium top, a steel shell, and a vented plastic shell. Dell's
pages that were read name no shell material, vents, pad or operating range, so
none of the three is claimed to be the product. In all of them the touch limit
(48 C, an estimate; IEC 62368-1 was not read) is reached at fewer watts than
Intel's 105 C junction. With the aluminium top: 7.66 W flat and 6.57 W
standing in a 25 C room, 4.16 and 3.62 W at 35 C. Behind a monitor is modelled
as standing in air 10 K warmer. A 2 mm plastic face spreads heat about 6 mm and
works at 8 % of a face at pad temperature. `python3 tools/passive_tables.py`
regenerates the spreading and watts tables with a finite-difference fin.

## Where the desktop can live

`latency.py` splits the trace's 28 ms "key press to changed pixel" into work
that costs the same at any distance and time in the fibre (DCI-289), and the
panel under the session trace (`#reach`) draws it. The engine's work steps
now read their 28.0 from this module; the trace is byte-identical.

    rtt   = fixed + 2 x route factor x distance x 5 us/km
    fixed = input 1 + render 3 + encode 5 + decode 3 + half a frame

Half a frame at 60 frames a second is 8.33 ms, so fixed is 20.33 ms and the
28 ms leaves 7.67 ms of fibre: about 767 km of cable, about 511 km on the map
at a route factor of 1.5.

| Budget | Frame rate | Fixed | Left for the network | Reach on the map |
|---|---|---|---|---|
| 28 ms (trace, no jitter allowance) | 60 | 20.33 ms | 7.67 ms | 511 km |
| 50 ms (5 ms kept for jitter) | 60 | 20.33 ms | 24.67 ms | 1,644 km |
| 100 ms (5 ms kept for jitter) | 60 | 20.33 ms | 74.67 ms | 4,978 km |
| 28 ms | 30 | 28.67 ms | none | nowhere |
| 50 ms | 30 | 28.67 ms | 16.33 ms | 1,089 km |
| 100 ms | 30 | 28.67 ms | 66.33 ms | 4,422 km |

Dropping the host to 30 frames a second costs 8.33 ms, the same as 556 km.

- **Sourced (read 2026-12-19):** Citrix's target frame rate defaults to a
  30 fps maximum; RDP is limited to 30 fps unless `DWMFRAMEINTERVAL` is set on
  the session host; Microsoft asks for a network round trip under 150 ms to
  the Azure region (the network alone: 10,000 km at this route factor);
  Nielsen's 0.1 s is a usability heuristic. So the 28 ms assumes a host tuned
  to 60 fps: at the vendors' default the fixed work alone is more than 28 ms.
- **Estimates:** every part of the fixed work, the 5 ms jitter allowance, the
  route factor, and the 50 ms typing budget. All move on sliders. 5 us/km
  follows from a fibre index near 1.47.
- **Not read:** Omnissa Blast's frame-rate default.
- **Graded lab** (`#labs`, `#lab=distance-or-frame-rate`; `GET /api/labs`,
  `POST /api/labs/{id}/grade`, `GET /api/explain`; `app/labs.py`, pure): "1,200
  km: distance or frame rate?" The body is the reach panel's inputs. The start
  (1,200 km, 30 fps, the twin's estimates) reads 51.67 ms against the 50 ms
  typing budget with the 5 ms allowance and fails; 60 fps reads 43.33 ms and
  scores 100. Criteria, all measured from the inputs: frames sent >= 30 (the
  work line; 0 fps fails), fps <= 60 (the most the RDP page names), the four
  parts >= 12 ms, jitter >= 5 ms, route factor >= 1.5, and the budget. The
  objective is the distance the desktop moves, par 0, worst 111.1 km: moving to
  about 1,089 km at 30 fps also passes, at 70. That a move costs more than a
  setting is the lab's assumption; no price is modelled. From 34 fps up the
  desktop can stay where it is.

The spec's own table (530, 1,670, 5,000, 1,130, 4,470 km) rounds the half
frame to 8 ms; `tests/test_latency.py` pins both tables.

Cross-references: `DellProMaxPlus/` (the inverse: everything stays on the
device), `DellNativeEdge/` (the same check-in-and-take-policy idea for edge
servers), `DellFortZero/` (identity as one pillar of an access decision),
`DellXPS14/` (the other kind of client: a full computer on a battery),
`DellPrivateCloud/` and `DellVxRail/` (where the desktops actually run; VxRail
carries a VDI use case), `DellPowerScale/` (where the profiles and files are
kept).

## Photos

The guided tour shows licensed photographs, fetched once through the pipeline in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md) (`images.json` is the manifest, `photos.lock.json` the record). Each caption says what the photo actually shows.

- `wyse-5070`: A Dell Wyse 5070, an earlier Dell thin client from the same family, not the Pro Micro Thin Client this twin models. The box on the desk is this small because the desktop runs somewhere else. Credit: -stk · CC BY-SA 4.0 · Wikimedia Commons. [Source](https://commons.wikimedia.org/wiki/File:Dell_Wyse_5070_01.jpg).
