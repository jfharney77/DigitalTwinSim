# DCI-302 Dell Chromebook 14 (CC14260) twin: a 6 W N150 and a 45 Wh pack that ends a seven-hour school day at about 38 % new and 22 % at 80 % health, and a 30-unit charging cart on one 15 A circuit that can ExpressCharge the whole class at once (about 1.26 kW of 1.44 kW) but must stagger Boost (about 1.66 kW; 26 units at most) (estimates)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-14

## Summary

The repo models laptops one at a time, for one owner. A school buys them by
the classroom, charges them in a cart, and keeps them three or more years.
The Dell Chromebook 14 (model CC14260) is the product for that: Dell sells it
for "students and educators" with a 6 W Intel N150, a 45 Wh pack, a 65 W
USB-C adapter and an optional "Long lifecycle battery".

The twin answers two questions a school's IT lead actually asks:

1. **Does a pack last the school day, now and in year three?** A day is a
   list of segments (hours at watts). With the estimated day below, the pack
   uses about 27.9 Wh, 62 % of 45 Wh: 38 % left new, 31 % at 90 % health,
   22 % at 80 % health.
2. **How many can the cart charge at once?** Each laptop's wall draw is set
   by the charge mode (Dell's ExpressCharge and Boost figures, as the
   Alienware twin cites them) and the cart's circuit has a continuous
   limit. At 120 V and 15 A the 80 % continuous rule leaves 1,440 W:
   ExpressCharge on 30 units draws about 1,263 W (fits), Boost about
   1,658 W (does not; 26 units at most), so a cart that offers Boost must
   charge in banks.

| Day segment (estimates) | Hours | W | Wh |
|---|---|---|---|
| Browsing and documents | 2.0 | 5.5 | 11.0 |
| Video call | 1.0 | 8.0 | 8.0 |
| Reading, screen on | 2.0 | 4.0 | 8.0 |
| Lid closed, sleep | 3.0 | 0.3 | 0.9 |
| **Total** | 8.0 | | **27.9** |

| Pack health | Usable Wh | Left at the end of the day |
|---|---|---|
| 100 % | 45.0 | 17.1 Wh, 38 % |
| 90 % | 40.5 | 12.6 Wh, 31 % |
| 80 % | 36.0 | 8.1 Wh, 22 % |

| Charge mode | Into the pack | At the wall (0.95 charge, 0.90 adapter) | 30 units | Units under 1,440 W |
|---|---|---|---|---|
| ExpressCharge, 80 % in about an hour | 36.0 W | 42.1 W | 1,263 W | 34 |
| ExpressCharge Boost, 35 % in about 20 min | 47.2 W | 55.3 W | 1,658 W | 26 |

Every watt in the two tables except the pack and adapter ratings is an
estimate and is labelled so in the twin.

## Motivation

- A new segment: no twin or catalog item models education devices, and no
  Chromebook appears on either branch (searched this run).
- It teaches two things the single-owner twins cannot: a fleet's shared
  circuit, and the day a pack stops lasting the day.
- It reuses the suite's own pieces: PhysicsClient's aging profile (DCI-063)
  for health in year three, and DCI-305's shared charge model for the cart.

## Current state

Nothing models this product. Related code on `add-ai-factory-twins`
(`5f368ec`):

- `PhysicsClient/backend/app/models.py`: `AgingProfile`, `AgingResult`
  (the module `app/aging.py` that `main.py` imports is missing from
  `15ddf9c5`, see DCI-234).
- `DellAlienware/backend/app/usecases.py`: Dell's ExpressCharge ("about 80 %
  in an hour with the computer off") and Boost ("0 to 35 % in roughly 20
  minutes") figures, cited to Dell KB 000123069.
- `DellThinClient/` and `DellPro5Micro/`: small single-device twins to
  scaffold from.

## Dell's facts (to be re-read live)

From dell.com's US product page for the Dell Chromebook 14
(https://www.dell.com/en-us/shop/dell-laptops/dell-chromebook-14-laptop/spd/chromebook-cc14260-laptop,
stored copy of 2026-12-02, read 2026-12-14):

- Model CC14260, "Dell Price $570.00" for the build shown.
- "Intel Processor N150 (6MB cache, 4 cores, 4 threads, up to 3.60Ghz,
  6W)". The page's heading also says "up to .8 GHz", which conflicts; the
  twin quotes the spec line and notes the conflict.
- "4GB LPDDR5, up to 6400 MT/s, Integrated" (8 GB for +$100); "64GB eMMC"
  (128 GB UFS for +$190).
- 14-inch FHD+ (1920 x 1200) TN non-touch; a 400-nit touch panel for +$40.
- "3-cell, 45 Wh, ExpressCharge Capable, ExpressCharge Boost Capable"; a
  "Long lifecycle battery, 3-year limited hardware warranty" for +$20.
- "65W USB-C AC Adapter"; two USB 3.2 Gen 1 Type-C ports with DisplayPort
  Alt Mode and Power Delivery.
- "Starting weight: 3.79 lbs (1.72 kg)"; 336 x 236 x 23.55 mm.
- The page lists no battery-life hours and no drop or spill rating, so the
  twin claims none.

## Proposed design

New twin `DellChromebook14/`, scaffolded from `DellThinClient` with
`scripts/new_twin.py`.

### Data model

```python
class DaySegment(CamelModel):
    label: str
    hours: float = Field(ge=0, le=24)
    watts: float = Field(ge=0)
    estimated: bool = True

class Cart(CamelModel):
    units: int = Field(30, ge=1, le=60)
    volts: float = 120
    breaker_a: float = 15
    continuous_fraction: float = 0.8   # the 80 % continuous rule
    mode: Literal["standard", "express", "boost"] = "express"
    bank_size: int | None = None        # None: all at once

class ClassroomState(CamelModel):     # one step of a school day, 15 min
    t_h: float
    segment: str
    pack_pct: float
    pack_wh: float
    plugged: bool
    cart_wall_w: float
    cart_limit_w: float
    units_charging: int
```

### Engine

`simulate(day, health_pct, cart)` runs one day in 15-minute steps: the pack
discharges through the day segments, then the cart charges every unit from
its end-of-day level, in banks if `bank_size` is set. Charge power per unit
comes from DCI-305's `twinkit/charge.py` if it has landed (pack-relative
rates), else from a local copy of the same two Dell points with a CV taper
above 80 %. Identity, tested every step: wall watts × 0.90 × 0.95 equals the
watts entering the packs.

Year three: `health_pct` is an input (default 100); a scenario "Year three"
uses 80 %, and, once PhysicsClient's aging module exists, a lab reads the
health from a school-year `AgingProfile` (180 days, two cycles a day).

## Implementation steps

1. Re-read the dell.com page live: price, the N150 line, the 45 Wh and
   65 W lines, and the Long lifecycle battery's terms. Look for the
   CC14260 owner's manual for the adapter and charge-mode notes.
2. Scaffold the twin; write `engine.py` with the day table and the cart
   table pinned (27.9 Wh; 38 / 31 / 22 %; 1,263 W and 1,658 W; 34 and 26
   units).
3. Anatomy: the laptop's power path (adapter, PD port, charger, pack,
   SoC, display), plus a cart map (circuit, 30 slots in banks).
4. Three scenarios: "A school day", "Year three" and "Boost the whole
   cart".
5. Tour, catalog page and glossary entries (TN panel, eMMC, ExpressCharge).

## Acceptance criteria

- The two tables reproduce to the stated precision from the engine.
- No figure is shown as Dell's unless it is on Dell's page; every
  estimate is marked.
- With `mode="boost"` and 30 units at once, the trace flags the circuit as
  over its continuous limit; with `bank_size=15` it never is.

## Effort estimate

L (about 1.5 days): a new twin from a template with a small engine, two
maps, three scenarios and tests. More if PhysicsClient's aging module has to
be landed first.

## Risks

- The day's watts are estimates for an N150-class machine; the twin labels
  them and lets the reader change them.
- Real carts often sequence charging themselves; the twin's point is the
  arithmetic, not any cart vendor's product.
- The 80 % continuous rule is the US National Electrical Code's; other
  countries differ, so the circuit is an input.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-first batch). Product facts read
  on dell.com's US page (stored copy of 2026-12-02); charge-mode figures as
  the Alienware twin cites them; tables from a scratch script with the
  estimates listed above.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
