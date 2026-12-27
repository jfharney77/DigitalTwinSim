# DellFortZero — zero-trust digital twin (eighteenth component)

A digital twin of **Dell Project Fort Zero** — Dell's turnkey zero-trust
private cloud, which in April 2025 completed the US Department of Defense's
assessment for **Target Level** validation as a sovereign, on-premises
deployment, tested against sophisticated attack.

## The one idea

**There is no inside.**

Every other twin in this repo carries its lesson in a boundary. The Pro Max
Plus draws a PCIe strip and pins that weights cross it exactly once. The
PowerProtect twin draws an air gap and pins that the attack cannot cross it.
The PowerFlex twin draws a client band and a node band with nothing between
them. Boundaries are how architecture diagrams normally carry meaning — and
how security was historically designed: verify at the perimeter, then treat
what is behind it as trusted.

That model fails identically every time. An attacker who gets in once
inherits everything the inside was permitted to do, and moves sideways at
leisure, which is why breach reports so consistently describe weeks of
undetected lateral movement after a single phished credential.

Zero trust does not harden the perimeter. It deletes the concept. Every
request is ruled on individually against one resource, using identity,
device posture, network context, workload and data sensitivity together, and
the ruling expires. A request from the corporate network, on a managed
laptop, by an authenticated employee is granted nothing by any of those
facts — they are evidence a policy engine weighs.

So this twin's map is drawn with **no enclosing shape at all**, and
`test_anatomy.py` enforces that nothing in it is large enough to become one.

`implicitTrustGrants` is zero on every step — most pointedly at the breach,
which is the exact step where a perimeter model would have handed over the
estate.

## What it shows

- **One request** (`/`) — a single access request under continuous
  verification: identity and posture, network context gathered as *evidence*,
  a policy ruling drawing on all seven pillars, a least-privilege grant with
  an expiry, continuous monitoring, the lease running out — and then an
  attacker compromising a host inside the network and reaching nothing.
- **Inside the architecture** (`/#anatomy`) — the seven DoD pillars, all
  drawn the same size, around a central policy engine. No perimeter.
- **Components & options** (`/#components`) — policy decision and
  enforcement, identity, device, network, application and workload, data,
  visibility and analytics, automation and orchestration. The categories are
  the DoD's pillars, not a product line.
- **Use cases** (`/#usecases`) — a sovereign environment that must assume it
  is already breached, a manufacturer whose suppliers need access but not
  trust, and an enterprise whose perimeter stopped existing years ago.

## The two steps worth stepping through

**`context`** — network location is gathered, confidence rises to 72%, and
`resourcesReachable` is still zero. In a perimeter model that step *is* the
authorization.

**`breach`** — an attacker holds a genuine position inside the network, with
the network and visibility pillars registering them. Resources reachable:
zero. Not because the attack was blocked, but because being inside was never
worth anything.

## How long should a grant live? (the TTL planner)

The `grant` and `breach` steps carry a planner (`backend/app/ttl.py`, `GET` and
`POST /api/ttl`; the trace is unchanged): exposure of a stolen grant with and
without push revocation, the decision load it puts on the policy engine
(M/M/1), and how many renewals a synchronised morning takes to spread out.
Sessions (2,000), engine rate (50/s), detection delay (20 s) and jitter (10%)
are estimates; no published figure for Fort Zero's engine was found (web
search, 12 December 2026, result summaries only). The storm rule
`k >= S/(rho mu j T)` holds when each session draws its lifetime once; redrawn
at every renewal the spread grows with the square root of `k` and takes far
longer. `python -m tests.check_ttl` (not collected) checks the closed forms by
simulation; its largest error was 0.16%.

## When the policy engine goes down

`GET /api/access?scenario=engine-down` (`backend/app/scenarios.py`; page link
`/#scenario=engine-down`, `GET /api/scenarios` lists it). Six sessions hold
300 s leases issued 50 s apart. The engine stops: nothing new is issued, the
leases run out one by one (half gone at 150 s) and at 300 s nobody reaches
anything, with `implicitTrustGrants` still 0. Two endings: wait, and the
engine returns at 900 s and decides all six again; or `&bypass=true`, a
standing allow rule that admits the six on position alone, then the intruder's
host too (7 implicit grants), and stays in place after the engine is back.
The page also computes what two engines buy, `1-(1-a)^2` if their failures
are independent, and what a longer lifetime does: fewer sessions cut off by a
short outage, longer exposure of a stolen grant.

Failing closed is this twin's reading of zero trust. No published description
of Fort Zero's behaviour on engine failure, or of its redundancy, was found.
NIST SP 800-207 section 5.2 was read: it says an inaccessible policy engine or
administrator could stop an entire enterprise and that replication lowers the
risk without removing it. The DoD reference architecture was not read (the
download was refused). Assumed: the cohort, issue spacing, renewal at expiry,
no decision cache at enforcement points, a 15 minute outage and 0.999
availability per engine.

## Run

```
./DellFortZero/scripts/start_all.sh   # backend :8022, frontend :5195
./DellFortZero/scripts/stop_all.sh
```

`start_all.sh` creates the backend venv, installs dependencies, starts
uvicorn in the background (logs to `logs/backend.log`), and runs Vite in the
foreground — Ctrl-C stops both. Then open <http://localhost:5195>.

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`

Vite proxies `/api` → `http://localhost:8022`. If that port is taken, run
the backend elsewhere and point Vite at it:
`API_TARGET=http://localhost:8122 npm run dev`.

Trace endpoint is `GET /api/access`, returning `AccessResponse`;
`/api/anatomy`, `/api/catalog`, and `/api/usecases` follow the same shape as
the other twins.

## Key invariants (backend/tests/)

- Engine purity (AST-checked); the playback clock lives in `App.tsx`.
- Phase order
  `idle→request→verify→context→decide→grant→monitor→expire→breach→contained`
  never regresses.
- **Nothing is ever trusted implicitly** — `implicitTrustGrants == 0` on
  every step. The defining property.
- **Network location never authorizes** — the context step considers the
  network pillar and reaches zero resources; nothing is reachable before a
  decision.
- **The breach reaches nothing** — and `test_the_breach_is_actually_inside`
  checks the attacker genuinely holds the position a perimeter would have
  honoured, so the claim is tested rather than asserted.
- **Verification is continuous, not once** — the count climbs through the
  session and most steeply while access is live.
- **Trust is a lease, not a property** — a grant carries an expiry, and
  outside a grant there is no lease at all; at expiry confidence and
  reachability both return to zero.
- **Least privilege is literal** — at most one resource reachable, ever.
- **All seven pillars feed the decision** — the DoD model is an
  architecture, not a menu, and a gap in any pillar is a route around all of
  them.
- **The policy engine is consulted on every active step** — it is a decision
  point, not a gateway that steps aside once opened.
- **Continuous monitoring is the longest stage** (unique max `cycleCost`) —
  the honest location of zero trust's cost is not the login, it is the never
  stopping.
- Geometry: `test_nothing_is_drawn_as_a_perimeter` caps every region at 40%
  of the map's width and height; `test_the_pillars_are_co_equal` requires all
  seven identical in size (a diagram making one larger would be arguing with
  the reference architecture); `test_the_policy_engine_is_the_centre` puts
  the decision point closer to the map centre than anything else.

## Honesty notes

- Trust scores, verification counts, and timings are illustrative but
  plausible; favor a correct mental model over measured numbers (project
  scope guardrail).
- The DoD Target Level validation (April 2025) is Dell's stated achievement
  and is labelled as such. The pillar model is the DoD's reference
  architecture, not a Dell invention — that is why it is used here.
- The catalog is deliberately honest about the two ways adoptions fail:
  policy-engine latency (people route around it, and the exceptions become
  permanent) and alert volume (a system generating more alerts than anyone
  reviews has converted a security control into a compliance artefact).
- The only shipped visual is `frontend/public/fortzero-pillars.svg`, a
  self-contained schematic drawn for this project with an honest credit line
  — not a Dell product image.

## Sources

- [Dell achieves US DoD validation for zero-trust solution (April 2025)](https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2025~04~dell-technologies-achieves-us-department-of-defense-validation-for-zero-trust-solution.htm)
- [Dell — Zero Trust](https://www.dell.com/en-us/lp/dt/security-zero-trust)
- [Dell Technologies Project Fort Zero to transform security (May 2023)](https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2023~05~dell-technologies-project-fort-zero-to-transform-security.htm)
- [NIST SP 800-207, Zero Trust Architecture (August 2020), sections 2.1 and 5.2](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-207.pdf)
- [US DoD Zero Trust Strategy (pillars; Target and Advanced levels)](https://dodcio.defense.gov/Portals/0/Documents/Library/DoD-ZTStrategy.pdf)

## Photos

None. The subject is software or a service, and Wikimedia Commons, searched by product name on 2026-11-27, holds no openly licensed image of it. A photograph of some other hardware would not show the product, so the tour keeps the schematic (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).

## The lease and the evidence on the map (DCI-341)

The access trace's two counters that carry the lesson are drawn on the pillar
map. Nothing in the backend changed; `frontend/src/leaseGlyphs.ts` is a pure
helper and `PillarView` draws the overlays only when it is given the access
trace (the anatomy page, the tour and the engine-down scenario draw as
before, pinned by a snapshot recorded from the earlier component).

- **Confidence strip** beside the policy engine, filled to `trustScore`, with
  a notch where it rose and the pillars that joined since the last rise
  listed inside the engine: 45 (identity, device), 72 (network, visibility),
  88 (all seven). It is grey with a dashed outline while `resourcesReachable`
  is 0, so the `context` step reads "72% confident · nothing reachable". A
  dashed mark shows the confidence the grant was ruled at while a lease runs.
  The notches clear when the lease runs out.
- **Lease bar** in each pillar the grant step lights (identity, device,
  workload, data): the remaining `trustTtlSeconds` over the lifetime at the
  grant, with one tick per verification since the grant on the spent part.
  300 s and no ticks at `grant`, 120 s and 25 ticks at `monitor` (one every
  7.2 s over 180 s, the trace's own arithmetic), gone at `expire`. It is one
  grant, drawn where its evidence came from, and its label says so.
- **Breach badge** inside the network pillar at `breach` and `contained`:
  "inside, 0 reachable", the count read from the trace. No line leaves it.

No overlay is a boundary: `leaseGlyphs.test.ts` measures every box at every
step against the 40% cap `test_nothing_is_drawn_as_a_perimeter` sets for
regions, and checks each is inside one block or in the gap beside the engine.
The timings stay illustrative.
