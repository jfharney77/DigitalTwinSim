# DellCyberDetect — ransomware-detection digital twin (seventeenth component)

A digital twin of **Dell Cyber Detect** — machine-learning ransomware
detection that runs directly against snapshots on primary storage,
inspecting data at the **byte level** rather than reasoning about metadata,
file activity, or known signatures. Content analysis by Index Engines
(CyberSense); Dell puts accuracy at 99.99% — a vendor claim resting on a
June 2024 ESG report commissioned by Index Engines — trained on 7,500+
ransomware variants. Sold as Cyber Detect for Storage: available on
PowerStore since July 2026 (Dell); on PowerMax, reported available with
PowerMaxOS 10.5 in November 2026 (StorageReview). The
vault-side CyberSense offering is now named Cyber Detect for PowerProtect.

The companion to this repo's PowerProtect twin, which models the isolated
vault. That twin answers "will a copy survive?"; this one answers the
question isolation leaves open — **which copy?**

## The one idea

**It reads the data, not the metadata.**

Nearly every ransomware defence watches descriptions of data rather than
data. Did extensions change? Did entropy spike? Was there a mass rename? Is
the I/O rate unusual? Those are cheap to measure and they worked well for
years, which is exactly why attackers stopped triggering them: encrypt
slowly, preserve extensions, raise entropy gradually, imitate the I/O
profile of a busy Tuesday. Every one of those choices costs the attacker
time and they make it anyway. Metadata is a description the adversary also
controls.

What the adversary cannot control is whether a file still means anything.
So the analysis opens files and database pages inside each snapshot and
reads the bytes.

The second half matters as much. The output is not an alert — by the time
anyone runs this, being under attack is not news. The output is a **date**:
*snapshot 3, taken Tuesday 03:00, is the last copy whose contents are
provably intact*. Without that, the options are the newest copy, which
reinstates the attack, or something far enough back to feel safe, which
discards weeks of legitimate work. The gap between those two is usually the
largest single number in the incident's cost.

`metadataAlerts` is zero throughout — including while four snapshots are
being ruined — and `test_engine.py` asserts it.

## What it shows

- **The incident** (`/`) — six days of a real attack shape: a quiet
  intrusion, corruption deliberately built to keep detectors silent, the
  blind step where four snapshots are ruined and nothing has noticed,
  content inspection, classification, the verdict, and a recovery from the
  named copy.
- **Inside the detection** (`/#anatomy`) — unlike the other maps in this
  repo, the middle band is an axis of *time*: seven snapshots, oldest to
  newest, with the analysis machinery below and the verdict below that.
- **Components & options** (`/#components`) — where detection runs,
  detection method, the trained model, what the analysis produces, snapshot
  and retention policy, immutability and isolation, estate coverage,
  operations.
- **Use cases** (`/#usecases`) — a manufacturer choosing between last night
  and last month, a bank that has to prove when it started, and a hospital
  that cannot go back a month.

## The interaction worth seeing

Pause on the **detectors silent** step. Every snapshot on the timeline is
drawn identically, because at that moment they genuinely are
indistinguishable — four of them are ruined and nothing visible from
outside says which. That is the position an administrator is actually in.
The copies only turn red once the analysis has read the bytes inside them.
`TimelineView.tsx` takes a `revealed` prop for exactly this reason: marking
corruption early would quietly undo the whole lesson.

## Failure scenario: dwell time exceeds retention

The baseline incident ends well: three clean snapshots are still on the
array and the analysis names the newest of them. The second scenario
(`GET /api/detect?scenario=dwell-exceeds-retention`, listed by
`GET /api/scenarios`, deep link `#scenario=dwell-exceeds-retention`, which
composes as `#scenario=dwell-exceeds-retention&phase=verdict`) is the one
where that does not happen.

The array keeps seven daily snapshots. The attacker corrupts slowly for
longer than seven days, and the retention policy deletes the last clean
copy on schedule, working as designed. When content inspection finally
runs, it reads and scores all seven copies exactly as in the baseline and
reports that none is clean. `lastCleanSnapshot` stays `-1` for the whole
trace and `verdict` is `no-clean-copy-on-array`. The product does not fall
back to the least-damaged copy, because certifying a corrupted copy is the
error it exists to prevent. Recovery then comes from the PowerProtect Cyber
Recovery vault (the `DellPowerProtect/` twin): `recoverySource` is
`powerprotect-vault`, no array snapshot takes part, and the restored data
is about 310 hours old against 134 in the baseline.

The vault holds backup copies replicated from a production Data Domain, not
array snapshots, and recovery runs through a recovery host inside the vault.
The scenario therefore assumes two things and says so in the step prose: the
volume was in the backup set, and the vault keeps copies for longer than the
attacker waited. Where either is false, the recover step has no good version.

The state model is extended additively (`snapshotsExpired`, `verdict`,
`recoverySource`, `recoveryPointAgeHours`, `failedRegions`). The trace lives
in `backend/app/scenarios.py`, which is held to the same purity rule as the
engine. `backend/tests/test_scenarios.py` pins the signature invariants:
no corrupted copy is ever certified clean, in any scenario; confidence
still comes only from content; inspection is still the longest stage;
recovery names an off-array source; the recovery point is strictly worse
than the baseline's; and every pre-existing field of the baseline trace
hashes to the value it had before this work.

What is sourced: the per-copy Good / Suspicious / Partial results and the
alert on Suspicious (Dell Cyber Recovery product guide), last-known-clean
identification with forensic reports and impacted-file lists (Index
Engines), and the vault architecture (Dell H18661). Neither vendor
publishes a worked "every copy is suspicious" walkthrough, so the sequence
is this twin's reading of those behaviours. The seven-day window, hours and
counts are illustrative. Most ransomware dwell times are days, not weeks
(Mandiant M-Trends 2025); this is the patient tail. The guided tour stays
on the baseline incident.

## Scenario: a slow first night, and the restore point as a probability (DCI-153)

`GET /api/detect?scenario=slow-start` (`#scenario=slow-start`) is the
baseline incident with a 20-file first night and the "posterior" verdict
model from `backend/app/restore.py`; every other scenario keeps the fixed
verdict and its answer is unchanged (the new `flaggedFiles`, `pDirty`,
`restoreAdvice` and `restore` keys are omitted when unset). `GET /api/restore`
serves the tables and the seeded rule comparison. The design, the tables and
the independent re-computation (`scripts/restore_tables.py`) are in
[`spec_restore_point.md`](spec_restore_point.md).

- At a million files and a 1-in-10,000 per-file false-flag rate, every clean
  copy carries about 100 flags, so the snapshot test has to count. The
  threshold for a 1-in-1,000 family false alarm is 139 flags, and a 20-file
  first night (mean 120) passes it 95 times in 100.
- The verdict is a posterior over the onset: snapshot 4 is dirty with
  probability 0.47, snapshot 3 with 0.0084. At R = 1,000 hours of work the
  advised copy is snapshot 3; the threshold rule picks snapshot 4. The
  restore-point panel moves R and the early-onset prior over a served grid.
- The scenario's prose says the probability, never "provably".
- Every model figure is an estimate. Dell and Index Engines do not publish
  how CyberSense scores a copy (Index Engines' "What is CyberSense" page,
  read 2026-12-10, calls 99.99 % an accuracy SLA without defining it; Dell's
  CyberSense white paper returned 403), so this illustrates the base-rate
  problem, not the product's method.
- The monotone version (damage only grows) gives P(3 dirty) 0.072 and moves
  the R = 1,000 advice to snapshot 2. Which version is honest is open.

## Scenario: one block in each file (DCI-223)

`GET /api/detect?scenario=intermittent` (`#scenario=intermittent`) is the
baseline incident with an attacker who encrypts one 4 KiB block in each 1 MiB
file: whole-file entropy moves from 5.00 to 5.04 bits per byte. A scan of 8
random blocks per file passes two ruined copies (it needs 1,786 ruined files
for a 99% alarm); a scan of the blocks changed since the last snapshot needs
11 and names snapshot 3. The panel switches the attack pattern and the scan
policy, and shows where the changed-block scan stops working: encryption
striped inside every block, and fewer than about 11 new files per snapshot.
`GET /api/intermittent` serves the tables. The policies are modelled
alternatives, not Cyber Detect's method, and every figure is an estimate. See
[`spec_intermittent.md`](spec_intermittent.md).

## Scenario: retention spent by new snapshots (TI-084)

`GET /api/detect?scenario=snapshot-flood` (`#scenario=snapshot-flood`), with
`&locked=true` for the second branch. The array keeps the last seven scheduled
snapshots. The volume is encrypted between two daily copies, a stolen storage
credential cuts the interval to ten minutes, and seven new copies recycle the
seven clean ones in 70 minutes. The verdict names none and recovery comes from
the vault (56 h old). With the clean copies locked, the array holds fourteen,
the verdict names snapshot 7 and recovery comes from the array (31 h old). The
trace is in `backend/app/scenario_flood.py`; `tests/test_flood.py` pins it.

What the documentation read on 2026-12-12 says about count and expiry:

- **PowerMax** ([Snapshot Policies](https://www.dell.com/en-us/infohub/articles/dell-emc-powermax-and-vmax-all-flash-snapshot-policies-2)):
  a policy keeps a maximum number of snapshots (1 to 1024); all parameters of an
  active policy can be modified except Policy Type and Secure Snaps; the
  shortest interval is 10 minutes; with role-based access control, StorageAdmin
  creates and modifies policies. Secure Snaps "may only be terminated after
  they expire or by customer-authorized Dell Support". Persistent policy
  snapshots are not recycled, so a policy can exceed its count.
- **PowerStore** ([Snapshots and Thin Clones](https://www.dell.com/en-us/infohub/articles/dell-powerstore-snapshots-and-thin-clones)):
  each snapshot expires on its own date; manual ones default to seven days.
  Secure snapshots cannot be deleted by any role, and their expiry can be
  extended but not shortened. When a resource with several snapshot rules
  reaches the maximum number of snapshots, the oldest one with an expiry date
  is deleted. **So this scenario is not PowerStore behaviour**, and the page
  says so.

The flood is the schedule's own copies, not on-demand snapshots: neither page
says an on-demand snapshot evicts a scheduled one.

Assumptions, not found stated: copies taken after the interval change count
against the same maximum and the oldest is the one recycled; a secure copy is
kept past the count, as Dell says of persistent ones. Intervals (other than the
10-minute floor), hours and counts are illustrative. A policy edit and a burst
of snapshots could show in an audit log; the twin does not claim Cyber Detect
watches it. The guided tour stays on the baseline.

## Run

```
./DellCyberDetect/scripts/start_all.sh   # backend :8019, frontend :5192
./DellCyberDetect/scripts/stop_all.sh
```

`start_all.sh` creates the backend venv, installs dependencies, starts
uvicorn in the background (logs to `logs/backend.log`), and runs Vite in the
foreground — Ctrl-C stops both. Then open <http://localhost:5192>.

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`

Vite proxies `/api` → `http://localhost:8019`. If that port is taken, run
the backend elsewhere and point Vite at it:
`API_TARGET=http://localhost:8119 npm run dev`.

Trace endpoint is `GET /api/detect`, returning `DetectResponse`;
`/api/anatomy`, `/api/catalog`, and `/api/usecases` follow the same shape as
the other twins.

## Key invariants (backend/tests/)

- Engine purity (AST-checked); the playback clock lives in `App.tsx`.
- Phase order
  `clean→intrusion→encrypt→blind→inspect→classify→verdict→recover→restored`
  never regresses.
- **Metadata detection is blind while corruption spreads** — during the
  corruption phases, `snapshotsCorrupted > 0` *and* `metadataAlerts == 0`.
  Both halves are asserted: silence proves nothing unless damage is
  demonstrably happening. The defining property.
- **Confidence comes only from reading content** — zero until the
  inspection stage has run, ≥99 once the classifier has scored it. There is
  no shortcut to certainty.
- **The deliverable is a date, not an alert** — `lastCleanSnapshot` is `-1`
  for every step before the verdict, and names a real snapshot after it.
- **The named copy is actually clean** — it must be strictly older than the
  first corrupted snapshot. This is the one way the product can genuinely
  fail a customer: a false negative is somebody restoring the attack from a
  copy that was certified safe.
- **No verdict without evidence** — the verdict region never lights before
  the inspection region has.
- **Corruption only grows until it is repaired**; snapshots are never lost.
- **Recovery uses the copy the verdict named** — not the newest, not an
  over-cautious ancient one.
- **Content inspection is the longest stage** (unique max `cycleCost`) —
  reading every byte is expensive, and that expense is the product.
- Geometry carries the lesson: snapshots are uniformly sized, on one row,
  in chronological order (`test_the_middle_band_is_a_timeline`); evidence
  is drawn above conclusion (`test_evidence_sits_above_conclusion`); and
  the analysis band sits beneath the timeline it reads.

## Honesty notes

- Seven snapshots and a six-day incident are illustrative. Real dwell times
  are routinely measured in weeks, which is the uncomfortable arithmetic
  the retention catalog entry raises: if dwell time exceeds retention,
  every surviving copy is corrupt and there is nothing for the analysis to
  find.
- Counts, confidences, and timings are illustrative but plausible; favor a
  correct mental model over measured numbers (project scope guardrail). The
  99.99% figure is Dell's own (from an ESG report commissioned by Index
  Engines, June 2024, "actual results may vary") and is labelled as such.
- Dell has announced Cyber Detect for PowerStore, PowerMax, and the
  PowerProtect Cyber Recovery vault. The catalog's file/object (PowerScale)
  and backup-appliance placements are illustrative and say so.
- The only shipped visual is `frontend/public/cyberdetect-timeline.svg`, a
  self-contained schematic drawn for this project with an honest credit
  line — not a Dell product image.

## Sources

- [Dell Cyber Detect — product page](https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/cyber-detect)
- [Dell — faster, more confident recovery starts on primary storage](https://www.dell.com/en-us/blog/faster-more-confident-recovery-starts-on-primary-storage/)
- [Dell Technologies reimagines the modern data center for the AI era (May 2026)](https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~05~dell-technologies-reimagines-the-modern-data-center-for-the-ai-era.htm)
- [Index Engines — Dell Cyber Detect, powered by CyberSense](https://indexengines.com/products/dell-cyber-detect/)
- [Dell PowerMax cybersecurity — security and compliance](https://infohub.delltechnologies.com/en-us/l/dell-powermax-cybersecurity-3/security-and-compliance-9/)

## Photos

None. The subject is software or a service, and Wikimedia Commons, searched by product name on 2026-11-27, holds no openly licensed image of it. A photograph of some other hardware would not show the product, so the tour keeps the schematic (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
