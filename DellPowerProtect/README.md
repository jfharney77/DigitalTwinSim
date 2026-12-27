# DellPowerProtect — data-protection digital twin (twelfth component)

A digital twin of **Dell PowerProtect Data Domain** (the purpose-built
backup appliance, with an all-flash DD9910F model announced in May 2025) and **PowerProtect Cyber
Recovery** — the air-gapped vault architecture with Retention Lock
immutability and CyberSense machine-learning integrity analytics.

The subject is a **data path across two sites**, not a box. Same
architecture as the other twins: a pure-engine FastAPI `backend/`, a
React/Vite `frontend/` in the Dell clean-design skin, and `scripts/` to run
both.

## What it shows

- **Data lifecycle** (`/`) — the life of a backup: first full, weeks of
  dedupe, replication through a briefly-open air gap, Retention Lock,
  CyberSense scan, a ransomware attack that cannot reach the vault, and
  recovery from a provably clean copy.
- **Inside the vault** (`/#anatomy`) — left→right site map: workloads and
  PPDM, the production Data Domain, the air gap, and beyond it the vault
  Data Domain, CyberSense, and the clean room.
- **Components & options** (`/#components`) — appliances (All-Flash, DD9910,
  DD3410), DDOS software and Boost, immutability and hardening, the Cyber
  Recovery vault, CyberSense, backup software, replication and cloud
  tiering, estate integration, services.
- **Use cases** (`/#usecases`) — a hospital ransomware vault, bank
  compliance and cyber resilience, and forty branch offices into one vault.

## Run

```
./DellPowerProtect/scripts/start_all.sh   # backend :8010, frontend :5183
./DellPowerProtect/scripts/stop_all.sh
```

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`

## Key invariants (backend/tests/)

- Engine purity (AST-checked); the playback clock lives in `App.tsx`.
- Phase order `idle→backup→dedupe→replicate→airgap→scan→attack→recover→
  restored` never regresses.
- **Dedupe economics**: `storedTb <= logicalTb` always, logical is
  monotonic, and from the dedupe phase on the ratio holds at ≥10:1.
- **Air-gap discipline**: the `gap` region is active only in `replicate` and
  `recover` — both opened from the vault side — and in exactly those two.
- **The attack cannot reach the vault**: at the attack step no vault region
  (`dd-vault`, `cybersense`, `recovery-host`) and no gap is active, while
  production's blast radius is; and the vaulted copy is sealed strictly
  before the attack.
- CyberSense's scan is the single longest stage (max `cycleCost`); recovery
  is driven from the vault side.

## Failure scenario: free space keeps shrinking

`/#scenario=cleaning-gc` (or the Scenario picker on the simulator page) plays
a second pure trace, `backend/app/cleaning.py`, served by
`GET /api/lifecycle?scenario=cleaning-gc`. `GET /api/scenarios` lists both
traces; without the parameter the endpoint returns the happy path,
byte-identical to before. The deep link composes with the cursor links:
`#scenario=cleaning-gc&phase=alert`, `#scenario=cleaning-gc&step=6`.

The story is the one behind a recurring Data Domain support question. Backups
expire by retention and used space does not move, because expiry only
removes files from the namespace. The physical segments come back when the
cleaning (garbage collection) cycle runs, weekly by default. The appliance
passes 95% and raises its space alert; the clean then returns 12 TB where
the "Cleanable" estimate said 21, because a lagging replication context
and a snapshot nobody expired still reference the deleted files. A further
3 TB was never in the estimate: copies under Retention Lock whose delete
the appliance refused, so the catalog calls them expired and the appliance
does not. The recovery action is the real one: let replication catch up,
expire the stale snapshot, clean again (the two cleans together return the
21 TB first estimated). The locked copies wait out their date.

Phase order: `steady→expire→ingest→alert→clean→pinned→release→reclean→settled`.
Invariants (`backend/tests/test_cleaning_scenario.py`):

- The capacity ledger closes on every step:
  `stored = live + reclaimable + held(replication) + held(snapshot) + held(lock)`.
- **Expiry alone never frees space**, and **stored falls only during a clean
  phase**, by exactly what was reclaimable.
- **Locked data is never reclaimed before its lock ends**; releasing a hold
  moves terabytes to reclaimable without freeing any.
- The first clean returns less than the estimate, and the shortfall equals
  what replication and the snapshot still referenced. Locked files are never
  counted as cleanable: their delete was refused.
- A full appliance loses no stored backup, and the air gap keeps its
  discipline throughout.
- The copy-forward pass is the longest stage.

The hero counter is terabytes reclaimed against the cleanable estimate.
The over-threshold appliance is drawn in the error colour. The alert wording,
the default schedule and the pinning behaviours are sourced from Dell KB
articles carried in the scenario data; terabytes, hours, lock days and the
95% alert threshold are illustrative (Dell's documented example threshold is
90%).

This twin closes a loop the PowerMax twin opened — its cyber-resiliency
vault use case is, concretely, this architecture. Capacities, ratios, and
timings are illustrative, anchored to Dell's 2025 PowerProtect
announcements (see anatomy `sources`).

## Failure scenario: encrypted backups fill the appliance

`/#scenario=encrypted-nightly` plays a third pure trace,
`backend/app/encrypted.py`. It starts at the engine's attack step (500 TB
logical in 25 TB) and keeps the backup schedule running. Newly encrypted data
does not deduplicate, so it lands at full size.

`GET /api/lifecycle?scenario=encrypted-nightly` serves the default run;
`POST /api/lifecycle/encrypted` takes `encryptedShare` (0.05 to 1, default
0.25), `usableTb` (30 to 200, default 100), `nights` (1 to 14, default 3) and
`reEncrypt` (default false). The page has a control for each, and they deep
link: `#scenario=encrypted-nightly&share=25&capacity=100&nights=3&again=1`.

Phases: `attack`, one `night` per backup, then `full` (the night does not fit)
or `held`. Both end with the operator pausing the affected policy. At the
defaults stored goes 25, 51, 52, 53 TB and holds; with nightly re-encryption it
goes 25, 51, 77 and fills on night 3. Invariants
(`backend/tests/test_encrypted_scenario.py`): `stored = locked + ciphertext +
ordinary new data` on every step, the ratio stays below the pre-attack figure,
locked data never decreases, and no vault region or gap is lit.

### VERIFICATION notes (read 2026-12-12, through a summarising fetch)

- Dell KB 000064270: with encryption, a small change causes "the entire
  contents of the file to change"; preencrypted data is listed as a poor
  deduplication ratio, and its table gives low global (1x-4x) and local
  (1x-1.5x) compression for precompressed or encrypted data.
- Dell KB 000054303: at 100% no new data can be written, backups and
  replication may fail, and the file system can go read-only.
- Dell's PowerProtect Data Manager VM white paper: a non-L0 backup of a
  Changed Block Tracking virtual machine reads only the changes since the last
  backup. So the night after the attack is sized by what was rewritten.

Assumptions, not sourced: ciphertext is stored 1:1 (the worst end of Dell's
range); `share` is the part of the 100 TB estate rewritten as ciphertext;
capacity, night sizes (20 TB logical, 1 TB new) and hours are invented; the 25
TB of pre-attack restore points are under Retention Lock on the production
appliance; nightly re-encryption is a what-if. No detection threshold is
claimed. A client that sends whole files would send more over the network, but
unchanged segments would still deduplicate.

## Scenario: how long the air gap stays open (DCI-395)

`/#scenario=ten-gig-vault` and `/#scenario=big-change` play two traces from
`backend/app/replication.py`, whose times come from one division in
`backend/app/window.py`:

    T_open = U / (eta * B) + T_setup      exposure = T_open / 24 h
    U_max(W) = eta * B * (W - T_setup)

`U` is unique (deduplicated) data to send, `B` the link's line rate, `eta` the
share of it that carries data, `T_setup` the time to open, verify and close,
`W` the window. The main trace is untouched: it still moves its 25 TB in one
fixed hour, which the scenario states would need 55.6 Gb/s of useful rate.

| | value | from |
|---|---|---|
| First copy, 25 TB at 10 Gb/s | 6.17 h transfer, 6.26 h with setup | arithmetic |
| The same at 25 Gb/s | 2.47 h transfer | arithmetic |
| An ordinary day, 1 TB at 10 Gb/s | 889 s; 19.8 min with setup; 1.4% of the day (1.0% without setup) | arithmetic |
| One 1 h window at 10 Gb/s carries | 3.71 TB unique, about 74 TB written at 20:1 | arithmetic |
| Big change: 10% of the 100 TB estate | 11 TB to cross; 2.8 h if the sync runs to the end (11.7% of the day) | arithmetic |
| The same with the window held | 3.71 TB a day crosses; the vault is current again on day 3 | arithmetic |

- **Sourced (Dell's Cyber Recovery reference architecture, H18661.4, read
  2026-12-18):** the replication link is 10 Gb/s preferred and supported up to
  25 Gb/s; Cyber Recovery has "replication window enforcement that stops a
  sync operation if it runs longer than the replication window"; after the
  initial synchronization each sync copies only new and changed segments.
- **From the engine:** 25 TB stored after a month, 20 TB written and 1 TB
  kept a day, a 100 TB estate, 20:1.
- **Estimates, shown beside the result on the page:** 90% of the line rate
  carries data, 5 minutes of setup, a one-hour window, one sync a day, and
  rewritten data that deduplicates against nothing (the worst case). The twin
  also assumes a stopped sync's data is kept and the next sync continues; the
  page read does not say.
- The division is this twin's arithmetic, not Dell's sizing method.

`POST /api/lifecycle/window` takes `preset`, `linkGbps`, `eta`, `setupMin`,
`windowH`, `changePct` and `onOverrun` (`extend` or `stop`); the page offers
the link (10 or 25 Gb/s) and, on `big-change`, the overrun policy:
`#scenario=big-change&link=25&overrun=stop`. Invariants
(`backend/tests/test_window.py`, `test_replication_scenario.py`): `waiting =
stored - vault` on every step, `gap open = transfer + setup` on every sync, a
stopped sync is open for exactly the window and carries exactly `U_max`, the
gap is active on sync steps only, and a 512-case sweep of the inputs.

## The data path on the map (DCI-391)

On the lifecycle page `SiteView` also draws, from fields the trace already
sends: one arrow per hop of the story (faint until both of its ends, and the
gap if it crosses one, are active on a step whose phase moves that kind of
data), the line across the gap broken while it is closed, a written-over-kept
pair of bars in each Data Domain at one scale with the ratio under it, and a
padlock and "locked" on the vault from the `airgap` step on. The rules are in
`frontend/src/siteMarks.ts` and `frontend/test/siteMarks.test.ts` holds them
to the engine's trace (`test/fixtures/trace.json`). Without the `phase` prop
the map draws what it drew before, byte for byte
(`test/fixtures/siteview_plain.svg`; rewrite it with `node
test/makeSnapshot.mjs` only when the plain drawing is meant to change), so the
anatomy page and the tour are unchanged. `npm test` runs both files.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
