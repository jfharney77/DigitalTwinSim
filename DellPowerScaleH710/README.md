# DellPowerScaleH710

A twin of Dell's two current hard-disk PowerScale platforms, the **H710** (hybrid) and the **A310** (archive). Its one idea: **a tier is the computer in front of the disks, not the disks.** Dell's product pages give the two the same chassis (four nodes, sixty 3.5-inch hard drives, 120 TB to 1.4 PB) and a different node (16 cores and 192 GB against 8 cores and 96 GB). The trace follows one file across a OneFS cluster of three node pools while a SmartPools file pool policy moves it from flash to the H710 pool to the A310 pool and back. Its path never changes. Its read ceiling falls at each move down, and on the A310 pool the binding ceiling is the processor, on the same disks.

Built from spec `duet_claw_improvements/DCI-047`. Vocabulary follows `DellPowerScale` (node pool, OneFS, namespace).

## Start it

```bash
scripts/dev.sh DellPowerScaleH710        # backend :8123, frontend :5296
```

Pages: the file trace (`/`), `#anatomy`, `#components`, `#usecases`, `#tour`. Deep links: `#phase=policy-a`, `#step=N`, `#tour/same-disks-half-the-processor`, `#scenario=atime-off` (with `&step=N` or `&phase=`).

## The trace

Seven steps, one file (`/ifs/research/survey-2026/pass-0417.h5`, 2 TB), clock in days.

| Phase | Day | Pool | Read ceiling | Bound by |
|---|---|---|---|---|
| `ingest` | 0 | flash | 36,000 MB/s | cpu |
| `age-flash` | 30 | flash | 36,000 | cpu |
| `policy-h` | 31 | H710 | 12,000 | disk |
| `age-hybrid` | 214 | H710 | 12,000 | disk |
| `policy-a` | 215 | A310 | 8,000 | cpu |
| `recall` | 400 | A310 | 8,000 | cpu |
| `steady` | 401 | H710 | 12,000 | disk |

`pathChanges` is 0 on every step and `movesDone` reaches 3. The response also carries `pools`, `policy`, `constants`, and `ceilingSweep` (each pool's binding ceiling as the per-core constant moves), so every number the UI shows comes from the backend.

## The atime-off scenario (TI-137)

`GET /api/namespace?scenario=atime-off`, `#scenario=atime-off`, or the "access time tracking: on / off" toggle on the trace page. The same file and policy on a cluster that does not record reads. The file is read 12 times a day throughout; each step carries `trueDaysSinceAccess` (0) and `recordedDaysSinceAccess` (the file's age). The job moves the busy file to the A310 pool on **day 180**, the first nightly run at which rule 2 matches (the TI-137 text said day 215, which is the default story's date, counted from a last read on day 34). The ceiling falls from 12,000 to 8,000 MB/s, bound by the processors, and every later run leaves it there. Path changes stay 0. `target_pool` is unchanged: given the true value it never returns `a310`.

- **Sourced:** OneFS access time tracking is off by default; the settings are `efs.bam.atime_enabled` and `efs.bam.atime_grace_period` (default one day); enabling it applies going forward only (Dell KB 000021583).
- **Assumed:** with tracking off, the recorded access time stays at the day of creation. No Dell page read says what it holds. One forum report says it showed the modify time; for this file, written once and never modified, that is the same day.
- **Assumed:** the cluster accepts a SmartPools accessed-time rule while tracking is off. Dell's CLI guide says tracking must be enabled for SyncIQ last-access criteria; nothing read says the same or the opposite for SmartPools.

## The policy as a bet on the read curve (DCI-235)

`backend/app/curve.py` prices the policy's two thresholds. `GET /api/policy?curve=exponential|longtail&young=&cold=` serves it (omit `curve` for both), and the panel under the ceiling sweep draws it. The trace and `target_pool` are unchanged.

Two curves pass through the trace's first two figures, 400 reads a day on day 0 and 12 on day 30: `400·e^(−t/8.56)` and `400 / (1 + t/0.928)`. A move costs the reads still to come times the extra seconds of a whole-file read on the slower pool (55.6 s on flash, 166.7 s on H710, 250 s on A310), over three years because the long tail's total has no limit.

- Leaving flash on day 30 costs 3.2 h of extra waiting on the exponential and 40.9 h on the long tail.
- The archive rule counts days since the last read, not age. On the exponential it fires about day 253 (about day 163 with a 90-day threshold): the end of the first window as likely as not to hold no read, with reads arriving independently. On the long tail it does not fire within three years.
- **Neither curve predicts the trace's later steps.** The trace's file is last read on day 34 and then left alone for 180 days, which both curves make all but impossible, and the burst on day 400 is far above both. The panel says so.

Everything here is illustrative: the two points come from this twin's invented timeline, the waits from its illustrative ceilings. Partial reads, caching and concurrency are left out.

## Do the fans slow the disks? (DCI-323)

`twinkit/vibration.py` holds the chain: fan speed, blade-pass tone, the drive carrier's mode, the servo's rejection, the write-inhibit limit, and a revolution lost for every wedge outside it. `backend/app/vibration.py` applies it to the H710 pool's disk ceiling, `GET /api/vibration?drive=exos-x18|no-feed-forward&forcing=3|6|12` serves it, and the Fan tones tab of **The sixty disks** (`#disks`) draws it. The trace, the read ceilings and every scenario are unchanged. Derivation and the deviations from the catalog spec: [`spec_fan_vibration.md`](spec_fan_vibration.md).

- **The catalog spec's drive** (every input an estimate, no vibration feed-forward): writes are under 90% of the bench rate from 6,368 to 11,480 fan rpm, 1.2% at 7,784 rpm, a pool write ceiling of 146 MB/s against 12,000. Reads stay above 99.96%.
- **A drive fitted to a published tolerance**, the default. Seagate's Exos X18 manual gives 482,000 tracks per inch and more than 90% of write throughput at 12.5 rad/s² of random rotary vibration. One gain is fitted to that. At the spec's fan forcing this drive keeps 98% at the worst speed and there is no band. Double the forcing and it falls to 78%; four times, 6.3%.
- So the cliff needs a chassis that shakes its drives harder than the manual's test, or a drive without feed-forward. The fan forcing has no published basis and is the reader's input.
- A fan curve that skips the band holds its low edge while the drives stay under their limit, and otherwise jumps to the high edge: 5.86 times the fan power edge to edge on the spec's drive. Where the high edge is past the fans' top speed it holds low and says the drives are over the limit.

Every speed moves with the carrier's natural frequency and the blade count. Dell publishes no fan count, fan speed or vibration figure for the chassis and names no drive.

## Which drives to retire before they fail (DCI-268)

`backend/app/drivehealth.py` is a three-state drive model (clean, flagged, flag growing) fitted to two fractions Backblaze published, a cost for each kind of mistake, an exposure calculation and a SmartFail scheduler. `GET /api/drive-health?afr=1.36|1.55|1.57` serves it and the Drive health tab (`#disks/health`) draws it. Derivation and deviations: [`spec_drive_health.md`](spec_drive_health.md).

- A flag (any of SMART 5, 187, 188, 197, 198 above zero) raises a drive's chance of failing within the year from 0.39% to 22.6% at Backblaze's 2024 fleet rate of 1.57%.
- Per chassis per year, with the fleet settled under each policy: waiting, 0.94 unplanned failures; retiring when a flag grows, 0.46 unplanned and 0.57 retirements, 0.09 of them needless; retiring on any flag, 0.23 unplanned and 1.28 retirements, 0.53 needless.
- Retiring on growth beats waiting once an unplanned rebuild costs more than 0.22 of a drive; retiring on any flag beats retiring on growth above 1.39 drives.
- Two more drives failing inside a 33.3-hour rebuild is about 1 in 164,000 per failure, so early retirement buys rebuild impact, not durability. A lot of fifteen failing ten times faster makes it about ten times likelier, and a whole chassis of one lot about a hundred times.
- What OneFS does by itself, from Dell's SmartFail article: it "only automatically smartfails devices as a last resort". The policy here is the twin's.

The split of flagged drives into static and growing, the tenfold rate of a growing drive, the five-year life and all three costs are estimates, and the served model is not fitted to drive data.

**The backtest (2026-12-26).** `tools/h710_smart_backtest.py --fit-zip` streams one quarter of Backblaze's daily SMART files (Q3 2026, https://f001.backblazeb2.com/file/Backblaze-Hard-Drive-Data/data_Q3_2026.zip, from https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data; downloaded and read 2026-12-26) without unpacking it, keeps the 2 to 24 TB drives, and writes a summary. Only the summary is in the repository: `data/backblaze_2026q3_smart_fit.json`, with the file's size and hash. `GET /api/drive-health/backtest` serves it beside the model's assumptions, with the policy table refitted on the quarter's own anchors, and the Drive health tab shows it under "Checked against Backblaze's data". `/api/drive-health` is unchanged. On 363,169 drives, 32.3 million drive-days and 1,102 failures:

- Fleet rate 1.24% a year for this size class (Backblaze's page: 1.30% for the whole fleet). 83.9% of failed drives were flagged on the day they failed (2016: 76.7%); 8.8% of working drive-days showed a flag (2016: 4.2%).
- Static flags per growing flag: 9.9 (estimate 5). A growing drive fails 18 times as fast as a static one (estimate 10). Fitted yearly failure rates: clean 0.22%, flagged 4.1%, growing 76%.
- Growing is not one-way: 18,331 entries into growing against 3,597 new flags. The model's chain, where a drive grows once and stays growing, does not hold in the data.
- At a 30-day horizon: 4.8% of growing drive-days and 0.46% of static flagged drive-days were followed by a failure; 67% of failures had grown and 83% had been flagged in the 30 days before. Half failed within 32 days of the first growing day seen in the quarter.
- Refitted, retiring on growth beats waiting above 0.26 of a drive (served 0.22); any flag beats waiting above 1.36 (0.61) and beats growth above 3.49 (1.39).

## The model

A sequential read striped across the `n` nodes of a pool is capped by the least of three ceilings:

```
disk     = n x drives_per_node x drive_seq_mbps
cpu      = n x cores_per_node  x mbps_per_core
network  = n x front_end_ports x front_end_gbps x 125
read     = min(disk, cpu, network), and the state names which one
```

Worked by hand for the default cluster (also asserted in `test_ceilings_against_hand_calculation`):

- H710 pool: disk 4 x 15 x 200 = 12,000; cpu 4 x 16 x 250 = 16,000; network 4 x 2 x 100 x 125 = 100,000. Binds on disk at 12,000 MB/s.
- A310 pool: disk 12,000 (the same disks); cpu 4 x 8 x 250 = 8,000; network 100,000. Binds on cpu at 8,000 MB/s.
- Flash pool (3 x F910): disk 3 x 24 x 3000 = 216,000; cpu 3 x 48 x 250 = 36,000; network 75,000. Binds on cpu.

Thresholds: per node the disks deliver 15 x 200 = 3,000 MB/s. The processor ceiling crosses that at 3000/16 = 187.5 MB/s per core on an H710 node and 3000/8 = 375 on an A310 node. Between the two values the H710 pool is disk-bound and the A310 pool is processor-bound, which is the default (250). Below 187.5 both are processor-bound; above 375 both are disk-bound. The sweep on the trace page shows all three regimes.

**Deviation from the spec.** The spec says the A310 pool "binds on cpu at a lower node count than the H710 pool". Under the spec's own model that cannot happen: all three ceilings are linear in `n`, so which one binds is a property of the node and is the same at 4 nodes and at 252 (`test_which_ceiling_binds_does_not_depend_on_the_node_count`). What flips the binding ceiling is the node kind, and the per-core constant, so the sweep moves the constant.

**The policy** is a pure function, `target_pool(age_days, days_since_access)`, three rules tried in order: created less than 30 days ago goes to flash; not accessed for 180 days goes to the A310 pool; anything else goes to the H710 pool. It is evaluated only on the steps where the SmartPools job runs. The rules are this twin's own.

### What the model does not capture

- Protection overhead and stripe width. A real OneFS file is striped across a bounded number of drives with erasure-coded parity; the model lets every drive in the pool stream.
- The cache SSDs. An L3 cache hit would be faster than any figure here.
- The client. One client on one connection would be limited long before a pool ceiling.
- Concurrency, seek behaviour, small files, metadata, and the job's own load while it moves a file.
- Any real per-core cost. `mbps_per_core` has no published basis.

The lesson rests on a ratio that is sourced (16 cores to 8 on identical drives), not on any rate.

## Invariants (all pytest, `backend/tests/`)

- `path_changes == 0` at every step, with three moves, and the path is carried through `restripe()` and compared, not assumed.
- A separate system per tier would change the path at every move (`cf_path_changes == moves_done`).
- The file moves only on a step where the job runs, and only to the pool `target_pool` names.
- Every `read_mbps` equals the minimum of its three ceilings, and `read_limiter` names the one that equals it.
- With equal node counts the A310's cpu ceiling is half the H710's, at any per-core value, and their disk ceilings are equal.
- The two hard-disk pools differ only in cores and memory.
- Which ceiling binds does not depend on the node count.
- The sweep flips each pool at its own threshold and shows all three regimes.
- Pool raw capacities sum to the cluster's raw; a move changes the split of used capacity and never the sum.
- The chassis arithmetic (60 x size) matches every offered drive size: 120, 240, 480, 720, 960, 1,200, 1,440 TB.
- Limiting cases: starve any one resource and it binds.
- Map: the namespace is the only region spanning every pool; the H710 and A310 columns are drawn identically in every row; the map's pools are the engine's.
- Tour: the signature step `same-disks-half-the-processor` pins the `policy-a` trace step by label, and the question sits on the beat before it.
- Trace, engine purity, determinism, leveling and viz checks from `twinkit`.
- Read curves (`tests/test_curve.py`): both fits pass exactly through both points; the integrals match a numeric sum; from day 30 on the long tail never costs less than the exponential; the thresholds in `target_pool` are untouched.
- The default trace is pinned by digest (`tests/test_trace_pin.py`).
- Fan tones (`tests/test_vibration.py`, `twinkit/tests/test_vibration.py`): write share is in (0, 1] and never rises with the residual; reads never do worse than writes, because the read limit is twice the write limit; the residual is linear in the forcing; the closed form is within 0.02 of a wedge-by-wedge count; a skip-band controller never runs inside the band; `twinkit/vibration.py` and `tools/h710_vibration_tables.py` agree.
- Drive health (`tests/test_drivehealth.py`): the calibrated rates give back the fleet rate and the 76.7% share; true retirements under "any flag" equal the flagged share of failures; costs are lines in the rebuild cost and the three crossovers are in one order; the scheduler never runs two SmartFails at once and never two back to back on one node; closed forms, the tool's linear solves and its simulation agree.

## Sourced, illustrative, unpublished

All Dell pages were read on 2026-12-05 through a fetch tool that returns a model's extraction of the page, so `sources.json` records them as `summarised`, with the quoted rows.

**Sourced (Dell product pages, identical on both unless noted)**

- Read on 2026-12-19, not Dell's: Seagate's Exos X18 SATA manual (track density, spindle speed, rotary vibration tolerance, maximum temperature), Backblaze's 2016 SMART post (five attributes, 76.7% and 4.2%) and its 2024 and Q3 2025 drive-stats reports (1.57%, 1.55%, 1.36%). Dell's SmartFail article was read through a summarising fetch.
- 60 HDD drives (3.5 in.) per chassis; 15 per node; four nodes per chassis.
- HDD sizes 2, 4, 8, 12, 16, 20, 24 TB; chassis 120 TB to 1.4 PB.
- Cluster: 1 to 63 chassis, 4 to 252 nodes, "120 TB to 75 PB".
- Cache SSDs 800 GB, 1.6, 3.2, 7.68 TB; 1 or 2 per node by HDD size and count.
- H710: "Singe Socket Intel 5416S (2GHz / 16C) 150W TDP" [sic], 192 GB. A310: "Single Socket Intel 3408U (1.8GHz, 8C)", 96 GB.
- Front end 2 x 100 GbE or 2 x 25 GbE; back end 2 x InfiniBand QDR, 2 x 100 GbE or 2 x 25 GbE.
- OneFS 9.11.0.0 or later; SmartPools and CloudPools; SmartDedupe "up to 35 percent".
- Chassis height 17.8 cm / 7 in, which is four rack units.
- PSU model lines: H710 "CFF PSU 1800W Gen3 (Atlas)", A310 "CFF PSU 1100W Gen3 (Optimus)".
- Flash pool node (F910 page): 24 NVMe drives, "2 Intel Xeon CPUs, 2.6GHz/24C", 512 GB, sizes including 7.68 TB.
- SmartPools paper H8321.29 (first 100,000 characters read): node pools group nodes of one class; four nodes or one chassis minimum for chassis-based hardware; file pool policies match on path, name, size and timestamps including access time; first matching rule applies; the job defaults to daily at 10 p.m.; tiering does "not involve file stubbing or other file system modifications"; L3 cache is enabled by default on a new node pool containing SSDs.
- Dell blog, 25 June 2025: the H710, H7100, A310 and A3100 announced.

**The four rows the spec left unsettled**

- *Cache SSD use.* The product pages give sizes and counts only. The SmartPools paper gives the OneFS default (L3 cache for a new pool with SSDs), and the platform-update article says the previous H700 and A300 generation carried "up to two SSDs for L3 cache". The map says exactly that and no more.
- *Form factor.* Both pages carry a "1U Form Factor" line that contradicts their own chassis dimensions (7 in is 4U) and the A310 page's "4U rackmountable chassis". The twin uses 4U, four nodes, and never prints 1U (tested).
- *PSU.* The rating lines above are on the pages; the **count is unpublished** there and the twin says so. The platform-update article says the previous generation shared two supplies per node pair; that is not asserted for this generation.
- *Throughput.* **Unpublished.** Neither page gives a figure.

**Illustrative (flagged `estimated` in `engine.CONSTANTS`, labelled in the UI)**

- `hdd_seq_mbps` 200, `nvme_seq_mbps` 3000, `mbps_per_core` 250, and therefore every MB/s and every read time.
- The cluster itself: 3 F910 nodes, one chassis of each hard-disk node, 16 TB drives, the file, its size, the reads per day, the used capacity per pool.
- Every input of the fan-tone model except the fitted drive's track pitch and spindle speed, and every input of the drive-health model except Backblaze's two fractions and fleet rates. Both routes list their inputs with a `sourced` flag.
- The policy rules and their thresholds, and the move back to the H710 pool on access. The paper lists Access Time as a criterion and shows only moves toward the archive tier.

**Not opened**

- The two spec sheets (`h16071`, `h16072`) and the SmartPools PDF returned HTTP 403. The spec asked for them to be re-read; they could not be. The SmartPools paper was read in its Info Hub web edition instead.

**Discrepancies on Dell's pages, recorded and not quoted as fact**

- "All-flash, all-NVMe NAS" under Functional on the H710 page contradicts its drive table.
- "SSD drives per node: 15" in one Key Specs block against "HDD drives per node: 15".
- "Nodes per chassis: 4 - 252" on the H710 page is the cluster row in the wrong place.
- "120 TB to 75 PB": 63 chassis of sixty 24 TB drives is 90.7 PB; 75.6 PB is 63 chassis at 20 TB. The twin shows Dell's row as Dell's and does not derive from it.

## Not built

- No photographs: none are licensed for these products. The template's two photo tests were deleted for that reason and replaced by `test_no_photographs*`.
- No failure scenario and no labs.
- DCI-323: no `hot-aisle-write` trace scenario. The hot-aisle case is a row of the fan-tone panel, because the trace has no write path or fan to put it on. No feed-forward figure, fan count or carrier measurement was found; a two-tone model was not built.
- DCI-268: the backtest ran on one quarter (Q3 2026) and is shown beside the model; the served default was not replaced by it (an owner's choice), and the three-state chain was not restructured to let a drive stop growing. A batch alarm retires flagged drives of that lot; it does not price the lot's exposure, which would need a value for the data.
- `frontend/public/thumb.svg` is still the generator's copy of the template map; it needs `python3 scripts/gen_thumbnails.py DellPowerScaleH710`, which is a root script.
