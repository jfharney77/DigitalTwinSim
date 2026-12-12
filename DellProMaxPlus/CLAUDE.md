# DellProMaxPlus — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellProMaxPlus — on-device inference digital twin (fifteenth component)

Same architecture, applied to the **Dell Pro Max 16 Plus** with the **Qualcomm AI 100 PC Inference Card** — the first mobile workstation with an enterprise-grade *discrete* NPU (two AI-100 NPUs, 32 AI cores, ~450 TOPS INT8, and **64 GB of dedicated on-card AI memory**, 2 × 32 GB, one bank per NPU). Dell demonstrated the 109-billion-parameter Llama 4 Scout model generating text on it with no network. The twist versus every other accelerator twin here: those are stories about moving data fast, and this one is about refusing to move it. See `DellProMaxPlus/README.md`. Grounded in Dell's discrete-NPU blog and Pro Max Plus product brief, the Qualcomm Cloud AI SDK architecture docs, and arXiv 2507.00418.

```
DellProMaxPlus/backend/   app/{models,anatomy,engine,catalog,usecases,main}.py + tests/
DellProMaxPlus/frontend/  src/{api,types}.ts, App.tsx, components/{DeviceView,AnatomyPage,CatalogPage,UseCasePage,InferenceControls,InferenceCounters}.tsx
DellProMaxPlus/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellProMaxPlus/scripts/start_all.sh` (backend :8013 background, frontend :5186 foreground). Stop: `./DellProMaxPlus/scripts/stop_all.sh`.
- Backend tests: `cd DellProMaxPlus/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellProMaxPlus/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8013`. Trace endpoint is `GET /api/inference` returning `InferenceResponse`.

Key points beyond the chassis-twin pattern:

- **Inference-path model shapes** (`models.py`): `DeviceAnatomy` / `DeviceRegion` / **`InferenceState`**. `RegionKind` is inference-specific: `host · memory · storage · link · npu · aimemory · thermal · power · runtime` — `test_anatomy.py` asserts `kinds == EXPECTED_KINDS`, two identically-drawn NPUs, and exactly one of every other kind. `InferenceState` carries `weightsResidentGb`, `tokensPerSecond`, `npuWatts`, and **`linkGbps`**, which exists to be zero.
- **Inference trace** (`engine.py`, pure — AST-checked): phase order `off→compile→load→resident→prefill→decode→sustained→offline` never regresses. Signature invariants (`test_engine.py`): **the weights cross the link exactly once** — `linkGbps > 0` during the `load` phase and no other, the twin's reason for existing; **never evicted** — `weightsResidentGb` monotonic to 61 GB and pinned there (no paging is what makes the thousandth token as predictable as the first); **the host is idle during generation** — no `host`/`memory`/`storage` region active once tokens flow, the counterpart to Exascale's "metadata leaves the data path"; **sustained power never throttles** (within 10% of peak from first decode — the discrete-NPU claim versus a laptop GPU); **disconnecting the network changes nothing** (the final step is a deliberate non-event); and **model load is the longest stage** (unique max `cycleCost`, cost paid per model not per prompt).
- **Geometry carries the lesson** (`anatomy.py`, stylized 100×54 map built around one boundary): host CPU / system DRAM / NVMe on the left, a narrow PCIe strip in the middle, two AI-100s and the 64 GB pool on the right. `test_anatomy.py::test_the_boundary_is_drawn_and_the_sides_are_separate` pins every host-side region strictly left of the strip and every card-side region strictly right; the AI memory must span both NPUs and be the biggest block on the card, because capacity — not TOPS — decides which models run. `DeviceView.tsx` derives the dashed weights path from region *kinds*, and draws it heavy only while the link is busy.
- **Catalog (10 categories) and use cases (3)**: platform, discrete NPU card, host processor, system memory, model library, other accelerators (the 13-TOPS integrated NPU, and the workstation GPU, which is fitted instead of the card, not beside it — the honest contrast), toolchain (ONNX → hardware container, quantization, Dell Pro AI Studio), models that fit, thermal and power, deployment/security. Use cases: regulated case review on material that cannot leave the building, an agent dev loop with no metered API, and a disconnected field engineer.
- Copy spells out on-device-inference vocabulary (NPU, TOPS, FP16, quantization, ONNX, prefill/decode, KV cache, mixture-of-experts) on first use, and is explicit that the 64 GB / ~120B pairing means ~4-bit weight quantization (Dell's brief names MXINT4) — Dell's FP16 claim is about the arithmetic, not the storage, and only the storage decision makes the model fit. Cross-references the GPU twin (decode *is* its memory-bound roofline regime), the Alienware twin (laptop power path), and the datacenter quartet. Wattages/rates/timings illustrative.
- **Context that fits** (DCI-164): `app/context.py` (pure, closed forms) serves `GET /api/context`, drawn by `ContextPanel.tsx`. It never touches the trace. Full cache is the default because Qualcomm's public export code allocates one cache length per layer; `tests/test_context.py` pins the token counts and rates.
