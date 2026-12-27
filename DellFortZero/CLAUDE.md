# DellFortZero — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellFortZero — zero-trust digital twin (eighteenth component)

Same architecture, applied to **Dell Project Fort Zero** — Dell's turnkey zero-trust private cloud, which in April 2025 completed the US Department of Defense's assessment for **Target Level** validation as a sovereign, on-premises deployment, tested against sophisticated attack. See `DellFortZero/README.md`.

```
DellFortZero/backend/   app/{models,anatomy,engine,catalog,usecases,main}.py + tests/
DellFortZero/frontend/  src/{api,types}.ts, App.tsx, components/{PillarView,AnatomyPage,CatalogPage,UseCasePage,AccessControls,AccessCounters}.tsx
DellFortZero/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellFortZero/scripts/start_all.sh` (backend :8022 background, frontend :5195 foreground). Stop: `./DellFortZero/scripts/stop_all.sh`.
- Backend tests: `cd DellFortZero/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellFortZero/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8022`. Trace endpoint is `GET /api/access` returning `AccessResponse`.

Key points beyond the chassis-twin pattern:

- **This twin inverts the repo's dominant idiom.** Every other map here carries its lesson in a *boundary* — the Pro Max Plus PCIe strip, the PowerProtect air gap, the PowerFlex gap between client and node bands. Fort Zero carries its lesson in the absence of one, and `test_nothing_is_drawn_as_a_perimeter` caps every region at 40% of the map's width and height so no shape can act as an enclosure. There is a centre and no inside.
- **Zero-trust model shapes** (`models.py`): `ZeroTrustMap` / `Pillar` / **`AccessState`** (named `Map`/`Pillar` rather than `Anatomy`/`Region` for the same reason the iDRAC twin uses `SubsystemMap`/`Block` — the subject is a decision architecture, not an object). `RegionKind` is the **US DoD reference architecture's seven pillars** plus the policy engine: `identity · device · network · workload · data · visibility · automation · policy`. `AccessState` carries `resourcesReachable`, `trustScore`, `verifications`, `trustTtlSeconds`, and **`implicitTrustGrants`**, which exists to be zero.
- **Access trace** (`engine.py`, pure — AST-checked): phase order `idle→request→verify→context→decide→grant→monitor→expire→breach→contained` never regresses. Signature invariants: **nothing is ever trusted implicitly**; **network location never authorizes** (the `context` step considers the network pillar and still reaches zero resources — in a perimeter model that step *is* the authorization); **the breach reaches nothing**, with `test_the_breach_is_actually_inside` checking the attacker genuinely holds the position a perimeter would have honoured, so the claim is tested rather than asserted; **verification is continuous, not once**; **trust is a lease, not a property** (a grant carries a TTL, and outside a grant there is no lease at all); **least privilege is literal** (≤1 resource, ever); **all seven pillars feed the decision** (the model is an architecture, not a menu — a gap in any pillar is a route around all of them); **the policy engine is consulted on every active step**; and **continuous monitoring is the longest stage** — the honest location of zero trust's cost is not the login, it is the never stopping.
- **Geometry** (`anatomy.py`, stylized 100×72): seven co-equal pillars around a central policy engine. `test_the_pillars_are_co_equal` requires all seven identical in size (a diagram making one larger would be arguing with the reference architecture — the policy engine matches them too, since it decides *using* the pillars rather than outranking them), and `test_the_policy_engine_is_the_centre` puts the decision point closer to the map centre than anything else. `PillarView.tsx` derives spokes from each pillar to the policy engine and lights them only when both ends are active, so the `decide` step visibly draws on all seven at once. Do **not** add a ring or enclosing shape for visual tidiness; it would reverse the argument.
- **Catalog (8 categories) and use cases (3)**: the categories are the DoD's pillars rather than a product line, and there is deliberately no perimeter category. Use cases: a sovereign environment that must assume it is already breached, a manufacturer whose suppliers need access but not trust, and an enterprise whose perimeter stopped existing years ago. The catalog is honest about the two ways adoptions actually fail — policy-engine latency (people route around it and the exceptions become permanent) and alert volume (more alerts than anyone reviews converts a security control into a compliance artefact).
- Copy spells out zero-trust vocabulary (policy decision/enforcement point, microsegmentation, lateral movement, least privilege, posture, SIEM/SOAR, Target Level) on first use. Cross-references iDRAC (hardware root of trust), PowerProtect (isolation) and Cyber Detect (integrity) as the three distinct questions people confuse: who may reach data, does a copy survive, and is the copy intact. Scores/counts/timings illustrative.
