# DellPowerProtect — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellPowerProtect — data-protection digital twin (twelfth component)

Same architecture, applied to **Dell PowerProtect Data Domain** (the purpose-built backup appliance; the all-flash DD9910F was unveiled at Dell Technologies World in May 2025) + **PowerProtect Cyber Recovery** (air-gapped vault) + **CyberSense** (ML integrity analytics, which Dell now brands Cyber Detect for PowerProtect). The twist: the subject is a **data path across two sites**, so — like the CloudIQ twin — the "anatomy" is a left→right map (production estate → air gap → vault) and the "power-on" trace is the **lifecycle of the data itself**: backed up, deduplicated, replicated through a briefly-open gap, locked immutable, scanned, attacked, recovered. Closes a loop the PowerMax twin opened (its cyber-resiliency vault use case is concretely this architecture). See `DellPowerProtect/README.md`. Grounded in Dell's PowerProtect product pages, the 2025 all-flash announcement, and the Data Domain family data sheet.

```
DellPowerProtect/backend/   app/{models,anatomy,engine,catalog,usecases,main}.py + tests/
DellPowerProtect/frontend/  src/{api,types}.ts, App.tsx, components/{SiteView,AnatomyPage,CatalogPage,UseCasePage,LifecycleControls,LifecycleCounters}.tsx
DellPowerProtect/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellPowerProtect/scripts/start_all.sh` (backend :8010 background, frontend :5183 foreground). Stop: `./DellPowerProtect/scripts/stop_all.sh`.
- Backend tests: `cd DellPowerProtect/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellPowerProtect/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8010`. Trace endpoint is `GET /api/lifecycle` returning `LifecycleResponse`.

Key points beyond the chassis-twin pattern:

- **Data-path model shapes** (`models.py`): `SiteAnatomy` / `SiteRegion` / **`LifecycleState`**. `RegionKind` is protection-specific: `workload · backup · appliance · gap · analytics · recovery · mgmt` — `test_anatomy.py` asserts `kinds == EXPECTED_KINDS`, exactly two `appliance` regions **drawn identical in size** (the vault's power is reachability, not hardware), one gap/analytics/recovery/backup, ≥2 workloads, and that **every vault region lies strictly right of the gap and every production region strictly left**. `LifecycleState` carries `logicalTb` / `storedTb` (dedupe's arithmetic) and `elapsedHours`.
- **Lifecycle trace** (`engine.py`, pure — AST-checked): phase order `idle→backup→dedupe→replicate→airgap→scan→attack→recover→restored` never regresses. Signature invariants (`test_engine.py`): **dedupe economics** — `stored_tb <= logical_tb` always, logical monotonic, ratio ≥10:1 from the dedupe phase on; **air-gap discipline** — the `gap` region is active in `replicate` and `recover` and *exactly* those two phases (both opened from the vault side); **the attack cannot reach the vault** — at the `attack` step no vault region (`dd-vault`/`cybersense`/`recovery-host`) and no gap is active while production's blast radius is; **the vaulted copy is sealed strictly before the attack**; **the CyberSense scan is the single longest stage** (`cycleCost` max); and recovery is driven from the vault side (vault + clean room + gap + prod appliance all active).
- **Catalog (9 categories) and use cases (3) are backend data**: appliances (All-Flash / DD9910 / DD3410), DDOS software (variable-length dedupe, DD Boost, Data Invulnerability Architecture), immutability & hardening (Retention Lock Compliance, root of trust), Cyber Recovery vault (software, operational air gap, clean room), CyberSense analytics + forensics, backup software (PPDM + third-party ecosystem), replication & cloud tiering, estate integration (PowerStore/PowerMax direct backup, CloudIQ AIOps), resilience services. Use cases: hospital ransomware vault, bank compliance + cyber resilience, 40 branch offices into one vault.
- Copy spells out data-protection vocabulary (deduplication, DD Boost, MTree, Retention Lock/WORM, operational air gap, CyberSense, clean room, RPO/RTO, DDOS, Cloud Tier, ROBO) on first use; anatomy page carries Dell `sources`. Only visual is the self-contained, credited schematic `frontend/public/powerprotect-vault.svg`. Capacities/ratios/timings are illustrative.
- **Failure scenarios** (both served beside the happy path, which must stay byte-identical): `cleaning-gc` (`app/cleaning.py`) and `encrypted-nightly` (`app/encrypted.py`, with `POST /api/lifecycle/encrypted` for non-default share, capacity, nights and re-encryption; its prose interpolates those, so every number in a novice or expert variant must also be in the standard text). See the README.
