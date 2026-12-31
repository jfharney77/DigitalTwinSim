# DellCyberDetect — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellCyberDetect — ransomware-detection digital twin (seventeenth component)

Same architecture, applied to **Dell Cyber Detect** — machine-learning ransomware detection running directly against snapshots on primary storage, inspecting data at the **byte level** rather than reasoning about metadata, file activity, or signatures (content analysis by Index Engines; Dell quotes 99.99% accuracy, from a June 2024 ESG report commissioned by Index Engines, across 7,500+ ransomware variants; sold as Cyber Detect for Storage, with the vault's CyberSense renamed Cyber Detect for PowerProtect; PowerStore since July 2026, PowerMax reported with PowerMaxOS 10.5 in November 2026; not announced for PowerScale or as a standalone Data Domain placement). The companion to the PowerProtect twin: that one models the isolated vault and answers "will a copy survive?", and this one answers the question isolation leaves open — *which copy?* See `DellCyberDetect/README.md`.

```
DellCyberDetect/backend/   app/{models,anatomy,engine,catalog,usecases,main}.py + tests/
DellCyberDetect/frontend/  src/{api,types}.ts, App.tsx, components/{TimelineView,AnatomyPage,CatalogPage,UseCasePage,DetectControls,DetectCounters}.tsx
DellCyberDetect/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellCyberDetect/scripts/start_all.sh` (backend :8019 background, frontend :5192 foreground). Stop: `./DellCyberDetect/scripts/stop_all.sh`.
- Backend tests: `cd DellCyberDetect/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellCyberDetect/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8019`. Trace endpoint is `GET /api/detect` returning `DetectResponse`.

Key points beyond the chassis-twin pattern:

- **Detection model shapes** (`models.py`): `DetectAnatomy` / `DetectRegion` / **`DetectState`**. `RegionKind` is detection-specific: `array · snapshot · inspect · classifier · models · verdict · recovery` — `test_anatomy.py` asserts `kinds == EXPECTED_KINDS`, seven uniformly-drawn snapshots, and exactly one of every other kind. `DetectState` carries `snapshotsCorrupted`, `contentConfidencePercent`, **`metadataAlerts`** (exists to be zero) and **`lastCleanSnapshot`** (`-1` until the verdict — the deliverable).
- **The first adversarial twin in this repo.** Every other twin's invariant holds because the system is working; here `metadataAlerts == 0` holds because the system is being *fooled*. `test_metadata_detection_is_blind_while_corruption_spreads` asserts both halves — corruption demonstrably present *and* alerts at zero — because silence proves nothing unless damage is happening.
- **Detection trace** (`engine.py`, pure — AST-checked): phase order `clean→intrusion→encrypt→blind→inspect→classify→verdict→recover→restored` never regresses. Other signature invariants: **confidence comes only from reading content** (zero until inspection has run); **the deliverable is a date, not an alert** (`lastCleanSnapshot` unset before the verdict, named after); **the named copy is actually clean** — strictly older than the first corrupted snapshot, since a false negative here is somebody restoring the attack from a copy the product certified; **no verdict without evidence**; **recovery uses the copy the verdict named**; **content inspection is the longest stage** (unique max `cycleCost` — reading every byte is expensive and that expense *is* the product).
- **Geometry carries the lesson** (`anatomy.py`, stylized 100×58): unlike every other map here, the middle band is an axis of **time** — seven snapshots left to right, oldest to newest, pinned by `test_the_middle_band_is_a_timeline` (uniform size, one row, strictly increasing x). `test_evidence_sits_above_conclusion` puts inspection/classifier/corpus above verdict/recovery, mirroring the engine's ordering constraint in space.
- **`TimelineView.tsx` takes a `revealed` prop** — corrupted snapshots are drawn identically to clean ones until content analysis has run. Pausing on the blind step shows a timeline the viewer genuinely cannot read, which is the administrator's actual position. Marking corruption early would quietly undo the whole lesson; keep this behavior if you touch the component.
- **Catalog (8 categories) and use cases (3)**: where detection runs (primary array / backup appliance / inside the vault — placement first, because it sets how early an answer is possible), detection method, the trained model and its error budget (the false negative is the expensive error), what the analysis produces, snapshot frequency and retention (if dwell time exceeds retention there is no clean copy to find), immutability and isolation, estate coverage, operations. Use cases: a manufacturer choosing between last night and last month, a bank that must prove when it started, a hospital for which the over-cautious month-old restore is not clinically viable.
- Copy spells out cyber-recovery vocabulary (dwell time, entropy, false negative, immutability, RPO, forensic report) on first use, and labels the 99.99% figure as Dell's own. Cross-references PowerProtect (the vault half — the two are designed to be read together), PowerStore/PowerMax (where it runs), and CloudIQ (getting the verdict to a human). Counts/timings illustrative.
