# DellProTower

A digital twin of the Dell Pro Tower (QCT1250), Dell's mainstream business tower. It is sold with a 180 W Bronze or a 360 W Platinum internal supply and the same 65 W processors either way. The twin takes an order (processor, graphics card, supply), adds up its DC load from parts, lets the supply accept or refuse it, and shows wall watts and the heat left in the supply at each stage of use, beside the same figures for the supply that was not ordered.

The one idea: the supply is the option that decides the rest. It decides which card the box can carry, and how much of the wall's power stays in the supply as heat.

Built for DCI-257 on 2026-12-19, scaffolded from `DellProMaxSlim`.

## Start it

```bash
scripts/dev.sh DellProTower        # backend :8171, frontend :5344
```

- `GET /api/build?cpu=&card=&supply=` is the trace. The default order is `i5-14500`, `rx-7400`, `180`. An unknown part is a 422.
- An accepted order runs `pick → supply → post → idle → office → full`. A refused one stops at `pick → supply → refused`.
- In the UI the order is in the hash: `#card=rtx-5060` (refused on 180 W), `#card=rtx-5060&supply=360`.
- Tour signature step: `the-supply-picks-the-card`, pinned to the trace's `supply` step, which carries the same label.

## Invariants (all in `backend/tests`)

- The ledger closes on every step of every order: processor + card + board + memory + drive = `dcWatts`, exactly, in tenths of a watt.
- `dcWatts + headroomWatts = psuRatingWatts`, and `wallWatts − dcWatts = supplyHeatWatts`, on every step.
- `overBudgetWatts` is 0 on every step of every order. The model refuses any other value.
- An order is accepted exactly when processor + card + 35 W is no more than the supply's rating. A refused order powers nothing on: every draw is 0 W.
- A buildable order's last step draws exactly the planned sum.
- Wall watts are above DC watts whenever anything is drawing.
- At the same DC load the 360 W Platinum supply keeps less heat than the 180 W Bronze one, at every load from 1 to 180 W.
- Each supply's curve is its 80 PLUS grade's certified row at 115 V (`twinkit/eightyplus.py`); nothing typed here.
- Every wattage carries a tag (`dell`, `maker`, `estimate`); no card wattage is tagged `dell`.
- The map's regions stay inside the map and do not overlap with either supply fitted; the supply's block is twice as wide for 360 W as for 180 W; the three slots are in order with the card over the x16.

## Where each number comes from

### Sourced from Dell, read 2026-12-19

| Figure | Where |
|---|---|
| Model QCT1250; 324.30 × 154.00 × 293.00 mm; 5.44 to 6.78 kg; C13 cord, 125 V, 13 A | dell.com US product page |
| Processors offered; the Core Ultra parts marked 65W | dell.com US configurator |
| Graphics options: Radeon RX 6300 2 GB, RTX A400 4 GB, Radeon RX 7400 8 GB, integrated | dell.com US configurator |
| Base options "with 180W PSU" and "with 360W PSU" | dell.com US configurator |
| 2 full-height Gen3 PCIe x1, 1 full-height Gen3 PCIe x16, 1 M.2 2230/2280, 1 SATA HDD slot, 1 SATA ODD slot | dell.com UK product page |
| 180 W Bronze and 360 W Platinum; 14.6 L; 64 GB in 2 slots; 65 W processors (60 W for the Core i3-14100) | Dell's Pro Tower brochure (Intel), v1 January 2025, on a reseller's mirror |

Dell's own copy of the brochure returned 403 on 2026-12-19 and was not re-read. Two things follow.

- The GeForce RTX 5060 is in the twin because the catalog item (DCI-257) read it in the brochure on 2026-12-13. It was not on the US configurator on 2026-12-19, and the January 2025 edition on the mirror lists only the Radeon RX 6300 for the Tower. The UI says so wherever the card appears, and no use case sells it.
- The mirror's copy carries an "NDA Required" line on its cover. It is a reseller's public page; whether to keep citing it is the owner's call.

### Makers' figures, read 2026-12-19

| Card | Board power | Source |
|---|---|---|
| NVIDIA RTX A400 | 50 W maximum power | nvidia.com |
| AMD Radeon RX 7400 | 55 W typical board power | amd.com |
| NVIDIA GeForce RTX 5060 | 145 W total graphics power, one PCIe 8-pin | nvidia.com |

The makers also print a supply recommendation: 450 W for the RX 7400 (AMD), 550 W of system power for the RTX 5060 (NVIDIA). Dell's configurator lists the RX 7400 for a tower whose supplies are 180 and 360 W. Whether it lets the card be ordered with the 180 W supply was not confirmed: its option list was read, but selecting a card in an automated browser had no effect. The catalog says to ask.

The 80 PLUS minimums (Bronze 82 / 85 / 82 %, Platinum 90 / 92 / 89 % at 20 / 50 / 100 % load, 115 V) come from `twinkit/eightyplus.py`, which names the page it read.

### Estimates (labelled in the code and the UI)

- Radeon RX 6300: 32 W. AMD has no page for this OEM card, and no other page read gives a figure.
- Everything that is neither processor nor card: 35 W at full load (board, ports and fans 25 W, two DIMMs 6 W, M.2 SSD 4 W).
- The share of each part's power that the post, idle and office steps draw (`engine.SHARES`), and the clock.
- Supply efficiency below 20 % load, where 80 PLUS certifies nothing: 70 % and 78 % at 5 % and 10 % load for Bronze, 80 % and 86 % for Platinum. Idle sits in that region on both supplies.
- Above 20 % the curve is the grade's minimum with straight lines between the certified points. A real supply may beat it.
- The processor is held at its base power.

### Not published by Dell, and not modelled

- Dell's rule for which card needs which supply. The twin's rule is the plain sum, so the default order (RX 7400 on 180 W) is the twin's verdict and not a pairing Dell has confirmed.
- The processor's turbo limits (PL2, Tau) in this chassis. An i7-14700 at Intel's default turbo power would draw far more than 65 W for a short time; the twin does not show that.
- Whether either supply ships with a PCIe power cable.
- Any efficiency curve for either supply.
- Per-rail current limits.

## The spec's numbers, checked

| Spec | Twin | Why |
|---|---|---|
| 180 W supply leaves "about 80 W" for a card | 80 W | 180 − 65 − 35 |
| RTX 5060 refused on 180 W, built on 360 W | 245 W: refused by 65 W; 115 W of headroom on 360 W | same sum |
| 100 W DC is "about 118 W" at the wall on Bronze | 118.1 W | 100 W is 55.6 % of 180 W; the row gives 84.67 % |
| 100 W DC is "about 109 W" on Platinum | 110.5 W | 109 is 100 / 0.92, the 50 % point. 100 W is 27.8 % of a 360 W supply, where the row gives 90.52 % |
| Four cards for the Tower | Three on Dell's US configurator today, plus the RTX 5060 as a labelled what-if | see above |

`backend/tests/test_budget.py::test_wall_watts_at_100_w_dc` pins both the spec's figure and the real one.

The heat gap between the two supplies is not the grade alone. At 155 W it is 17.8 W: a Bronze supply rated 360 W would keep 28.9 W, so 14.6 W is the grade and 3.2 W is the larger rating. At 100 W a larger Bronze supply would keep more heat than the small one (20.8 against 18.1 W), and the grade more than makes up for it. `test_the_gap_is_mostly_the_grade` pins both.

## Default order, pinned

i5-14500 + Radeon RX 7400 on 180 W Bronze: 155 W planned, 25 W of headroom. At full load 187.1 W from the wall and 32.1 W of heat in the supply; the 360 W Platinum supply would take 169.3 W and keep 14.3 W. At idle (26.1 W DC) the two are 1.1 W apart.

## Tests

```bash
cd DellProTower/backend && .venv/bin/python -m pytest -q
cd DellProTower/frontend && npm test && npm run build
scripts/smoke.sh DellProTower
```

## Cross-references other twins could gain

- `DellPro5Micro`: the external-adapter counterpart (a brick outside the box against a supply inside it).
- `DellProMaxTowerT2` and `DellAlienwareAurora`: the same sum on larger supplies.
- `DellProMaxSlim`: the same 360 W Platinum rating with per-rail limits published.
