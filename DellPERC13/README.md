# DellPERC13 — an acknowledged write through a power cut

Same architecture as the other twins in this repo, applied to the **Dell PERC
H975i (PERC 13)**: the hardware RAID controller for 17th-generation PowerEdge
servers. Per Dell's guide it is a front controller that mounts on the drive
backplane, with a Broadcom SAS5132W RAID-on-chip, a 16-lane PCIe Gen 5 host
interface, NVMe drives only (16 per controller), RAID 0/1/5/6/10/50/60, an
"integrated RAID cache", and a **supercapacitor** as its energy pack where the
PERC 12 H965i used a battery. The subject is a subsystem, so the anatomy is a
functional block map (the `DellIDRAC/` idiom), not a board layout.

The one idea: **an acknowledged write survives a power cut.** In write-back
mode the controller tells the host "done" when the data is in its cache, before
the drives have it. That is honest only because an energy pack can run the
controller for the seconds it takes to copy the cache to on-board flash, where
it stays with no power until the next start, when it is flushed to the drives.
When the pack cannot cover that save, the controller falls back to
write-through by itself, which is slower and is the honest cost. The hero
counter is `acknowledgedWritesLost`, which exists to be 0.

The trace is computed, not authored. `engine._run` is a small state machine
that applies each step's operations under two rules: no acknowledgement from
cache unless the pack holds a full save's energy with margin, and cache memory
is lost when the controller loses all power. The ledger, in whole writes,
closes on every step:

    writesAcknowledged == writesOnDrives + writesInCache + writesInFlash + acknowledgedWritesLost

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{ControllerView,AnatomyPage,
           CatalogPage,UseCasePage,WriteControls,WriteCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8073 background, frontend :5246
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8073` (override with `API_TARGET`).
  Trace endpoint is `GET /api/write` returning `WriteResponse` (the trace, the
  `energy` budget, and the `policies` contrast table); also `/api/anatomy`,
  `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`, `/api/health`.
  Pages: `/`, `#anatomy`, `#components`, `#usecases`, `#tour`,
  `#tour/<stepId>`, and `#phase=<name>` / `#step=N` deep links.

Phase order: `charge → armed → write → ack → parity → cut → save → dark →
restore → flush → consistent`.

| Step | Phase | What happens | Policy | Pack J | Acked | Drives | Cache | Flash |
|---|---|---|---|---|---|---|---|---|
| 0 | charge | power on, pack empty | write-through | 0 | 0 | 0 | 0 | 0 |
| 1 | charge | a write in write-through, 240 µs | write-through | 115 | 2,048 | 2,048 | 0 | 0 |
| 2 | charge | pack charging (max dwell) | write-through | 365 | 2,048 | 2,048 | 0 | 0 |
| 3 | armed | pack full, write-back allowed | write-back | 800 | 2,048 | 2,048 | 0 | 0 |
| 4 | write | 32,768 writes arrive, pending | write-back | 800 | 2,048 | 2,048 | 0 | 0 |
| 5 | ack | acknowledged from cache, 30 µs | write-back | 800 | 34,816 | 2,048 | 32,768 | 0 |
| 6 | parity | parity, flush begins | write-back | 800 | 34,816 | 14,336 | 20,480 | 0 |
| 7 | cut | server power fails; 384 unacked dropped | off | 800 | 34,816 | 14,336 | 20,480 | 0 |
| 8 | save | cache to flash on the pack, 50% | off | 646 | 34,816 | 14,336 | 20,480 | 0 |
| 9 | save | save complete | off | 493 | 34,816 | 14,336 | 0 | 20,480 |
| 10 | dark | three days unpowered | off | 0 | 34,816 | 14,336 | 0 | 20,480 |
| 11 | restore | power returns, image read back | write-through | 154 | 34,816 | 14,336 | 0 | 20,480 |
| 12 | flush | preserved writes replayed | write-through | 365 | 34,816 | 34,816 | 0 | 0 |
| 13 | consistent | pack recharged | write-back | 800 | 34,816 | 34,816 | 0 | 0 |

Key invariants (enforced in `backend/tests/`):

- **No acknowledged write is ever lost**, and the ledger closes on every step
  in whole writes with no tolerance.
- **The counter can fail.** The same script with no stored energy and the
  controller's rule switched off loses 20,480 acknowledged writes; a pack one
  joule short of the save loses them too (a partial image restores nothing),
  and exactly enough loses none.
- **No acknowledgement from cache unless the pack covers a save**: write-back
  is on exactly when the pack is at or above the threshold (1.25 × the save's
  energy), and with a pack below it the controller never exposes anything.
- **Write-through is the honest cost**: the first batch is acknowledged only
  after the drives have it, at 240 µs against 30 µs.
- **The acknowledged count never falls**, and ends equal to what is on the
  drives. Unacknowledged in-flight writes are dropped and counted apart.
- **The save runs only on stored energy with the host dark**: on those steps
  every lit block is inside the controller, and nothing reaches a drive.
- **Save energy < pack energy**, computed from the trace (307 J spent of 800 J)
  and from the budget for a new and an aged pack.
- **Only a complete image counts**: at 50% the writes are still in cache.
- **Retention needs no energy**: dark for three days, pack at 0 J, flash intact.
- **The flash image is kept until the drives have the data**, and the
  controller is back in write-through until the pack recharges.
- **Charging the pack is the unique longest stage** (`cycleCost` 6). Chosen
  over restore-and-flush because it is the precondition of the idea: the
  controller declines to make the promise until it can keep it, and the host
  pays for that wait in write-through latency.
- Geometry (`test_anatomy.py`): four zone columns in the order a write travels;
  host, link, chip and backplane on one row; cache, flash and energy pack
  inside the controller and off that row; flash is the cache's immediate
  neighbour and at least as large; server power and iDRAC outside the outline.

Tour: 8 beats, 228 s, signature step `acknowledged-means-kept`, pinned to the
trace step where the save completes.

## When it goes wrong: the controller does not start

The save worked, but the preserved writes are in flash on the controller, not
on the drives. `GET /api/write?scenario=<id>` (ids from `GET /api/scenarios`,
404 otherwise; `#scenario=<id>` in the UI, with `&phase=` or `&step=`) follows
the default trace through `dark` and then:

| Scenario | Steps after `dark` | On drives | Lost |
|---|---|---|---|
| `card-replaced` | `deadcard → replace → import → check` | 14,336 | 20,480 |
| `card-refitted` | `deadcard → restore → flush → consistent` | 34,816 | 0 |

The scripts are in `backend/app/scenarios.py` and run through the same
`engine._run`; the ledger closes on every step. The default response is
unchanged. The consistency check makes parity agree with the data and recovers
nothing.

Sourced (Dell's guide, from the mirror named below): cache is transferred to
flash and stays until the system is started; auto-import of foreign virtual
drives is on by default on PERC 12 and later, including after a controller is
replaced; a consistency check verifies and corrects parity. **Assumed:** the
old card's flash cannot be moved to a replacement, and a card with only a
connection fault keeps its image. The guide, as read, describes no warning or
block on a new card about cache left on the old one, so none is drawn. All
counts and durations are illustrative.

## When the pack stops covering the save

The trace has a new pack (800 J) and an aged one (70% of it) and no clock
between them. `GET /api/pack-life` (`backend/app/pack.py`, drawn under the
build sheet on `#usecases`) puts a calendar there: usable energy of a series
stack at constant power through a converter, capacitance fade and resistance
growth that speed up with temperature and with the voltage the cells are held
at, and a learn cycle that decides each time whether write-back may stay on.
The write trace does not read it; `/api/write` is unchanged.

Years of write-back for the reference pack (two 150 F cells, estimates), with
Dell's 24-hour learn cycle:

| Pack | Fixed 2.7 V | Fixed 2.5 V | Fixed 2.3 V | Just enough, 10% guard |
|---|---|---|---|---|
| 35 °C | 11.33 | 14.15 | 12.64 | 25.51 |
| 40 °C | 6.81 | 8.51 | 7.60 | 15.35 |
| 45 °C | 4.10 | 5.12 | 4.57 | 9.23 |
| 50 °C | 2.47 | 3.08 | 2.75 | 5.55 |

Read it with three cautions, all on the page:

- **Just enough is a what-if.** Dell's guide says the supercapacitor pack's
  learn cycle runs after every cold boot and every 24 hours and that the pack
  then "will charge back up to full capacity". The fixed full-charge column is
  the nearest to that, taking full to mean 2.7 V a cell.
- **The gain depends on the guard.** Above a guard of about 27% just-enough
  lasts no longer than the best fixed voltage (2.44 V, 8.66 years). Held to the
  same 10% guard, the best fixed voltage is 2.51 V and 6.54 years.
- **The gain depends on an estimate.** The reference pack's ageing doubles per
  0.2 V a cell. On figures read by eye from a KYOCERA AVX lifetime chart
  (https://datasheets.kyocera-avx.com/AVX-SCC.pdf, a different maker's cell) it
  doubles per 0.44 V and the cell lasts far longer: the same pack at 40 °C
  keeps write-back 23.75 years at full charge and 29.52 on just enough, and at
  50 °C 9.10 against 11.31. Both tables are served.

**Sourced (Dell's guide, from the mirror named below, energy-pack passages read
2026-12-18):** the 24-hour and cold-boot learn cycle; 5 to 10 minutes typical;
write-back stays on during it; the pack is discharged to gauge it and charged
back to full capacity; a pack under its threshold after a learn cycle puts
virtual drives in write-through, with the action to replace it. **Not in the
guide, so estimated:** capacity, cell count, charge voltage, the threshold's
value, save time, and every ageing constant. **A cell maker's, not Dell's:**
the KYOCERA AVX figures.

Derivation, lemmas, what the model leaves out and what would falsify it:
[`spec_pack_ageing.md`](spec_pack_ageing.md). A second implementation that
shares no code with the backend, `tools/pack_tables.py`, recomputes the tables
by Runge-Kutta and a continuous learn cycle; `backend/tests/test_pack.py`
compares the two.

## Sourced, illustrative, unpublished

**Sourced (Dell's guide unless noted; URLs in the anatomy `sources`):** front
controller only; SAS5132W; 16-lane PCIe Gen 5; NVMe only, Gen 3/4/5, x2 per
drive, 16 per controller; RAID levels; 64 KB strip; "Integrated RAID cache";
supercapacitor energy pack (H965: battery); write-back as default and its
definition; write-through definition; force write-back and its caution;
write-back used when the pack is present and in good condition; transition to
write-through when the pack is failed, missing or below threshold, and back
again; supercapacitor recharges "within a few minutes" and discharges "within
hours to days"; learn cycle after every cold boot and every 24 h, 5 to 10
minutes, virtual disks stay write-back during it; cache moved to flash on
power loss and stored indefinitely; iDRAC status and alert names; supported
servers. Broadcom: integrated cache needs no on-board DDR; ONFI flash backup;
chip performance claims (labelled Broadcom's). StorageReview: hands-on review,
offload encryption.

**Illustrative (the twin's numbers):** cache size 8 GB, flash 16 GB and
400 MB/s, 15 W while saving, 20.5 s and 307 J per save, pack 800 J new and
70% aged, 1.25× arming margin, 6 W charging, 30 µs and 240 µs
acknowledgement times, all write counts, all timings, three days dark.

**Unpublished / could not confirm:** the H975i's cache size (Dell's table says
only "Integrated RAID cache"; the 8 GB DDR4 figure in listings is the H965's
column); the supercapacitor's capacity, voltage and hold-up time; save
duration; flash size; a launch date (the guide is dated June 2025 and
StorageReview reviewed hardware in September 2025, so it is shipping); how
many controllers a server takes (the guide's procedures mention two); iDRAC
message identifiers.

**The twin's reading, not documented behaviour:** the order of restore and
replay at the next start (Dell says only that the data remains in flash until
power is restored and the system is started); keeping the flash image as the
copy of record until the drives have the data; saving the whole cache image;
treating a partial image as worthless; the pack starting at 0 J on a cold
boot; drawing the pack inside the controller's outline (Dell's sits in a
holder in the server, cabled to the card).

**Source caveat:** Dell's PERC13/PERC12 User's Guide PDF was read from a
third-party mirror because the dell.com copy returned 404 to the fetcher; the
Unified User's Guide topic pages on dell.com were read directly, through a
summarising fetcher, so short quotes should be re-checked before being printed
as full sentences.

**Leads found but not opened (unverified):**
- https://www.dell.com/support/manuals/en-us/perc-h965i-mx/perc12 (official home of the PERC13/PERC12 guide)
- Dell driver pages `driverid=wt7hp` and `driverid=15n54`
- https://www.dell.com/en-sg/shop/dell-perc-h975i-controller-front/apd/403-bdnr/wifi-and-networking (tried 2026-12-18: redirects to the accessories page, "The page you tried cannot be found")
- Unified guide pages `view-energy-pack-properties` and `virtual-disk-policy-is-assumed-as-write-through`
- Reseller listings (expresscomputersystems.com, icd3s.com), the XenServer HCL entry, Wikipedia's Dell PERC article
- Not found at all: a Dell energy-pack white paper, a Dell page with H975i performance figures, iDRAC10 documentation of energy-pack message IDs.

Cross-references: `DellPowerStore/` (mirrored NVRAM, the array-scale version
of this promise), `DellPowerMax/` (vault to flash), `PhysicsME5/` (RAID write
penalty and write-through), `DellPowerEdgeR770/` (the server this lives in),
`DellIDRAC/` (which reports the pack's health), `DellPowerEdgeR6725/` (another
host in Dell's support matrix) and `DellPowerEdgeR570/` (a server the matrix says
the H975i is not supported in). These two are here rather than in
`backend/app/catalog.py`, whose prose `tests/golden.json` pins.

## Photos

The guided tour shows licensed photographs, fetched once through the pipeline in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md) (`images.json` is the manifest, `photos.lock.json` the record). Each caption says what the photo actually shows.

- `perc-4e-dc-bbu`: A Dell PERC 4e/DC from 2004, a distant ancestor of PERC 13 and not the card this twin models. The cache memory sits on the daughterboard across the top, with a battery backup unit to hold it through a power cut; current PERCs save the cache to flash on stored energy instead. Credit: © Raimond Spekking / CC BY-SA 4.0 (via Wikimedia Commons) · CC BY-SA 4.0 · Wikimedia Commons. [Source](https://commons.wikimedia.org/wiki/File:LSI_Logic_01-01037-07-2166.jpg).
