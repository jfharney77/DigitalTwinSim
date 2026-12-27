# PhysicsResilience — security & resilience timeline simulator

Sixth app of the physics suite (`physics_specs/05-security-resilience.md`,
plan in `physics_specs/BUILD_PLAN.md`). One Archetype-E timeline engine
(tick = one sim-hour, the scrubber is the UI's centre) with four
defensive personalities.

**Hard scope boundary (spec 05, test-enforced):** these simulators teach
defensive architecture only. The "attack" is an abstract scripted event
— a corruption rate and a timestamp. No exploit content, no technique
detail, no offensive realism. `test_scope_boundary_is_stated_and_abstract`
and `test_scenarios_stay_inside_the_scope_boundary` keep it that way.

- **PowerProtect** — the incident corrupts every repository copy and
  cannot touch a copy already in the vault (asserted), but the sync does
  not inspect what it takes in (see below); RTO = decision hours +
  TB ÷ restore-throughput — 200 TB at 1 GB/s is a days-scale affair,
  computed by the validation panel before anything goes wrong.
- **Cyber Detect** — the ROC knob: latency = base ÷ sensitivity, false
  alarms ∝ sensitivity at 3 h each. Detection names the last clean
  point; blindness restores the newest (corrupt) copy first and roughly
  doubles RTO — both branches compared in tests.
- **MDR** — blast radius = rate × time-to-contain. The 2 a.m. Saturday
  incident waits ~54 h for an in-house desk and ~15 min for a 24/7
  SOC; alert fatigue is the 1/(1−ρ) queue wearing a SIEM's clothes.
- **Fort Zero** — the access-graph mode: a perimeter compromise floods
  ~90% of assets, zero trust caps it at grants ÷ segments; friction is
  priced (9 vs 1 checks/session) and least privilege decays without
  reviews.

## The vault copies what it is given (TI-092)

An air gap isolates copies; it does not inspect them.

- At each sync the vault takes the newest repository copy, clean or not, and
  only if it is newer than the vault's newest. No shelf holds a copy twice.
- An incident unnoticed for longer than `retention × max(sync, backup)` hours
  leaves no clean vault copy. The validation panel states that number of days.
- When detection fires, the sync is suspended (logged, `syncSuspended`) until
  recovery, and then resumes with copies made after it. **This is a modelling
  choice of this simulator**, not a documented product behaviour. A manual
  Contain does not suspend it.
- A blind restore pulls the newest vault copy, which may be corrupt, and pays
  the failed-restore penalty.
- **Not confirmed from a source:** that replication into a real cyber vault
  carries whatever production wrote and that analysis runs inside the vault
  afterwards. A web search summary agrees; the Dell pages returned 403 and
  were not read, so none is cited.

## The map: copies on shelves, and a gate (DCI-056)

The repository and the vault each draw one tile per retained copy, on a
shelf with one slot per `retention_copies`, newest at the right: solid
when clean, hatched with a cross when corrupt, a dashed outline for a
slot not yet filled. A corrupt tile can appear on the vault's shelf. Under each shelf is the age of its newest clean
copy, which is the RPO a restore from that side would realise. The air
gap is a gate whose two leaves part only in a vault-sync hour, with a
ring that empties as the next sync approaches; in an hour when a copy
crosses, an arrow runs from the newest repository tile to the vault's
shelf. With no vault there is no gate.

The engine emits what the drawing needs and nothing else changes:
`repo_shelf` and `vault_shelf` (lists of `{age_h, intact}`, oldest
first), `next_sync_in_h` (0 in the sync hour, -1 with no vault), `retention_copies`, `sync_suspended` and `vault_copied`. `backend/tests/test_shelves.py` holds them to the
counts, the retention bound and the `gap` load on every tick of every
preset and guided scenario, and the property tests assert the same on
generated scenarios. The geometry is `frontend/src/shelf.ts`, pure and
tested by `npm test`. Past about 32 slots on the vault shelf (66 on the
repository's) a shelf collapses to one tile per state with a count.
When the repository's copies are marked bad the tiles turn hatched
newest first over three 150 ms frames inside that one tick, in the
frontend only, and not at all under `prefers-reduced-motion`.

## Restore order: the same pipe, spent in a different order (DCI-090)

By default the estate restores as one block and everything is back at the
end: 6 h deciding + 200 TB ÷ 1 GB/s = 61.6 h in `rto-surprise`. Setting
`config.systems` splits the estate into named systems, each with a size, a
cost for every hour it is down and the systems it `needs` first, and
`config.restoreOrder` picks how the one pipe is spent on them:

| Order | Identity | ERP | Email | Files | Analytics | Σ cost × hours back |
|---|---|---|---|---|---|---|
| One block | 61.6 | 61.6 | 61.6 | 61.6 | 61.6 | 3,693 |
| `largest-first` | 6.6 | 61.6 | 56.0 | 34.3 | 47.7 | 3,240 |
| `shared` (every job at once) | 6.6 | 28.8 | 37.1 | 61.6 | 47.1 | 1,848 |
| `as-planned` (most cost per pipe hour first) | 6.6 | 12.1 | 20.4 | 48.2 | 61.6 | 976 |

Hours are from the restore order. That is the guided scenario
`ordered-recovery` (preset `ordered`): the last system lands at 61.6 h under
every order, and the planned order costs 26% of one block.

- **The sizes and costs are illustrative inputs.** `cost_per_h` is a relative
  weight the reader sets ("units per hour"), not money and not data about any
  company. The page, the log, the plan (`weightsNote`) and the prose say so.
- **The rule.** `as-planned` is Smith's rule under precedence: among the
  systems whose `needs` are back, restore the one with the largest cost per
  hour ÷ pipe hours. It is optimal when every system hangs off one root, as in
  the preset. On a general dependency graph it can lose, so with eight systems
  or fewer the engine also tries every allowed order and the plan reports
  both (`greedyIsOptimal`, `bestOrder`, `bestWeightedDowntime`); the strip
  says when a cheaper order exists. Above eight it says the check was not run.
  At most 12 systems.
- **What the engine adds, and only when `systems` is set:** one scalar a tick,
  `recoveredWeightPct` (the share of the hourly cost that is back and clean),
  one `restorePlan` on the response (each system's hours, all four rows of the
  table, the brute-force check), and a log line as each system lands. No
  per-tick list. Every other number in the trace, and the summary, is the
  one-block run's. With `systems` unset the three keys are left off the wire
  and every answer is byte-identical to before.
- **A corrupt first restore** runs the order again from the penalty time.
  Nothing counts as back while the corrupt copy is being laid down.
- **Sizes that do not fill the estate** leave a zero-cost "Everything else"
  that still takes its pipe hours. A list that is larger than the estate, has
  a duplicate id, an unknown or circular `needs`, is refused with a 422.
- **Not modelled:** restoring from several targets at once. There is one
  pipe. A multi-pipe version is a follow-up.

Code: `backend/app/restore.py` (pure scheduler and brute force),
`simulate_with_plan` in `engine.py`, `frontend/src/restore.ts` and
`components/RestoreStrip.tsx`. Tests: `backend/tests/test_restore.py`, the
property tests, and `frontend/test/restore.test.mjs` against a fixture that
`backend/tests/test_frontend_fixture.py` keeps equal to the engine.

## Run

```
./scripts/start_all.sh     # backend :8036 background, frontend :5209 foreground
./scripts/stop_all.sh
```

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`
Frontend helper tests: `cd frontend && npm test`

## Companions

Narrated twins: `DellPowerProtect/` (:5183), `DellCyberDetect/`
(:5192), `DellFortZero/` (:5195). ObjectScale's WORM bucket in
`PhysicsStorage/` is this app's vault substrate; the sensitivity knob
rhymes with `PhysicsData/`'s anomaly detector on purpose.

## Graded labs

`#labs` opens three graded labs (`docs/LAB_PATTERN.md`; backend `app/labs.py`, routes `GET /api/labs` and `POST /api/labs/{id}/grade`, tests `tests/test_labs.py`). The learner builds the architecture with the ordinary controls and edits the incident script (each event's hour is editable in the Incident script panel); the pure engine runs it and a pure function grades the trace. On the static site the same Python grades in the browser.

| Lab | Difficulty | The lesson |
|---|---|---|
| `back-within-a-day` | 1 | Only a vaulted copy survives, the 24 h RTO is bought with the restore pipe, and the RPO follows the vault's sync cadence, not the backup cadence. |
| `slow-burn-on-a-budget` | 2 | In-house, the alert queue sets time-to-contain and sensitivity changes nothing; with 24/7 response the knob matters, and the false-alarm budget caps it at 7. |
| `two-am-whole-clock` | 3 | Onset to clean is one 30-hour clock shared by detection, response, decision and data movement; an hour of slack anywhere breaks it. |

Delivered work is `serviceRatePct`: the clean share of the estate averaged over the 336 h after onset, with restore hours, corrupted terabytes and out-of-run hours counted as zero, and a run with no incident scoring zero. It is an illustrative proxy, not an SLA. Every constraint (scripted onset, spread rate, no Contain button, estate size, run length) is a criterion measured from the trace. The scope boundary holds: the incident is an abstract rate and a timestamp, and `test_labs_stay_inside_the_scope_boundary` checks the lab prose at every reading level.

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.
