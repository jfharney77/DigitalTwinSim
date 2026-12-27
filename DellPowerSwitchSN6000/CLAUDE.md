# DellPowerSwitchSN6000 — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellPowerSwitchSN6000 — AI-fabric digital twin (fourteenth component)

Same architecture, applied to the **Dell PowerSwitch SN6000** (NVIDIA Spectrum-6: 800 Gb/s ports, 1.6 Tb/s per twin-port cage, up to 409.6 Tb/s switching capacity, 2,048 breakout connections, liquid cooling and co-packaged optics options, Spectrum-X Ethernet; GA July 2026). The twist versus the E3200 twin: that one is a single campus switch booting via ONIE; this is the **fabric** several switches form — a leaf/spine topology joining GPU racks, picking up exactly where the XE9712's NVLink domain stops at the rack wall. See `DellPowerSwitchSN6000/README.md`. Grounded in Dell's SN6000 spec sheet and the March 2026 AI Factory announcement.

```
DellPowerSwitchSN6000/backend/   app/{models,anatomy,engine,catalog,usecases,main}.py + tests/
DellPowerSwitchSN6000/frontend/  src/{api,types}.ts, App.tsx, components/{FabricView,AnatomyPage,CatalogPage,UseCasePage,FabricControls,FabricCounters}.tsx
DellPowerSwitchSN6000/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellPowerSwitchSN6000/scripts/start_all.sh` (backend :8012 background, frontend :5185 foreground). Stop: `./DellPowerSwitchSN6000/scripts/stop_all.sh`.
- Backend tests: `cd DellPowerSwitchSN6000/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellPowerSwitchSN6000/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8012`. Trace endpoint is `GET /api/fabric` returning `FabricResponse`.

Key points beyond the chassis-twin pattern:

- **Fabric model shapes** (`models.py`): `FabricAnatomy` / `FabricRegion` / **`FabricState`**. `RegionKind` is topology-specific: `spine · leaf · endpoint · optics · telemetry · cooling · management` — `test_anatomy.py` asserts `kinds == EXPECTED_KINDS`, two spines, four leaves, four endpoints, matched leaf/endpoint counts, uniform sizing within each tier, and **tiers vertically ordered** (spines above leaves above endpoints — the geometry encodes the two-hop path). `FabricState` carries `fabricTbps`, `peakLinkPercent`, and **`droppedPackets`**, which exists to be zero.
- **Fabric trace** (`engine.py`, pure — AST-checked): phase order `off→power→linktrain→topology→ready→collective→congestion→reroute→steady` never regresses. Signature invariants (`test_engine.py`): **zero packet loss on every step** (the product claim, and this twin's reason for existing); **congestion is genuinely tested** — the congestion step must drive the busiest link ≥95%, so losslessness is proven under stress rather than asserted at idle; **adaptive routing relieves without losing work** — after the reroute the hot link is strictly cooler *and* `fabricTbps` has not fallen (98%@24 Tb/s → 71%@31 Tb/s); no traffic before links train and routing converges; spine and leaf tiers light in lockstep; any traffic crosses both tiers; **link training is the longest stage**.
- **`FabricView.tsx` derives the leaf/spine mesh from the region data** — every leaf drawn to every spine, plus each leaf down to its rack — so a bigger fabric stays data, not code. The mesh is the topology's whole point, so it must be visible.
- **Catalog (9 categories) and use cases (3)**: switch platform (SN6000 / Quantum-X800 InfiniBand), topology (leaf/spine, 1:1 non-blocking), lossless & congestion control (RoCE, ECN+PFC, adaptive routing), optics (co-packaged vs pluggable), endpoints & SuperNICs, collective acceleration (NCCL tuning; SHARP is labelled InfiniBand-only), switch cooling (liquid/air), fabric management (Enterprise SONiC / Cumulus Linux, validation), design services. Use cases: eight-rack training cluster fabric, storage fabric for the parallel file system, multi-tenant AI cloud.
- Copy spells out AI-networking vocabulary (leaf/spine, oversubscription, incast, RoCE, ECN, PFC, adaptive routing, CPO, SHARP, NCCL, SuperNIC) on first use. Capacities/timings illustrative.
- **Per-link loads and the reorder wait (DCI-291, DCI-293) are served beside the trace, never in it.** `app/linkloads.py` → `GET /api/linkloads` (loads chosen, held to the trace by four rules in `tests/test_linkloads.py`; `FabricView`'s optional `loads` prop draws them, and without it the map is unchanged). `app/reorder.py` → `GET /api/spray` on `twinkit/spray.py`; its default case (go-back-N, no wait) must return the gray trace's 17 Tb/s and 205 ms. The second implementation is `tools/spray_check.py` and the derivation and deviations are in `spec_spray_reorder.md`. The panel sends only `scenario`: every NIC choice is a preset case in the answer, so the hosted copy needs no backend. NIC timeout, window cap and policy are options, never claims about a product.
- **Lane rate and the margin forecast (DCI-033, 2026-12-26).** The gray link runs on `twinkit.linkphy.LANE_200G`, four lanes to an 800 Gb/s port; `tests/test_gray_link.py` holds that its counts equal the old 8×100G ones exactly. The spec's prediction step is `app/linkforecast.py` → `GET /api/linkforecast`, drawn by `ForecastPanel` on the gray-link scenario only; it is beside the trace so no `#step=`, tour or course stop moves. Derivation, sources and deviations: `spec_lane_200g.md`; second implementation `tools/linkphy_lanes_check.py`.
