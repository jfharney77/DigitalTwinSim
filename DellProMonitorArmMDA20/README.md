# DellProMonitorArmMDA20

A twin of the Dell Pro Dual Monitor Arm, model MDA20: two arms on one post, held to a desk by a C-clamp or through a grommet hole.

The one idea: **the weight range is a spring range.** Dell says each arm takes a monitor of 2.2 to 10 kg. An arm that can be moved by hand and stays where it is left is a balance, and a tension adjustment sets which mass it balances. The trace follows one fitting. A U2724D goes on with the tension wrong and rises. The tension is set to 4.49 kg and the monitor holds from the top of its travel to the bottom. A second monitor goes on the other arm, both are pulled fully forward, a 10 kg monitor is swapped in and sinks until the tension is raised, and a 39-inch monitor is offered and refused on size.

Family: client. Trace endpoint: `GET /api/mount`. Tour signature step: `the-spring-sets-the-range`. Catalog item: DCI-402.

The monitors come from the mount records in `twinkit/mount.py` (DCI-405): each weight without stand, size and VESA pattern was read from that monitor's Dell page. The fit table on the page judges every record against the arm.

## Start it

```bash
scripts/dev.sh DellProMonitorArmMDA20        # backend :8147, frontend :5320
```

## Invariants

Each is a test in `backend/tests/`. The mechanics are in `app/arm.py`, a pure module of closed forms; `app/engine.py` builds the session from it.

- **No monitor drifts on a settled step.** `monitorsDrifting`, the hero counter, is 0 on every step except the two where the tension is left wrong on purpose, and those two drift in opposite directions (one rises, one sinks).
- **Setting the tension is what stops each drift**, and nothing else changes between the drifting step and the next.
- **The mounted ledger closes:** holding + drifting = mounted, on every step.
- **One setting balances at every height.** The spring torque and the weight torque both follow the cosine of the arm's angle, so their difference is zero across the swing when the setting equals the mass. The swing steps reach both ends of travel and hold at both.
- **The balanced mass is linear in the spring anchor's offset**, so Dell's 2.2 to 10 kg is a 4.55 to 1 travel of the anchor.
- **The hold band is where holding stops:** a mismatch inside friction / (g x arm length x cos θ) holds and one just outside drifts. It is tightest with the arm level.
- **The clamp ledger closes:** moment on the clamp = monitors + arms, on every step. Arms swung opposite ways cancel, and the moment scales with reach.
- **Pulling both arms forward doubles the moment and changes no balance.**
- **Every load in the trace is inside Dell's range** and every setting inside the adjustment's.
- **The fit table covers every mount record** and matches `arm.fits`. A missing VESA pattern is "not stated", never a pass. Where Dell's two size limits disagree the row says so and shows both.
- **The 39-inch monitor is refused on size alone**, with weight to spare, and offering it mounts nothing.
- **Every figure says whose it is** (read, quoted or estimate), and every step or tour beat that quotes an estimate or names the spring says it is the twin's.
- The shared trace, tour, leveling and viz invariants (`twinkit.testing`, `twinkit.viz`), a pinned digest of the default trace, and the tour question on the beat before the signature step.

Pinned values: 4.55 to 1; hold band ±0.408 kg with the arm level; swing ±32.1°; two U2724D at full reach 59.2 N·m; two 10 kg monitors at full reach 118.7 N·m and a 1.19 kN couple across the clamp plate.

## What is sourced, what is the twin's, and what is not published

`sources.json` records how each page was read.

**Read from Dell's US product page on 2026-12-17** (`app/arm.py`, `PRODUCT_PAGE`):

- Load per arm 2.2 to 10.0 kg. The page prints the minimum in pounds twice and differently, 4.8 lb in its text and 4.90 lb in its Tech Specs table; both are kept.
- Monitor size. The Tech Specs table says 19 to 27 in. and the text says 19 to 34 in.; both are kept, and a monitor between them is "fits by one limit".
- Mounting pattern 100 x 100 mm; tilt -35° to +80°; pivot 90°; pan 180°; weight 19 lb; up to 10 cables; C-clamp or grommet; $369.99 on that day.

**Quoted from Dell and not re-read** (`KB_ARTICLE`, knowledge article 000153027): height range 266 mm, depth range 548 mm, C-clamp desk thickness up to 53 mm, grommet up to 50.8 mm. The article answered HTTP 403 to every request on 2026-12-17, so these four are taken from the DCI-402 catalog item's reading of it and labelled "quoted, not re-read" wherever they appear. The ±32.1° swing is derived from the 266 mm.

**Monitor weights, sizes and VESA patterns** are Dell's, read from each monitor's US shop page on 2026-12-17 and held in `twinkit/mount.py`. Where the page gives only pounds the kilograms are converted and the row says so.

**The twin's estimates, labelled as estimates in the code and on the page:**

- Upper arm length 0.25 m, joint friction 1 N·m, full reach 0.55 m, moving mass of one arm 2 kg, clamp plate depth 0.10 m.
- The counterbalance itself. It is the standard mechanism for a height-adjustable arm, drawn as an ideal one. No Dell page read for this twin says what is inside the MDA20, and the twin does not say it is Dell's design.
- Every torque, the hold band, the moment on the clamp and the clamp couple, because each uses the estimates above.
- The 30 mm desk, the 7 kg setting the arm arrives with, and every time on the clock are invented for the example.

**Not published on any page read, and not stated by the twin:** the spring type, the arm's segment lengths, the friction of its joints, the clamp's dimensions, and whether a given desk will carry the clamp load. The twin gives the moment and stops there.

**Could not be read:** the knowledge article above and the User's Guide. Dell's product images show no dimensions.

## Deviations from the catalog item

- DCI-402 gives 59.3 N·m for two U2724D at full reach. On its own inputs the sum is 2 x 4.49 x 9.81 x 0.55 + 2 x 2 x 9.81 x 0.275 = 59.243, so the twin says 59.2.
- The trace adds a step the item does not list: both arms at Dell's 10 kg limit, fully forward, which is where 118.7 N·m is reached.
- The U2724D has a mount record and no twin of its own.
