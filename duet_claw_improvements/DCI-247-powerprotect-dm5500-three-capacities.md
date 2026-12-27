# DCI-247 PowerProtect Data Manager Appliance DM5500 twin: one 2U box holds the backup software and its storage, and has three capacities that differ (drives fitted, raw terabytes, licensed terabytes), where licensing rises in 12 TB steps, the 25th terabyte needs a second metadata cache SSD, and the last step to 256 TB is 16 TB

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-12

## Summary

The repo models PowerProtect Data Domain (`DellPowerProtect/`,
`PhysicsDataDomain/`) and the PowerProtect One control plane
(`DellPowerProtectOne/`), but not Dell's integrated appliance, where the
Data Manager software and its protection storage ship in one 2U server.
The DM5500's lesson is about capacity: a reader who hears "96 TB" should
learn that the box fitted for it holds 18 customer drives of 12 TB
(216 TB raw), that licences rise in 12 TB steps up to what is fitted,
and that a cache SSD must be added before the 25th terabyte.

## What Dell publishes (read 2026-12-12)

From Dell's DM5500 documentation on dell.com/support: the 5.15.0.0
Installation Guide, page "DM5500 storage capacity", and the 5.15.0.0
Release Notes, page "Product description". Dell's InfoHub article on the
appliance was found but not used for figures.

- **Form:** "simple and modern data protection and storage starting
  within a 2U integrated appliance"; "All copies are stored on the
  PowerProtect Data Manager Appliance's integrated protection storage";
  storage and appliance management "in the same HTML5-based UI as Policy
  and Asset Management".
- **Capacity:** "The system can be expanded up to 96TB in-place or up to
  256TB with the addition of storage shelves." A native Cloud Tier can
  hold up to twice the licensed Active Tier capacity.
- **24 TB build (14 drives):** slots 0 to 1, 1.92 TB SAS SSD, system
  boot; slot 2, 1.92 TB SSD, cache for protection storage metadata;
  slot 3, filler, "Requires a 3.84 TB cache SSD if capacity goes above
  24 TB"; slots 4 to 5, 12 TB HDD, internal storage; slots 6 to 13,
  12 TB HDD, customer storage; slots 14 to 23, fillers for 12 TB drives.
- **96 TB build (24 drives):** as above with slot 3 a 3.84 TB metadata
  cache SSD and slots 6 to 23 eighteen 12 TB HDDs for customer storage.
- **Expansion:** one, two or three enclosures can be added to a fully
  populated 96 TB server; each ships fully populated and is licensed in
  12 TB increments. Maximum usable and licensable steps: one enclosure
  144 TB (108, 120, 132, 144); two 192 TB (156, 168, 180, 192); three
  256 TB (204, 216, 228, 240, 256).

Not published on the pages read: the RAID layout, how 216 TB of raw
customer drives become 96 TB usable, the drive count per enclosure,
whether enclosures add cache SSDs, and power and cooling. The twin must
say these are not shown rather than fill them in.

## The arithmetic the twin would show

| Build | Customer HDDs | Raw customer TB | Usable (licensable max) TB | Usable ÷ raw |
|---|---|---|---|---|
| 24 TB server | 8 | 96 | 24 | 0.25 |
| 96 TB server | 18 | 216 | 96 | 0.44 |

- The 24 TB build's 0.25 is a licence limit, not a layout: the same
  eight drives could hold more, and Dell's own words are "up to a
  maximum of 24 TB usable".
- Metadata cache per usable TB: 1.92 TB for 24 TB is 80 GB per TB;
  1.92 + 3.84 = 5.76 TB for 96 TB is 60 GB per TB. Whether the cache
  grows with enclosures is unpublished here.
- Enclosure steps: +48, +48, then +64 TB. The third enclosure's last
  licence step is 16 TB (240 to 256), unlike every other step. The twin
  shows this as Dell's table and does not explain it.

## Motivation

- It is a real Dell product in the current catalog that neither branch
  models, and it sits exactly between two twins the repo has (software
  control plane and protection storage), as one box.
- Three capacities (fitted, raw, licensed) that differ is a durable
  lesson for anyone buying storage, and the DM5500 makes it concrete
  with a published slot map.
- The cache-before-capacity rule is a physical constraint (metadata must
  fit fast storage) that the dedupe twin (`PhysicsDataDomain`, DCI-053)
  already explains from first principles; this twin can link to it.

## Current state

- No `DellPowerProtectDM5500/` directory on `main` or
  `add-ai-factory-twins` (`5f368ec`); no file on either branch mentions
  DM5500.
- Related twins: `DellPowerProtect/` (Data Domain and Cyber Recovery
  across two sites), `DellPowerProtectOne/` (one control plane),
  `PhysicsDataDomain/` (DD6410 and the fingerprint index, DCI-052 and
  DCI-053).

## Proposed design

- **Scaffold:** `scripts/new_twin.py DellPowerProtectDM5500 --template
  DellPowerProtectOne`, the house layout (pure engine, anatomy as data,
  catalog, use cases, tour, golden).
- **Anatomy:** a 24-slot front view drawn from Dell's slot table, with
  slot roles as region kinds (`boot`, `cache`, `internal`, `customer`,
  `filler`), plus an enclosure region drawn only when fitted.
- **Trace (`capacity` story):** rack → first boot of the integrated
  stack → licence 24 TB on the 14-drive build → backups fill the licence
  → slot 3 cache SSD fitted → drives in slots 14 to 23 → licence rises
  36 … 96 TB → enclosure 1 → 144 TB → … → 256 TB.
- **Hero counters, both meant to be 0:** `licensedAboveFittedTb` (the
  licence never exceeds what Dell's table allows for the fitted
  hardware) and `capacityAboveCacheTb` (usable capacity never passes
  24 TB while slot 3 is a filler). Each with a negative test that makes
  it positive.
- **Catalog:** the two server builds and three enclosure counts, each
  row with the source page and the date read.

## Implementation steps

1. Re-read the two Dell pages and record them in `sources.json` with
   `howRead` and date; look for the enclosure's drive count and any
   cache rule for enclosures in the same Installation Guide.
2. Scaffold the twin; write `anatomy.py` from the slot table with a
   geometry test (24 slots, roles as published).
3. Write `capacity.py` (pure): the licence-step table, the fitted-to-
   allowed rule and the cache rule, with the table pinned to Dell's rows.
4. Write the engine trace and the two counters with their tests and a
   golden.
5. Frontend: `ChassisView` with slot roles and a three-bar capacity
   strip (fitted raw, allowed, licensed); tour with the signature beat
   "the 25th terabyte needs a cache drive first".
6. Register in `components.json` and the port map; cross-link from
   `DellPowerProtectOne` and `PhysicsDataDomain`.

## Acceptance criteria

- Every number in the trace, catalog and copy is from the two Dell
  pages or is arithmetic on them, and says which.
- The two counters are 0 on every step and positive in their negative
  tests.
- The copy says the RAID layout and the raw-to-usable reason are not
  published on the pages read.
- The twin runs from a fresh clone (every import tracked, per DCI-234).

## Effort estimate with reasoning

L (about 1 to 2 days): a full new twin from a template, with a small
pure model and a published slot map to transcribe. The source reading
is short; most of the time is the anatomy, trace, tour and tests every
twin needs.

## Risks

- Dell may change licence steps or drive sizes between releases; pin
  the release (5.15.0.0) in the sources and the copy.
- Without the RAID layout the raw-to-usable gap invites a guess; the
  design keeps it as a stated unknown.
- Overlap with `DellPowerProtectOne`: keep this twin about one box's
  capacity, not about policies.

## Status history

- 2026-12-12: Proposed (12:00 ET slot). Product, slot map, capacities
  and licence steps read on dell.com/support (DM5500 5.15.0.0
  Installation Guide "DM5500 storage capacity" and Release Notes
  "Product description") on 2026-12-12; ratios and per-TB cache are
  this item's own arithmetic.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
