# DellProPrecision7R1 — rack-workstation session digital twin

Same architecture as the other twins in this repo, applied to the **Dell Pro
Precision 7 R1 Rack** (model PW7R1260): a workstation in a 1U rack chassis,
434.00 x 606.44 x 42.80 mm, with an Intel Core Ultra desktop processor
(Series 2, up to the 125 W Core Ultra 9 285K), up to 128 GB of DDR5 with
optional error correction, NVIDIA RTX PRO Blackwell graphics up to the 300 W,
96 GB RTX PRO 6000 Blackwell Max-Q Workstation Edition, two lockable front
storage bays that Dell says hold up to 64 TB between NVMe and hard drives,
three PCIe slots, 10 GbE and 1 GbE on board, and one or two 800 W supplies.
Dell announced it on May 18, 2026 and it has been on sale since July 2026.

The one idea: **the workstation leaves the desk.** Dell describes the machine
as built for "secure, remote 1:1 workstation deployments": one user per
machine, sitting somewhere else. Input goes up the network link and encoded
pixels come down, and nothing else crosses. The graphics card, the project
data, the watts and the fan noise stay in the rack. Two hero counters exist to
be zero on every step: `projectDataAtDeskGb` and `workstationWattsAtDesk`.

Both zeros are computed.

- Each trace step declares what it places as `(kind, gigabytes)` pairs, and
  `engine.data_ledger()` routes each placement to where that kind of data is
  kept: the loaded project, scratch files and output to the rack, the picture
  on screen to the desk client's volatile memory, and any kind with no route
  to the desk, which is where a tower keeps everything.
- Each step declares what draws power as `{region id: watts}`, and
  `engine.power_ledger()` places each watt by **where that region is drawn on
  the anatomy map**. A region in the chassis counts in the rack; a region at
  the desk, or one that is not on the map, counts at the desk.

The tests check both halves of each: the session demonstrably does work (176
GB placed, a peak of about 504 W, a job run to 100%, all counted on the far
side), and an unrouted placement or a load drawn at the desk really would move
the desk counters.

The honest cost is the link. Every interaction pays a round trip, a 4K
viewport needs tens of megabits per second, and when the link drops the user
can neither see nor steer the workstation. `interactivePausedSeconds` is the
counter that is allowed to be non-zero. What the drop does not cost is the
work: `jobProgressPercent` rises across the `drop` step, because a job on a
GPU in a rack does not need the desk. That is the difference from
`DellThinClient/`, where a drop pauses the work.

The longest stage is the long GPU job, chosen because that is where a
workstation's hours go and it is the step the rack exists for: 300 W and
fans at 95%, in a room nobody sits in.

Related twins, and how this one argues with them:

- `DellThinClient/` is the other end of this session: the device at the desk
  that decodes pixels and keeps nothing.
- `DellProMaxTowerT2/` is the deskside opposite: the supply, the graphics card
  and the noise are all under the desk, with no link to depend on. The map's
  dashed `tower-space` region marks where it would stand, and is never lit.
- `DellProMaxGB300/` and `DellDesksideAgenticAI/` keep private AI work local by
  keeping the computer at the desk. This twin keeps the data in the building
  by keeping the computer in a rack; it is the smaller machine (96 GB of GPU
  memory against 252 GB of HBM).

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{StackView,AnatomyPage,
           CatalogPage,UseCasePage,SessionControls,SessionCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8078 background, frontend :5251
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8078` (override with `API_TARGET`).
  Trace endpoint is `GET /api/session` returning `SessionResponse`; also
  `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`,
  `/api/seats`, `/api/turbo`, `/api/rackfit`,
  `/api/health`. Pages: `/` (the session), `#anatomy`, `#components`,
  `#usecases`, `#rack`, `#tour`, `#tour/<stepId>`, and `#phase=<name>` / `#step=N` deep
  links.

Phase order:
`racked → wake → boot → connect → load → interact → render → drop → resume → finish → signout`.

| Step | Phase | What happens | At desk (GB / W) | In rack (GB) | Rack (W) | GPU | Fans | Job | Paused (s) |
|---|---|---|---|---|---|---|---|---|---|
| 0 | racked | off; Intel vPro listening on standby | 0 / 0 | 0 | 3 | 0% | 0% | 0% | 0 |
| 1 | wake | administrator powers it on out of band | 0 / 0 | 0 | 28 | 0% | 20% | 0% | 0 |
| 2 | boot | POST, OS, remote-display host listening | 0 / 0 | 0 | 103 | 0% | 30% | 0% | 0 |
| 3 | connect | the one user signs in; first frame | 0 / 0 | 0 | 117 | 5% | 30% | 0% | 0 |
| 4 | load | 112 GB read from the bays, in-chassis | 0 / 0 | 112 | 213 | 15% | 40% | 0% | 0 |
| 5 | interact | input up, 4K pixels down, 22 ms round trip | 0 / 0 | 118 | 291 | 55% | 55% | 0% | 0 |
| 6 | render | the long GPU job (max dwell) | 0 / 0 | 138 | 504 | 100% | 95% | 40% | 0 |
| 7 | drop | desk link down; session held; job continues | 0 / 0 | 138 | 504 | 100% | 95% | 55% | 90 |
| 8 | resume | same session reattached, further along | 0 / 0 | 138 | 504 | 100% | 95% | 60% | 90 |
| 9 | finish | 38 GB of output written to the bays | 0 / 0 | 176 | 165 | 20% | 35% | 100% | 90 |
| 10 | signout | desk dark; rack idle and still on | 0 / 0 | 176 | 85 | 0% | 30% | 100% | 90 |

Key invariants (enforced in `backend/tests/`):

- **No project data is ever at the desk** — `projectDataAtDeskGb == 0` on
  every step, with the rack's column recomputed from the steps' placements,
  and `test_an_unrouted_placement_would_land_at_the_desk` proving the zero is
  not a copy.
- **No workstation watt is ever drawn at the desk** —
  `workstationWattsAtDesk == 0` on every step; `rackWatts` is recomputed from
  the loads and the anatomy's zones, and
  `test_a_load_at_the_desk_would_move_the_desk_counter` proves that zero too.
- **The session demonstrably does work** — over 100 GB placed, over 400 W
  drawn, GPU at 100%, job to 100%.
- **The space under the desk is never lit** — the `ghost` region appears in no
  step's active set and no tour beat.
- **One workstation, one user** — `usersOnHost` is 0 or 1 and is 1 exactly
  while a session exists (Dell's 1:1).
- **One supply can carry the peak** — `rackWatts <= 800` on every step, which
  is what makes the optional second supply redundancy.
- **The long job is the power peak**, with the GPU at 300 W and the processor
  at 125 W, and **fans follow the watts** (more heat never means slower fans;
  fans lit whenever the host is powered).
- **vPro wakes the machine and then stands aside** — lit in exactly `racked`
  and `wake`; nobody at the desk is needed to start it.
- **Pixels come down and input goes up only in a live session**, input is a
  small fraction of the pixel stream, and the link is lit exactly when it
  carries something.
- **The desk holds one volatile frame, only while a session exists** (3840 x
  2160 x 4 bytes = 33.2 MB).
- **The project loads inside the chassis** — 112 GB between the bays, memory
  and GPU while the link carries a loading screen.
- **The link drop blinds the user and does not stop the job** — interaction
  paused rises, and on the same step job progress rises and rack watts are
  unchanged. Only the drop costs interaction.
- **The same session comes back further along.**
- **The long job is the unique longest stage** (`cycleCost`).
- **Work is never undone**; the output is written in the rack; afterwards the
  desk is dark and the rack is still on.

Geometry (`backend/tests/test_anatomy.py`), a stylized 100 x 60 map:

- The network link is one narrow strip spanning the full height; every desk
  region is strictly left of it and the whole chassis strictly right.
- `test_the_workstation_has_left_the_desk` — the desk holds exactly a display,
  input, a client and the ghost; every kind that computes, stores, powers or
  cools is in the rack.
- The GPU is the biggest thing drawn; the only storage is in the rack.
- The empty space is below everything the user touches and larger than the
  desk client that replaced the tower.
- Management, power and cooling are one row above the session path, not in
  it; the Ethernet ports and the remote-display host stand between the link
  and the GPU.

Tour: 8 beats, about 4 minutes, signature step `workstation-leaves-the-desk`,
pinned to the `render` trace step.

## How many one rack carries (`#rack`, `GET /api/rackfit`)

The machine is 1U, and a rack's power runs out long before its units.
`app/rackfit.py` reads watts per machine from `simulate()` (504 W on the long
job, the interact step's draw for the rest of the office, 85 W signed out) and
returns the machines that fit by space, by power and the smaller of the two,
with heat in kW and BTU/h. At 42U: 15 machines on 8 kW, 34 on 17.3 kW, all 42
on 25 kW. `?rack=&budget=&share=&redundancy=single|ab&watts=` adds `chosen`.

- With one feed, the budget is what the rack may draw continuously. With A and
  B feeds, it is one feed's rating, either feed carries everything, and it is
  held to 80% (NEC 210.20(A)'s 125% rule, read through [an IAEI Magazine
  article](https://iaeimagazine.org/magazine/2016/may2016/100-vs-80-choosing-the-right-ocpd-solution),
  not the code text).
- Estimates: the four rack budgets, 92% supply efficiency. The watts are
  illustrative, so the page lets the reader put in their own.
- Not counted in the headline: supply losses (at 92%, 14 fit on 8 kW, shown on
  the page), processor turbo, switches and PDUs. Phase balance and breaker
  curves belong to `PhysicsRackPower/`.

## Sourced, illustrative, unpublished

**Sourced (Dell's blog of May 18, 2026 and Dell's Canadian product page and
configurator; Intel's solution brief of August 2026):** 1U form factor and
dimensions; weight 9.94 to 16.65 kg; the processor list and wattages; the
graphics options, including the RTX PRO 6000 Blackwell Max-Q at 96 GB and 300
W; up to 128 GB DDR5 with optional ECC; two front-accessible lockable bays;
drive options and RAID levels; three PCIe slots; the ports; one 800 W supply
with a second optional; operation up to 35 °C; user-selectable thermal tables;
Intel vPro Enterprise as the default manageability option; Windows 11 Pro and
Ubuntu 24.04 LTS; "1:1 remote workflows"; availability in July 2026.

**Dell's claims, labelled as Dell's:** "up to 64 TB" of combined storage (the
combination of drives behind the figure is not published; two 24 TB hard
drives are 48 TB of it); "secure, remote 1:1 workstation deployments"; that
with dual supplies "a single power supply failure won't bring the system
offline".

**NVIDIA's figure:** the standard RTX PRO 6000 Blackwell Workstation Edition
draws 600 W against the Max-Q's 300 W. This is from the author's knowledge of
NVIDIA's published specifications and was not re-opened for this twin.

**Unpublished, with what stands in:**

- *The remote-display protocol or product.* Dell and Intel name none. The twin
  calls it the "remote-display host" and names no product; how users are
  authenticated and assigned, and whether a disconnected session is kept,
  depend on it.
- *Any noise figure.* Dell's page gives no acoustic data. The twin shows fan
  speed as a percentage and makes no decibel claim. That 1U fans are loud at
  full speed is general engineering, not a Dell statement.
- *A baseboard management controller.* Dell's page lists vPro options and no
  BMC or iDRAC; the twin says so and does not assert that none exists.
- *An R1-specific remote power-on procedure.* Using Intel AMT for the daily
  power-on is the twin's reading of what vPro Enterprise provides.
- *A specified desk device.* Dell names none.

**Illustrative (every one):** bit rates (6 to 60 Mbit/s down, 2 to 40 kbit/s
up), the 22 ms round trip, the 90-second link drop, the 112 GB project and 38
GB output, all component wattages except the GPU's 300 W and the processor's
125 W ratings, idle and standby draw, fan percentages, job progress, and the
desk client's unmodelled own draw.

**Naming.** Dell sells this machine as "Dell Pro Precision", not "Dell Pro
Max". What the research for this twin found on the repo's open question:
Dell's May 2026 blog groups the R1 with "Precision 5 Series" and "Precision 7
Series" laptops and "recently announced Pro Precision desktops"; a Dell
landing page titled "Dell Pro Precision Workstations" still lives at a URL
slug reading `dell-pro-max-desktops`; and Dell brochure files are now named `dell-pro-max-and-precision-desktop-brochure`
and `dell-pro-precision-and-max-laptop-family-brochure`. A web
search summary of one of those brochures reads "Dell Pro Max workstations are
transitioning to a new brand category, Dell Pro Precision", but the PDF could
not be read here, so that wording is second-hand. No source opened for this
twin gives a date for the change or says every Pro Max product is renamed.

**Sources not opened:**

- TechFinitive, "Dell Pro Precision 7 R1 rack workstation now available to
  order" (HTTP 403); its UK pricing is known only from a search summary and is
  not used.
- The ITPro article quoted in this twin's brief could not be found by search;
  its quotation matches Dell's own wording and nothing rests on it.
- Dell's "Pro Max and Precision desktop" brochure PDF (downloaded, but no PDF
  text tool was available).
- Intel's partner-spotlight page for the R1 is listed in the anatomy sources
  but was never fetched; nothing in the twin rests on it.

Intel's solution brief was read as a PDF. Dell's blog, the Dell Canada
configurator, Techzine and the Japanese Cloud Watch article were read through
a summarising fetcher, not in full.

No product photos ship; `photo` fields are `None`.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
