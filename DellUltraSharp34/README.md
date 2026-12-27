# DellUltraSharp34: the daisy-chain budget

A twin of two **Dell UltraSharp 34 Curved Thunderbolt Hub Monitors (U3425WE)** on one laptop port: the second monitor plugs into the first. $984.99 each on Dell's page (read 2026-12-19). Its one idea: **one cable carries two monitors, a network port and a USB hub, and they share one 40 Gb/s link.** The hero counter is `cablesToLaptop`, which is 1 on every step. The cost is bandwidth.

```bash
scripts/dev.sh DellUltraSharp34        # backend :8168, frontend :5341
```

Trace: `GET /api/chain`. Built for DCI-237.

## What the twin says

1. **One cable, monitor asleep.** A Thunderbolt 4 cable, 40 Gb/s each way.
2. **One monitor.** 3440 x 1440 at 120 Hz and 8 bits per colour is 15.99 Gb/s (Dell's guide gives the pixel clock, 666.1 MHz). It travels as a DisplayPort connection inside the cable; the narrowest that carries it reserves 17.28 Gb/s. 22.72 is left.
3. **The hub.** A USB copy at 10 Gb/s and a busy 2.5GbE port ask for 12.5 Gb/s and get it.
4. **The second monitor.** Dell's guide lists both at 120 Hz from a Thunderbolt laptop over a Thunderbolt 4 cable, with the Thunderbolt Daisy Chain setting on Optimized. Two connections reserve 34.56 of 40.
5. **The squeeze** (the signature step). The hub asks for 12.5 Gb/s and 5.44 is left. The network keeps 2.5 and the USB copy gets 2.94 of 10. Neither panel changes.
6. **Split.** The first monitor's internal MST presents two 1720 x 1440 displays: three displays, one cable.
7. **Charge.** 90 W to the laptop plus the monitor's 31.5 W is at least 121.5 W from the wall, against Dell's 250 W maximum.
8. **A USB-C laptop without Thunderbolt.** Dell's guide lists the first monitor at 120 Hz and the second as not supported.

The map draws the cable's budget as a bar under the monitors: each picture's reservation, what the hub is getting, and what is unused.

## Which model of the chain, and why

DCI-237 asked that the twin not assume how the chain carries the second picture. `backend/app/chain.py` holds two models and Dell's table, and `pick_model()` returns the one that reproduces every row (it raises if neither does, and a test covers that).

| Dell's guide: laptop, cable between the monitors | First | Second | One connection per monitor | One DisplayPort 1.4 link split in two |
|---|---|---|---|---|
| TBT4 or TBT3, Thunderbolt 4 cable | 120 Hz | 120 Hz | agrees | disagrees (2 x 15.99 exceeds 25.92; predicts 60 Hz on both) |
| TBT4 or TBT3, USB-C cable | 120 Hz | Not supported | agrees | disagrees |
| USB-C (MFDP), Thunderbolt 4 cable | 120 Hz | Not supported | agrees | disagrees |
| USB-C (MFDP), USB-C cable | 120 Hz | Not supported | agrees | disagrees |

A split link would not care whether the laptop or the second cable is Thunderbolt; Dell's table does. Allowing compression rescues the first row for the split-link model and none of the other three. So the twin draws one DisplayPort connection (a tunnel) per monitor.

## Invariants (tested)

- The trace passes the shared invariants; `engine.py`, `catalog.py` and `chain.py` are pure.
- `cablesToLaptop` is 1 on every step, counted from the map's wires, and `test_anatomy.py` pins that only one wire touches the laptop.
- On every step: reserved + left = the link; each picture fits its reservation; the hub is never delivered more than it asked for or more than is left.
- Between the chain and the squeeze steps no panel's rate or reservation changes; only the hub's delivery falls.
- Every refresh rate in the trace is a cell of Dell's table.
- Exactly one of the two models reproduces Dell's table.
- The wall draw never exceeds Dell's 250 W.
- The signature tour step `one-cable-forty-gigabits` sits on the trace step labelled "One cable, 40 Gb/s: the pictures keep 34.56 and the USB copy slows to 2.94".

## Where the numbers come from

**Sourced (Dell's US product page, read 2026-12-19).** Price; panel; the Thunderbolt 4 upstream port (90 W) and downstream port (15 W, "for daisy chaining"); the hub's ports; 2.5GbE; internal MST as two 1720 x 1440 displays; that a single-cable chain requires Thunderbolt; 31.5 W on, 0.5 W standby, 0.3 W off, 250 W maximum; weights and VESA pattern.

**Sourced (Dell's user's guide, Rev. A01, a distributor's copy; Dell's support site returned 403).** The daisy-chain table above; the Optimized note; the pixel clocks (666.1, 538.4 and 319.8 MHz); 8 bits on every row of the video bandwidth table; 40 Gbps on the upstream port; the USB port counts.

**Sourced (the Linux kernel's Thunderbolt driver, read 2026-12-19).** A DisplayPort tunnel's bandwidth is rate x lanes x 8/10: 17.28 Gb/s for four lanes of HBR2, 25.92 for four of HBR3, 12.96 for two of HBR3. This is one operating system's driver, not Dell's statement.

**Through summaries.** 40 Gb/s for Thunderbolt 3 and 4, and the HBR2 and HBR3 payloads (Wikipedia). Intel's and VESA's documents were not read.

**The twin's arithmetic and estimates.** Every Gb/s figure. That a tunnel reserves the narrowest link that carries its picture (a host may reserve more). `leftForDataGbps`, which is 40 less the reservations and so an upper bound: Thunderbolt's own framing and any minimum it keeps for USB are not counted. The reading of why Optimized is needed (if the first picture took the widest link, 25.92, a second 17.28 would not fit in 40) is the twin's and is stated only as consistent with Dell's note.

**Illustrative.** The USB drive and its 10 Gb/s; the busy network port; the rule that the network is served before the USB copy; every duration.

**Unpublished, and not guessed.** What the Standard setting of Thunderbolt Daisy Chain gives the second monitor. The timings of the two halves in internal MST (the twin keeps the first monitor's reservation unchanged). Whether the chain uses compression. Conversion losses in the supply (the wall figure is "at least"). How the network port reaches the laptop inside the monitor.

**Not opened.** Dell's knowledge-base article 000223924 on this monitor's daisy chain: only a search-result snippet was seen, and nothing in the twin rests on it.

## Where DCI-237 and this twin differ

| DCI-237 | This twin | Why |
|---|---|---|
| Streams by CVT-RB2: 19.32 Gb/s at 10 bits, 15.46 at 8, 9.38 at 60 Hz 10-bit | 19.98, 15.99, 9.59 | Dell's guide prints the pixel clocks. The spec's figures are pinned in a test beside these. |
| "120 Hz and 10-bit needs about 19.3 Gb/s, two need about 38.6" of 40 | The trace runs at 8 bits; two 10-bit pictures are a table row that does not fit | The guide lists 8 bits on every row. At 10 bits each picture is 19.98 Gb/s and needs a 25.92 connection; two are 51.84. |
| Two tunnels leave "about 1.4 Gb/s" | 5.44 Gb/s at 8 bits | Follows from the row above. |
| The USB-A count (5, 4 and 3) "could not be settled" | 5 | The page's three listings are 5, 4 + 1 and 3 + 1 + 1; the guide says four at the rear and one at the bottom. |
| Template `DellUltraSharp52` | Scaffolded from `DellUltraSharp326K` (the `/api/link` family) | Same pass, same structure; the brief named that family as the template. |
| Phases `off, one, hub, chain, split, charge` | `standby, one, hub, chain, squeeze, split, charge, usbc_host` | The squeeze is its own step so the signature beat has a trace step making the same claim; the USB-C laptop is the row of Dell's table that decides the model. |
| `streamsGbps` per panel | `panelAGbps`, `panelBGbps`, `streamsGbps` (their sum), and the reservations beside them | Flat fields for the charts. |
| "Power-delivery rules when daisy-chained" | Not in the guide; the twin shows 90 W and the 250 W maximum only | Nothing published to transcribe. |

## Mounting

`backend/app/mount.py` points at `twinkit.mount.RECORDS["U3425WE"]`: Dell's page prints pounds (17.15 lb without the stand, 23.83 lb with it), converted to 7.78 kg and 10.81 kg; VESA 100 x 100. The guide prints 7.78 kg.

## Related twins

`DellUltraSharp52` (a monitor as the desk's hub, with internal MST and KVM) and `DellThunderboltDock` (a Thunderbolt link shared between screens and USB) make neighbouring arguments. Neither links here yet.

## Tests

```bash
cd backend && .venv/bin/python -m pytest -q
cd frontend && npm test && npm run build
scripts/smoke.sh DellUltraSharp34
```
