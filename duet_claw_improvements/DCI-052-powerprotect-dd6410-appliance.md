# DCI-052 PowerProtect Data Domain DD6410 in PhysicsDataDomain: the licence fills before the disks do

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-05

## Summary

Add Dell's mid-range disk backup appliance, the PowerProtect Data Domain
DD6410, as a fourth appliance in `PhysicsDataDomain`, and with it the one
thing the twin's three appliances cannot show: capacity that is sold as a
licence in 4 TBu steps on top of disks installed in fixed tiers. Today the
twin's store is "full" at one number per appliance. On the DD6410 the store
is full at the licensed capacity, the installed disks set the ceiling the
licence can be raised to without a site visit, and above that a shelf has to
be bought and racked. Two scenarios follow: a licence bump that buys weeks
instantly, and a growth curve that hits the installed-disk ceiling, where
the fix takes a delivery.

## Motivation

- Neither branch models the DD6410. It appears only as a caption in two
  image-research rows in `RESEARCH_ASSETS.md`. `PhysicsDataDomain` has
  `dd3410`, `dd9910` and `dd-all-flash` (DD9910F); `DellPowerProtect`
  narrates the DD9910F.
- Licensed-versus-installed capacity is how this product is bought, and it
  changes what "the store is full" means for an operator: a key versus a
  purchase order.
- It gives DCI-053 a concrete appliance with a published drive count and a
  published memory configuration.

## Dell sources (checked 2026-12-05)

Read through a page reader on 2026-12-05; the stored copies were dated
2026-11-29 and 2026-12-01.

- Product page, dell.com/en-us/shop/ipovw/power-protect-dd6410 ("Last
  Refreshed on: 11/26/2026"): usable capacity "12 TB - 256 TB", "Up to
  768 TB" with Cloud Tier, logical "Up to 19.2 PB", "2U", power for
  "4 SSDs 20 HDDs; 800 VA", "760 Watts", "Contact Sales" (no list price).
- Dell InfoHub article "Dell PowerProtect Data Domain DD6410":
  "12 to 256TBu with Active Tier and up to 512 TBu with Cloud Tier", "a
  cost-effective appliance targeted towards small and mid-size enterprises".
- White paper H04492.1 (March 2026), linked from the product page as the
  DD6410 document: base model 2U, minimum 12 TBu, "increased by increments
  of 4 TBu with a license", up to four ES120 external shelves of twelve
  8 TB HDDs; Table 3 configurations 10×8 TB (80 TB raw, 40 TBu), 20×8 TB
  (160 TB, 80 TBu), then +1 to +4 shelves at 120, 160, 200 and 256 TBu;
  256 GB DDR5 as "the only supported memory configuration"; two 1400 W
  PSUs, 1+1; "doesn't support HA and Controller Upgrades"; "75:1"
  reduction from Dell testing, December 2025.
- Data Domain family datasheet (©2025): DD6410 usable "12 TB – 256 TB",
  logical "Up to 16.6 PB", cloud tier "Up to 768 TB", logical based on
  "up to 65x deduplication".

The sources disagree in three places, and the twin must show the
disagreement, not pick a side:

| Figure | Values | Where |
|---|---|---|
| Logical capacity | 19.2 PB / 16.6 PB | product page / datasheet |
| Cloud Tier maximum | 768 TB / 512 TBu | page and datasheet / white paper and InfoHub |
| Reduction basis | 75:1 / 65x | white paper / datasheet |

19.2 PB ÷ 256 TB = 75, and 16.6 PB ÷ 256 TB ≈ 65, so the two logical
figures are the same capacity at the two reduction claims. That arithmetic
goes in the source note. No throughput figure for the DD6410 is published
on any of these pages (only "2.4 times faster backups" than the DD6400), so
its base ingest stays an estimate, labelled as one.

## Current state

All paths on `add-ai-factory-twins`.

- `PhysicsDataDomain/backend/app/constants.py`: `APPLIANCES` dict of
  `Appliance(id, name, usable_tb, index_ram_gb, base_ingest_gbps, blurb,
  source, estimated)`; `SPEC_SHEET` points at the family spec sheet.
- `PhysicsDataDomain/backend/app/engine.py`: `capacity_used =
  100 * physical / appliance.usable_tb`; "Store full" fires at 100 %.
- `PhysicsDataDomain/backend/app/models.py`: `Scenario.appliance` is a
  string key; events are `set-change-rate`, `set-entropy`,
  `enable/disable-host-encryption`, `ransomware-start/stop`.
- `PhysicsDataDomain/frontend/src/components/DatasetPanel.tsx` holds the
  appliance picker.

## Proposed design

### Data

Extend `Appliance` with optional fields (absent on the existing three, so
they behave exactly as now):

```python
class CapacityTier(CamelModel):
    label: str          # "20×8 TB + 1 ES120"
    raw_tb: float
    active_tbu: float   # the most a licence can unlock on this hardware

class Appliance(CamelModel):
    ...
    licence_step_tbu: float | None = None      # 4.0 for the DD6410
    min_licence_tbu: float | None = None       # 12.0
    tiers: list[CapacityTier] | None = None    # Table 3, six rows
```

`Scenario` gains `licensed_tbu: float | None` and `installed_tier: int |
None`, validated: licensed is a multiple of the step, at least the minimum,
and at most the installed tier's `active_tbu`.

### Engine

- `usable_tb` for capacity arithmetic becomes `licensed_tbu` when present.
- New events: `add-licence` (value TBu, rounded up to the step; refused with
  a log line if it would pass the installed tier's ceiling) and
  `add-shelf` (moves to the next tier after a lead time in days set by the
  event's value; the ceiling rises on arrival, the licence does not).
- New `SimState` fields: `licensed_tbu`, `installed_ceiling_tbu`,
  `ceiling_used_pct`.
- A planning line in the log when projected growth reaches the installed
  ceiling sooner than a stated shelf lead time: "The licence can be raised
  to X TBu today; past that, a shelf must arrive by day N."

### Presets

1. "Licence bump": 40 TBu tier licensed at 24 TBu, store warning on day ~25,
   `add-licence 16` on day 26, the capacity curve's denominator steps up.
2. "Ceiling": 80 TBu tier fully licensed, growth that reaches it on day ~70,
   `add-shelf` with a 21-day lead time placed too late, and the store-full
   day that results.

### UI

In `DatasetPanel`, when the appliance has tiers: an installed-tier picker
and a licence slider snapping to 4 TBu. In `CapacityChart`, two horizontal
lines (licensed, installed ceiling) instead of one.

## Implementation steps

1. Add `CapacityTier`, the optional `Appliance` fields and the `dd6410`
   entry with the source note above (all three disagreements spelled out).
   `index_ram_gb` and `base_ingest_gbps` are estimates; the 256 GB total
   RAM is cited separately and must not be used as the index RAM figure.
2. Add the scenario fields, validation and the two events.
3. Add the three `SimState` fields; mirror them in `types.ts`.
4. Tests: licence never exceeds the ceiling; `add-licence` past the ceiling
   is refused and logged; the existing three appliances' traces are byte
   identical to before (no tiers, no change); store-full fires at the
   licence, not the raw TB.
5. The two presets, and a lab question in `labs.py` if the twin's lab format
   takes one without new machinery.
6. UI picker, slider and the two chart lines.

## Acceptance criteria

- The DD6410 entry's source cites the product page, the InfoHub article,
  the white paper and the datasheet, and states the three disagreements.
- Every DD6410 number in the twin is either one of the printed figures above
  or marked `estimated=True`.
- Both presets reproduce their stated story in tests.
- Existing appliance traces unchanged (pinned by a digest test).

## Effort estimate with reasoning

M (4 to 6 hours). It extends one twin's data and engine with two events and
three fields; the sources are already gathered. Not L because no new
frontend app, anatomy or tour is needed.

## Risks

- Table 3 gives 256 TBu at the four-shelf tier while the raw-to-usable
  ratio of the lower tiers would predict more. The twin uses the table as
  printed and does not derive usable from raw.
- The product page's minimum of 12 TBu is below the smallest hardware
  tier's 40 TBu active tier; the design reads that as "the smallest licence
  on the smallest hardware", which the white paper's licence wording
  supports. If Dell's documents say otherwise, change the preset, not the
  figures.
- Prices are "Contact Sales"; the twin shows no cost.

## Status history

- 2026-12-05: Proposed. DD6410 confirmed on dell.com the same day;
  not modeled on `main` or `add-ai-factory-twins` (head `bf67a14`).
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `PhysicsDataDomain/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Ingest ceiling is an estimate. Datasheet not opened (403).
