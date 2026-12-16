# DellUltraSharp52 — the monitor as the desk's hub

Same architecture as the other twins in this repo, applied to the **Dell
UltraSharp 52 Thunderbolt Hub Monitor (U5226KW)**: a 51.5-inch, 4200R curved,
21:9 IPS Black panel of 6144 x 2560 pixels at 120 Hz, with a hub built in.
Dell's figures for the hub: one Thunderbolt 4 upstream port (40 Gb/s,
DisplayPort 1.4 Alt Mode, up to 140 W of power delivery), two DisplayPort 1.4
and two HDMI 2.1 inputs, three USB-C upstream data ports, 2.5 Gb Ethernet,
downstream USB-A and USB-C ports, picture-by-picture (PBP), picture-in-picture,
internal multi-stream transport (iMST) and a built-in KVM switch for up to four
PCs. Announced at CES in January 2026 and on sale since January 6, 2026
(reported US$2,899.99 with stand, $2,799.99 without). It is a shipping product.

The one idea: **the monitor is the desk's hub.** Several computers plug into
the monitor, each is given its own rectangle of the one panel, and one keyboard
and mouse are switched to whichever is in use. The dock and the second, third
and fourth monitors are deleted. The hero counters `docksOnDesk` and
`extraMonitors` exist to be 0, and the test derives the zero from the drawn map
(nothing but cables between any computer and the monitor).

The trace is a desk filling up, and it keeps the costs on screen:

- **pixels**: the regions handed out sum exactly to the panel's 15,728,640.
  One computer has 6144 x 2560; two have 3072 x 2560 each; four have
  3072 x 1280 each. Sharing creates no pixels.
- **cables**: 1 for the computer on the Thunderbolt port, 2 (video + USB-C
  upstream) for each other: 1, 3, 7.
- **bandwidth**: a region's uncompressed stream against its input's link. The
  full panel is 56.6 Gb/s against DisplayPort 1.4's 25.92 (needs at least
  2.185 : 1); a quarter is 14.2 Gb/s and fits as it is.
- **power**: `wallWatts == displayWatts + hostWatts + downstreamWatts +
  lossWatts`, under Dell's 430 W maximum; only the Thunderbolt computer is
  charged, whoever has the keyboard.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{DeskView,AnatomyPage,
           CatalogPage,UseCasePage,DeskControls,DeskCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8089 background, frontend :5262
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8089` (override with `API_TARGET`).
  Trace endpoint is `GET /api/desk` returning `DeskResponse` (the trace, the
  panel constants, and the `layouts` contrast table); also `/api/anatomy`,
  `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`, `/api/health`.
  Pages: `/` (the desk), `#anatomy`, `#components`, `#usecases`, `#tour`,
  `#tour/<stepId>`, and `#phase=<name>` / `#step=N` deep links.

Phase order: `standby → attach → display → hub → second → split → kvm → four →
roam → steady`.

| Step | Phase | What happens | Shown | Layout | Cables | Keyboard | Wall W |
|---|---|---|---|---|---|---|---|
| 0 | standby | monitor on mains, nothing connected | 0 | none | 0 | — | 0.5 |
| 1 | attach | laptop A on Thunderbolt, 140 W contract | 0 | none | 1 | — | 76.8 |
| 2 | display | whole panel to laptop A | 1 | 1x1 | 1 | — | 166.2 |
| 3 | hub | keyboard, mouse, webcam, 2.5 GbE over the same cable | 1 | 1x1 | 1 | A | 172.68 |
| 4 | second | desktop B: DisplayPort + USB-C upstream | 1 | 1x1 | 3 | A | 172.68 |
| 5 | split | PBP, two regions of 3072 x 2560 | 2 | 2x1 | 3 | A | 172.68 |
| 6 | kvm | keyboard to desktop B | 2 | 2x1 | 3 | B | 172.68 |
| 7 | four | laptop C and mini PC D; 3072 x 1280 each (max dwell) | 4 | 2x2 | 7 | B | 188.88 |
| 8 | roam | keyboard to laptop C; power stays on A | 4 | 2x2 | 7 | C | 188.88 |
| 9 | steady | laptop A at 130 W, a phone at 27 W | 4 | 2x2 | 7 | A | 239.64 |

A step authors only who is connected, who is shown, who has the keyboard and a
few watts. Region sizes, pixel sums, cable counts, stream rates, compression
ratios, lit regions and the conventional-desk counterfactual are computed.

Key invariants (enforced in `backend/tests/`):

- **No dock and no extra monitor on any step**, and the zero is the count of
  non-cable things between a computer and the monitor on the drawn map.
- **The counterfactual is computed**: a conventional desk would hold one
  monitor per computer shown, one keyboard per computer connected, one dock
  per laptop: 4 / 4 / 2 against 1 / 1 / 0.
- **Region pixels sum exactly to the panel** whenever anything is shown;
  `split(cols, rows)` tiles the panel with no gap or overlap and refuses a cut
  that leaves a pixel over. Dell's 51.5-inch diagonal follows from 6144 x 2560
  at 129 ppi.
- **Cables are 1 for Thunderbolt and 2 for each other source**, equal to the
  wire count on the map, and never fall. Four upstream paths (Thunderbolt + 3
  USB-C) is where four computers comes from.
- **Exactly one computer has the keyboard** once the hub is up; a switch never
  changes the layout, the contract or the draw.
- **Power does not follow the keyboard**: only the Thunderbolt source is ever
  charged, the draw never exceeds 140 W, and laptop C holds the keyboard at
  0 W.
- **The full panel needs compression on DisplayPort 1.4 and a quarter does
  not**; every source's stream divided by its stated ratio fits its link.
- **The power ledger closes on every step inside 430 W**; display power is the
  same for every layout (one backlight); at steady use under 30% of the wall
  draw is display.
- **The four-way split is the unique longest stage** (`cycleCost` max), and
  every layout change dwells longer than any keyboard switch: what you wait
  for is computers re-detecting their display.
- **Geometry** (`tests/test_anatomy.py`): no dock kind and nothing but cables
  between sources and the monitor; one cable for `pc-a`, a video and a USB
  cable for each other; the Thunderbolt port is the only socket wired to both
  the scaler and the KVM switch; cables are the thinnest shapes; the panel is
  four equal quarters tiling a rectangle in exactly 6144 : 2560, the largest
  thing drawn, over one full-width backlight; video runs up, USB runs down.

## The second monitor: UltraSharp 32 (U3225QE)

`?monitor=u3225qe` (or `#monitor=u3225qe`) switches the desk and the anatomy to
the single-desk version of the same idea. `GET /api/desk?monitor=u3225qe` and
`GET /api/anatomy?monitor=u3225qe` serve it, `GET /api/monitors` compares the
two, and an unknown id is a 404. The default answers are unchanged. The guided
tour, the ports catalog and the use cases stay about the 52-inch monitor.

Nine steps: `standby, attach, display, hub, second, split, kvm, chain, steady`.
Two computers (a Thunderbolt laptop, a desktop on HDMI plus USB-C) and a second
screen chained off the 15 W Thunderbolt downstream port, so **extra monitors is
1 on this desk**, not 0.

| | U5226KW | U3225QE |
|---|---|---|
| W per megapixel | 4.04 | 3.68 |
| Maximum / typical | 6.76 | 10.98 |
| Maximum less Thunderbolt power passed on | 290 W | 180 W |

The bar "What the maximum is made of" cuts each maximum into typical screen,
Thunderbolt up, Thunderbolt down and the rest (149.5 W for the U3225QE; with the
30.5 W screen that is the 180 W).

- **Figures** (`backend/app/monitors.py`, one source line each): Dell's user's
  guide, read through the ManualsLib copy on 2026-12-12 (dl.dell.com returned
  403), and the dell.com product page as quoted in DCI-187 (not re-read).
- **Left out:** a wattage limit for each USB-A or USB-C port. The guide's USB
  table gives only a "common power consumption" of 4.5 W per port.
- **Illustrative:** the laptop's and ports' watts, the 8% loss, the equal split
  and the timings. No HDR-peak step: no figure for one was found, so the screen
  never draws more than 30.5 W.

## The panel from the seat (TI-026)

Equal pixels are not equal size to the eye. `backend/app/viewing.py` takes the
width along the surface, the curve radius and the viewing distance and gives,
for any column, its azimuth, range, incidence and apparent character size
relative to the centre. `GET /api/viewing?monitor=&distance_mm=` (500 to 1200)
serves it; the desk page draws it from above, to scale, with a distance slider,
a flat-panel toggle and a sample character per region. The response also carries
every slider stop (50 mm apart), so the static copy moves the seat without a
server; a `distance_mm` between stops works only against a running backend.

From the 750 mm seat the outer edge is 40.5 degrees off the centre line, 929 mm
away and 32 degrees from square: a character there looks 68% as wide and 81% as
tall as at the centre. Flat at the same width it would be 61% x 78%.

- Sourced: 4200R and 129 ppi (Dell, via TFTCentral); the U3225QE's 697.31 mm
  active width (Dell's user's guide, ManualsLib copy, p. 15).
- Derived: the U5226KW's 1,210 mm width along the arc (6144 px at 129 ppi).
- Assumed: the 750 mm seat; the U3225QE being flat (no source read says either
  way).
- Not modelled: head turning, vertical position (figures are along the eye-level
  row), IPS off-angle contrast. No legibility threshold, because no ergonomics
  standard was read.

## Where research changed the brief

- **"One cable" is true for one computer of four.** The monitor has a single
  Thunderbolt upstream. Every other computer needs a video cable plus a USB-C
  upstream cable, and Dell lists power delivery only on the Thunderbolt port,
  so a second laptop keeps its own charger. The twin counts this (7 cables,
  one source charged) and does not claim every dock is deleted.
- **The upstream port is Thunderbolt 4, not 5**, with DisplayPort 1.4 Alt
  Mode. The full panel therefore does not fit uncompressed, which became the
  bandwidth ledger.
- **Four computers is four upstream USB paths**, not five video inputs. This
  is the twin's reading of the port list.

## What is sourced, and what is not

- **Dell's figures** (product page, and TFTCentral / MacRumors reporting of the
  announcement): panel size, curve, resolution, refresh, 129 ppi, brightness,
  contrast; the port list and the 140 W and 27 W figures; PBP, PIP, iMST, KVM
  and up to four PCs; 63.6 W operating, 430 W maximum, 0.5 W standby; price
  and availability. "World's first 52-inch 6K" and "up to 60% less blue light"
  are Dell's claims and are labelled so.
- **Standards**: DisplayPort 1.4 HBR3 at 8.1 Gb/s per lane and DSC (VESA);
  28 V x 5 A = 140 W (USB PD 3.1 EPR); HDMI 2.1's 48 Gb/s maximum.
- **Arithmetic on sourced figures**: pixel counts, region diagonals, raw
  stream rates (active pixels only, no blanking), compression ratios.
- **Illustrative**: the equal partition shapes (2x1, 2x2); 120 Hz kept in PBP;
  every watt drawn by the laptop and the ports; the 12 W waking draw; the 8%
  conversion loss; all timings and dwell costs.
- **Not published in the pages opened, and not invented**: Dell's list of PBP
  partition shapes; per-input mode tables and DSC settings; the HDMI ports'
  link rate (the standard's maximum is used); how the KVM owner is selected;
  whether the Ethernet port can be pinned to one computer (the twin has it
  follow the keyboard and says that is its reading); the monitor's internal
  design (the map is a functional block diagram). Dell's page gives the
  downstream USB-C count as 2 in one table and 4 in another; the twin uses 2.
- **Sources that could not be opened or were not opened**: Dell's press
  release (not found; coverage used instead); Dell's user guide; the Tom's
  Hardware article body (headline only); the USB PD 3.1 announcement PDF
  (carried over from `DellThunderboltDock/`'s source list, not re-opened); no
  HDMI Forum page was opened for the 48 Gb/s figure. Dell's product page was
  read truncated.

Reading levels: the anatomy overview, the intro and all 10 trace steps are
authored at all five levels; the tour intro and its 7 scripts at 1 / 3 / 5.
Tour signature step: `four-computers-one-panel`.

No product photos ship, and no schematic file in `frontend/public/`.

Cross-references: `DellThunderboltDock/` (the box this replaces for one laptop;
its handshake lesson applies unchanged to this monitor's Thunderbolt port and
is not repeated, and it still wins above 140 W), `PhysicsDisplay/` (a hub
monitor's nameplate is mostly what it passes on, not display power),
`DellAlienwareOLED39/` (every pixel its own light; here one backlight serves
every region), `DellXPS14/` (a laptop that would sit on the one cable).

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, product family and part type. One candidate was read and declined; `images.json` records which and why. Nothing else openly licensed shows this product, so the tour keeps the schematic.
