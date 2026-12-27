# DellPowerProtectDM5500

A digital twin of the **Dell PowerProtect Data Manager Appliance DM5500**, a
2U server that holds both the backup software and the storage its backups land
on (catalog item DCI-247).

**The one idea: the 25th terabyte waits for a drive that holds none of it.**
A terabyte has to pass three counts before a backup can use it: the drives
have to be fitted, Dell has to allow it on that hardware, and it has to be
licensed. Above 24 TB the allowance depends on a 3.84 TB cache SSD in slot 3,
which adds no capacity. Fit ten more hard drives without it and the box holds
216 TB of disk and may still use 24.

It sits between three neighbours and repeats none of them. `DellPowerProtect/`
follows backup data across an air gap, `DellPowerProtectOne/` counts consoles
and hand-offs for a policy, and `PhysicsDataDomain/` does the dedupe and index
arithmetic (including why an index needs fast storage). This twin is about one
box's capacity and has no dedupe or cleaning arithmetic of its own.

## Start it

```bash
scripts/dev.sh DellPowerProtectDM5500        # backend :8174, frontend :5347
```

| Page | Hash | What it shows |
|---|---|---|
| Capacity | (none), `#step=N`, `#phase=<name>`, `#scenario=drives-before-cache` | The eleven-step trace on the slot map, the capacity bars, the counters and the size planner |
| Inside the box | `#anatomy` | The map, Dell's figures with their pages, and the open questions |
| Components & options | `#components` | Server builds, cache SSD, enclosures, licences, Cloud Tier |
| Use cases | `#usecases` | Three illustrative build sheets |
| Guided tour | `#tour`, `#tour/<step id>` | Eight narrated beats; signature step `cache-before-the-25th-terabyte` |

API: `GET /api/capacity` (the trace; `?scenario=drives-before-cache`, 404 for
an unknown id), `GET /api/scenarios`, `/api/anatomy`, `/api/catalog`,
`/api/usecases`, `/api/tour`, `/api/levels`, `/api/health`. Every content route
takes `?level=1..5`.

## The trace

`racked` (13 drives, dark) → `stack` (default 12 TB licence, 90 days) →
`licensed` (24 TB) → `fill` → `cache` (the SSD goes into slot 3; no capacity
moves) → `drives` (216 TB fitted, 96 allowed, 24 licensed) → `ladder` (six
licence steps to 96) → `enclosure-1` (144) → `enclosure-2` (192) →
`enclosure-3` (256, last step 16 TB) → `steady`.

The scenario swaps `cache` and `drives`: ten drives sit idle at 24 TB until
the SSD releases 72 TB at once. Every other step is identical.

| Build | Backup drives | Fitted | Allowed | Allowed ÷ fitted | Cache per TB |
|---|---|---|---|---|---|
| Server, 13 drives | 8 × 12 TB | 96 TB | 24 TB | 0.25 | 80 GB |
| Server, 24 drives | 18 × 12 TB | 216 TB | 96 TB | 0.44 | 60 GB |
| + 1 enclosure | + 12 × 8 TB | 312 TB | 144 TB | 0.46 | 40 GB |
| + 2 enclosures | + 24 × 8 TB | 408 TB | 192 TB | 0.47 | 30 GB |
| + 3 enclosures | + 36 × 8 TB | 504 TB | 256 TB | 0.51 | 22.5 GB |

## Invariants (pytest)

- `licensedAboveFittedTb` and `capacityAboveCacheTb` are 0 on every step in
  both orders, and each goes positive in its own negative case.
- Stored ≤ licensed ≤ allowed < fitted on every step, and nothing is ever
  taken out of the box.
- With slot 3 blank the allowance is 24 TB for any number of hard drives; with
  slot 3 filled and no new drives it is still 24.
- The `cache` step of the default trace changes no capacity.
- The generated licence ladder equals Dell's 21 rows typed out in the test:
  twenty steps of 12 TB and one of 16 (256 is not a multiple of 12).
- For every size from 1 to 256 TB the named hardware allows it and the next
  smaller build does not.
- The slot blocks on the map are Dell's slot table: 24 slots, one job each.
- The default trace is unchanged by the scenario; `capacity`, engine, scenarios
  and tour modules are pure (AST-checked).
- The tour's signature step pins the `cache` trace step by label.

## Sourced, illustrative, not published

**Read on 2026-12-19** (`sources.json`):

- Dell's InfoHub paper *PowerProtect Data Manager Appliance: Configuration Best
  Practices*: 24 drives, 20 × 12 TB split 2 internal + 8 base + 10 expansion,
  the two cache SSDs, twelve 8 TB drives an enclosure, usable range 12 to 256
  TB, 12 TB licence steps, the 12 TB default licence for 90 days, Cloud Tier
  2:1, protection pools.
- The DM5500 Installation Guide 5.19 (April 2025), in the copy ManualsLib
  publishes: the slot 3 rule in Dell's words, enclosures only on a full 96 TB
  server, twelve 8 TB drives an enclosure. Its capacity tables did not come
  through in that copy.
- Dell support article 000219227, **only through a search engine's summary**:
  204 TB shown as installed with two enclosures, 192 TB the largest licence.

**Quoted, not re-read:** Dell's 5.15.0.0 Installation Guide page "DM5500
storage capacity", read for DCI-247 on 2026-12-12. Dell's support site refuses
this project's requests. Only it gives the slot number of each job, 144 TB for
one enclosure, the row of 240 then 256, and 1.92 TB boot SSDs.

**Dell's documents disagree** on the boot SSDs: 960 GB (InfoHub) or 1.92 TB
(5.15 guide). Both are shown; neither is capacity.

**This twin's arithmetic:** raw terabytes, ratios, cache per terabyte. That the
cache stays at 5.76 TB with enclosures is an inference: the server's two cache
slots are full and an enclosure's twelve bays all hold hard drives.

**Illustrative, and labelled so in the UI:** how much is stored at each step,
elapsed days, the order a customer grows in, the sites in the use cases.

**Not published on the pages read, and not guessed:** how raw terabytes become
usable ones, why the third enclosure is worth 64 TB and the others 48, what the
appliance does if a licence or drives arrive in the wrong order, customer drive
counts between 8 and 18, the slots' positions on the front panel, power and
cooling. Dell's spec sheet refused this project's request (HTTP 403).

## Layout

- `backend/app/capacity.py` — constants with their sources, the cache rule, the
  ladder and the two counters.
- `backend/app/engine.py` — the trace and the served tables.
- `backend/app/scenarios.py` — the other order of work.
- `backend/app/anatomy.py`, `catalog.py`, `usecases.py`, `tour.py`, `viz.py`.
- `frontend/src/slots.ts` — pure helpers (slot boxes, bars, size planner),
  tested with `npm test`.
- `frontend/src/components/ChassisView.tsx` — the map; `CapacityStrip.tsx` —
  the bars; `LadderCard.tsx` — the size planner.
