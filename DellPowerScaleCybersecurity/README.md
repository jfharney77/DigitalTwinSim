# DellPowerScaleCybersecurity — per-account lockout digital twin

Same architecture as the other twins in this repo, applied to the **Dell
PowerScale Cybersecurity Suite**: three software bundles for PowerScale
scale-out NAS that Dell described in an August 2025 blog post. The
**Cybersecurity** bundle monitors user and file-access behaviour and locks the
offending account; the **Airgap Vault** keeps an isolated copy that is
reachable only when the Cybersecurity bundle reports no active threat; the
**Disaster Recovery** bundle syncs data and configuration and automates
failover.

The one idea: **the account is cut off, not the cluster.** The trace is one
ransomware incident on a serving cluster. A stolen account encrypts files, the
detector sees the behaviour in the audit stream, takes protective snapshots,
and denies that one account on every share it can reach. Five other
identities, all three shares and the cluster stay up on every step.

- Hero counter: `unaffectedUsersInterrupted` exists to be **0**. It is
  computed from each step's `deniedUsers` list, and the model refuses any
  other value.
- Honest cost, shown beside it: `filesEncrypted` is **not** zero. The detector
  reads the audit stream after each operation completes and is not in the data
  path, so files are lost before the lock lands (640 in the trace: 8 files a
  second for 80 seconds, illustrative). They come back from snapshots, and the
  restore is the longest stage. The trace page draws it: a strip above the map
  fills a cell for every 10 files, a bracket under it measures the 80 seconds
  from the first encrypted file to the lockout, and from the restore on the
  strip splits into 480 files from the 6-hour-old scheduled snapshot and 160
  from the protective one (DCI-226; `frontend/src/lossStrip.ts`).

It is positioned against its neighbours, not on top of them:

- `DellCyberDetect/` inspects snapshot **contents** to name the last clean
  copy. Nothing here reads a byte; detection is behavioural, and Dell has not
  announced Cyber Detect for PowerScale. This twin says so in the overview,
  the trace, the tour and the catalog. The consequence is stated too: an attack
  slow enough to stay under the threshold raises no event, and the vault's
  "no active threat" gate is a behavioural verdict, not a content one. The
  `#slow` page puts numbers on it (estimates, counts only): about 39,000 files
  a night and 6,300 more a working day under one one-hour threshold, about
  1,260 a day with a night threshold and a daily total. See
  [`spec_slow_attack.md`](spec_slow_attack.md). The trace's own 40-second
  signal would lock the same estimated owner out on about 80% of working days.
- `DellPowerScale/` is the namespace this runs beside (and where SmartLock is
  catalogued). `DellPowerProtect/` draws the same open-briefly air-gap
  discipline for backup copies. `DellFortZero/` is about refusing a stolen
  credential at the door; this suite's claim starts once the session
  misbehaves. The unbuilt `DellMDR/` spec is about the people who receive the
  event.

```
backend/   app/{models,anatomy,engine,slow,slow_sim,slow_trace,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{ClusterView,AnatomyPage,
           CatalogPage,UseCasePage,IncidentControls,IncidentCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8085 background, frontend :5258
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8085` (`API_TARGET` overrides).
  Trace endpoint is `GET /api/incident` returning `IncidentResponse` (the
  trace plus the `access` map of which identity reaches which shares, and
  `compromisedUser`). Pages: `/` (trace), `#anatomy`, `#components`,
  `#usecases`, `#tour` and `#tour/<stepId>`, with `#phase=<name>` /
  `#step=N` deep links.
- `GET /api/incident?attacker=slow&detector=rate|by-period|daily-total`
  replays the incident paced to stay unseen (`fast`, the default, ignores
  `detector`); `POST /api/slow` recomputes the thresholds for an edited owner.
  Page `#slow`. Frontend unit tests: `npm test`.

## The stolen administrator (TI-088)

`GET /api/incident?scenario=stolen-admin&mpa=off|on` (page
`#scenario=stolen-admin`, `&mpa=on`, `&phase=<name>`; `GET /api/scenarios`
lists it) replays the fast attack by an account that can manage snapshots:
`steady→intrusion→delete-snapshots→encrypt→signal→lockout→triage→restore`
(`backend/app/admin.py`, pinned by `tests/test_admin.py`).

| | MPA off (default) | MPA on |
|---|---|---|
| scheduled snapshot (6 h) | deleted before the first encrypted file | delete held for a second person |
| protective snapshots | deleted after the share deny | survive (assumption below) |
| restore | 640 from the vault copy (24 h old, estimate) | 480 scheduled + 160 protective, as the base |

Read: Dell Info Hub, *Dell PowerScale OneFS: Secure Snapshots*. MPA guards
deleting a snapshot **before its expiry date**; a snapshot without an expiry
is deleted with no approval; in 9.12 secure snapshots come only from a
schedule with an expiry, so the detector's on-demand protective snapshots are
**not** covered; a SnapshotIQ lock can be removed without MPA.

Assumed: no detector event for a snapshot delete; the stolen account is a
named administrator that also reaches two shares; with MPA on, a second
administrator sees the held request and disables the account before the
script returns. Without that last one the protective snapshots could be
deleted and all 640 would come from the scheduled snapshot
(`admin.scheduledHoldsAll`). `vaultAgeHours` (6 to 168) changes the estimate.
The default and slow-attacker answers are unchanged.

## Where the research changed the brief

The brief offered two candidate ideas. This twin builds (a), per-account
lockout, because it is what Dell's own description of the suite claims.
Candidate (b), Multi-Party Authorization, turned out not to be part of the
suite: it is a **OneFS 9.12** file-system feature (Dell's release notes), off
by default, aimed at a stolen *administrator*. It is in the catalog and the
last trace step as the thing this suite does not cover, not as the trace.

Also from research:

- Dell's blog names three bundles (Cybersecurity, Airgap Vault, Disaster
  Recovery), which matches the brief's guess.
- Dell's blog **does not name who makes the detection engine**, and does not
  use the phrase "zero trust" or mention Multi-Party Authorization or
  SmartLock. Dell has sold Superna's Ransomware Defender, AirGap and Eyeglass
  DR for PowerScale since 2021 (the earlier Cyber Protection Suite), and the
  behaviour Dell describes matches it. The mechanics this twin draws
  (signals and severities, lockout scoped by directory-group reach, snapshots
  on that user's shares, 48-hour default expiry, root cannot be locked out)
  come from **Superna's** documentation. That the 2025 suite is the same
  engine is this twin's inference and is labelled as one wherever it matters.
- Detection is **behavioural** (audit events per identity), not
  content-based.

## Invariants

`tests/test_engine.py` (over the whole `simulate()` trace):

- Shared: `assert_trace_invariants`, `assert_deterministic`,
  `assert_engine_is_pure`; phase order
  `steady→intrusion→encrypt→signal→snapshot→lockout→vaulthold→triage→restore→reinstate→vaultsync→resumed`,
  one step each.
- **No bystander is ever interrupted**: `unaffectedUsersInterrupted` is
  recomputed from `deniedUsers` on every step and is 0; the counting function
  returns 1 when handed a bystander, and the model rejects a 1.
- Every bystander is lit on every step; the cluster and all three shares
  serve on every step.
- **The lock is on the identity, not the share**: a bystander with exactly the
  compromised account's reach keeps working on those shares during the
  lockout.
- Exactly one account is denied, only while the event is critical, and it is
  reinstated only after `filesAwaitingRestore` is 0.
- **The cost is computed**: `filesEncrypted == rate × (min(t, t_lockout) −
  t_first)` on every step; 0 before the attack, strictly rising until the
  deny, frozen after it.
- **Detection lags the damage**: first encrypted file < first signal < deny.
- Protective snapshots are taken before the deny and number the compromised
  account's reach (2), not the share count (3).
- **The restore ledger closes exactly**: files restored from the protective
  snapshots + files restored from the older scheduled snapshot ==
  `filesEncrypted`, and the larger share comes from the older one (a
  protective snapshot is not a clean copy).
- **The restore is the unique longest stage**; the lockout delta is under a
  minute and the restore delta over an hour.
- **The gap opens exactly once, never during an event**; a sync window that
  falls inside the event is skipped; the recovery never fails over and never
  uses the vault.

`tests/test_anatomy.py` (geometry carries the lesson):

- Six identities drawn identical in one row (no suspect is marked by the
  drawing); identities above shares above the cluster; one file system under
  every share.
- **The detector is beside the data path, not in it**: nothing but shares
  sits between identities and cluster, the audit stream is below the cluster
  and the detector below the audit stream.
- The vault is strictly right of a gap at least as tall as production; the DR
  cluster is on the production side.

`tests/test_tour.py`: `assert_tour_invariants`; the signature step
`account-cut-off-not-the-cluster` points at the trace step labelled "The
account is cut off; the cluster keeps serving", lights every bystander, share
and the cluster and not the denied account; the vault beat keeps gap and
vault dark but on camera; no beat lights a region its trace step does not.

## Sourced, illustrative, unpublished

**Sourced (Dell)** — the three bundles; that the Cybersecurity bundle
"continuously monitors user and file access behavior" and "automatically
lock[s] affected user accounts"; SIEM, SOAR and endpoint-protection
integrations; halting replication; that the vault is "accessible only after
the Cybersecurity bundle verifies that there are no active threats"; DR sync
of data and configuration, automated failover and failback, "over 30 readiness
checks" (Dell blog, August 27, 2025). Multi-Party Authorization, Secure
Snapshots, Root Lockdown Mode and S3 Data Protection Mode in OneFS 9.12 (Dell
release notes).

**Sourced (Superna documentation, attributed as such)** — file events,
signals and signal strength; warning / major / critical counts; lockout on all
shares the user's AD groups reach, on all managed clusters; snapshots on that
user's share paths, 48-hour default expiry; detector logic "for support
only"; restore-user action in the event history. From search excerpts of
Superna's guides, not pages opened here: critical locks out immediately and
major after a grace timer; monitor mode; learning mode; root cannot be locked
out by a deny permission.

**The twin's reading, labelled** — that the suite's engine is Superna's; the
ordering "snapshots at major, deny at critical"; that the vault gate is
behavioural only.

**Illustrative** — six identities and three shares; 8 files/s; 40 s to first
signal, 80 s to lockout, 640 files; the six-hour-old scheduled snapshot; the
160 / 480 restore split; every elapsed time.

**Unpublished** — detection and lockout timings, default thresholds, false
positive rates, the list of 30+ readiness checks, version numbers and a
general-availability date for the suite (the blog post is dated; no GA
statement was found, so the copy says "described by Dell in August 2025" and
does not claim more).

**Sources not opened**

- Dell solution brief H19767 (unstructured data storage cybersecurity): the
  PDF downloaded but could not be parsed here; known from search excerpts.
- Dell Info Hub, PowerScale Cyber Protection Suite reference architecture:
  redirected to an index page.
- unstructureddatatips.com, "OneFS Multi-party Authorization": certificate
  error; known from search excerpts (two approvers minimum, off by default).
- ITPro, May 20, 2025 coverage of Dell's storage security announcements: page
  truncated; nothing taken from it.
- Dell's PowerScale product page and spec sheet (the brief's source for
  "zero trust" and SmartLock wording) were not opened; SmartLock is described
  from the `DellPowerScale/` twin's catalog.

Signature tour step: `account-cut-off-not-the-cluster`. No product photos
ship; the only image is the self-made, credited schematic
`frontend/public/powerscale-cybersecurity-lockout.svg`.

## Photos

The guided tour shows licensed photographs, fetched once through the pipeline in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md) (`images.json` is the manifest, `photos.lock.json` the record). Each caption says what the photo actually shows.

- `powerscale-f600-nodes`: Three Dell PowerScale F600 nodes racked as one small cluster. The suite in this twin is software; this is the kind of cluster it watches, and the one whose shares stay up while one account is locked out. Credit: Btrs · CC BY-SA 4.0 · Wikimedia Commons. [Source](https://commons.wikimedia.org/wiki/File:Dell_PowerScale_F600_nodes_in_storage_cluster.jpg).
