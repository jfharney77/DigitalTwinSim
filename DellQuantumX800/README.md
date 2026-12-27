# DellQuantumX800 — InfiniBand-fabric digital twin

Same architecture as the other twins in this repo, applied to the **NVIDIA
Quantum-X800 InfiniBand platform** (800 Gb/s XDR: Q3400 spine switches,
ConnectX-8 SuperNICs, SHARP v4) as Dell delivers it in IRSS racks — the
interconnect named in the **TACC Horizon** announcement (4,000 GPUs, one
million CPU cores, 300 PF).

The deliberate counterpart to `DellPowerSwitchSN6000/`. That twin's
Ethernet fabric must *prove* it never drops a packet — Ethernet drops by
default, so Spectrum-X earns losslessness with ECN, PFC, and adaptive
routing reacting in time, and the twin drives a congestion step to show
zero drops under stress. This twin inverts the premise: **lossless by
construction, not by vigilance.** A sender may not transmit until the
receiver has granted buffer credits, so `packetsSentWithoutCredit` is zero
not because the fabric caught itself but because the link layer cannot
express the violation. Two more architectural facts complete the story:
one **centralized subnet manager** maps the fabric and installs every
route before a byte moves — then leaves the data path — and **SHARP**
moves the all-reduce arithmetic into the switch ASICs, so raw traffic
falls while effective collective throughput rises.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{FabricView,AnatomyPage,
           CatalogPage,UseCasePage,FabricControls,FabricCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8029 background, frontend :5202
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8029`. Trace endpoint is
  `GET /api/fabric` returning `FabricResponse` (SN6000-twin style).

Key invariants (enforced in `backend/tests/`):

- **No packet is ever sent without a credit** — zero on every step, stated
  in the constructive form the Ethernet twin cannot claim.
- **The burst stalls senders instead of losing work** — the incast drives
  the hot link ≥95% and `stallMicrosPerSec` goes nonzero (the honest cost),
  on exactly that one step, while the collective keeps progressing.
- **The manager programs the fabric, then leaves the data path** — active
  in exactly the `discover` and `routes` phases, absent from every traffic
  step (the Exascale-MDS / PowerFlex-coordinator move).
- **Routes are installed before any traffic** — programmed, not converged.
- **SHARP moves the math into the fabric** — `fabricTbps` strictly falls
  while `allreduceGbps` strictly rises when the switches start computing.
- **Route computation is the longest stage** (unique max `cycleCost`).
- **The credit ledger on the links agrees with the counters**
  (`tests/test_link_states.py`, `FabricState.linkStates`): a waiting sender
  has no credit; senders wait only in `burst`, on exactly the step
  `stallMicrosPerSec` is nonzero; the busiest link's `loadPercent` equals
  `peakLinkPercent`; every link joins two real regions in adjacent tiers and
  covers the drawn mesh once; the ledger is empty before `credits` and every
  meter is full when credits are granted; the burst empties exactly one
  rack's meter and holds the spine links into its leaf; nothing waits in
  `steady`; and the spine links carry less in `sharp` than in `collective`
  while `allreduceGbps` is higher.
- **The ledger added nothing to what was there** (`tests/test_trace_pin.py`):
  every field a step had before `linkStates` is pinned by digest, in the
  engine and as served at all five reading levels.
- **Geometry carries the lesson** — tiers vertically ordered; the subnet
  manager drawn smaller than every fabric block and strictly beside the
  tree, because no data ever passes through it.

Referenced by `CustomerSetup/TACC-Horizon/` as the sourced fabric block
(previously stood in for by the SN6000's catalog InfiniBand option).
Cross-references: `DellPowerSwitchSN6000/` (the Ethernet fork of the same
decision), `DellPowerEdgeXE9712/`/`DellPowerEdgeXE9680/` (the NVLink
domains this fabric joins), `DellIR7000/` (the liquid loop the liquid-cooled
Q3400-LD plugs into; NVIDIA also ships an air-cooled Q3400-RA), and `DellExascale/` (the other central-brain-off-the-data-path
architecture in this repo).

## The credit ledger on the map

From the `credits` step on, the fabric page and the tour draw the trace's
`linkStates` on the mesh (`FabricView.tsx`, optional `links` prop; without it
the mesh is the plain thin lines it was). A link's width is
`0.25 + 0.9 * loadPercent / 100` map units and its tone steps through the
shared palette with load. Each link has a meter above its receiving end
showing the free credits there; an empty meter is outlined in the error token
with a "0" beside it. A link whose sender is waiting is dashed, with a pause
mark at the sender and dashes that walk slowly back toward it (no motion
under `prefers-reduced-motion`). Outside the burst a meter is drawn only on a
link that touches a lit block.

Under the burst three meters read zero, not one: the receiving rack's, and
the two on the spine links into its leaf. That is the backpressure the
mechanism works by. The rack's buffer is full, so its leaf cannot drain, so
the leaf's own buffers fill and it grants the spines no credit. The rack's
link still runs at the peak, spending each credit as it returns, so it is not
drawn as waiting.

## When SHARP pays, and who gets a tree (DCI-358)

`backend/app/collective.py` (pure) costs one all-reduce three ways: a ring,
recursive halving-doubling, and SHARP's streaming aggregation in the switches.
`GET /api/collective` serves it and the When SHARP pays page (`#collective`)
draws it. For large messages SHARP is about 2 times faster than the best the
endpoints can do (the limit is 2.03); on 64 KiB messages it is 12 times
faster at 512 endpoints and 16 times at 4,096. The page also gives the
switches' aggregation trees to jobs by trying every choice, beside two greedy
rules that each lose in one example (by 47.6% and 55.9%).

The fabric trace is not changed. Its typed 1,600 and 2,900 Gb/s are read
against the model: the ratio fits only 3 to 9 endpoints, and the rates need
about four ports in parallel, so the page reads them as a sum over a node's
ports.

Sourced (NVIDIA, read 2026-12-18): 144 ports of 800 Gb/s; the largest
streaming message, 1,073,741,792 bytes; the 16,384-byte default threshold; one
streaming flow per HCA rail. Estimates: every latency, the 95% payload share,
the GPU's 3 TB/s add, the four ports per node. Not published: trees per
switch for the Q3400, so the capacities are teaching values.

`tools/collective_tables.py` is a second implementation that shares no code
with the backend and adds a discrete-event simulation;
`tests/test_collective.py` compares the two. The model, its assumptions, what
would falsify it and where the catalog spec's numbers did not hold are in
[`spec_collective.md`](spec_collective.md).

## Credits from cable length (DCI-250)

`backend/app/creditloop.py` (pure) works out how much credit a busy link keeps
on loan: rate × round trip, where the round trip is 2 × length × 4.9 ns/m plus
200 ns. `GET /api/creditloop` serves it for 1 m to 2 km, the Cable length page
(`#cable`) shows it, and the tour has a beat on it (`credits-cross-the-cable`).
The ledger's `creditFill` now comes from the same sum and the `linkClasses`
lengths on the anatomy, in place of a typed "half at full load". Spine meters
keep about the values they had and rack meters read fuller. No verdict changed:
nothing is sent without a credit, and only the burst makes senders wait.

Invariants (`tests/test_creditloop.py`): the seven-row table; the ceiling is
the line rate exactly while the buffer covers the round trip (to just under
80 m here); held share rises with length; a spine link holds more than a rack
link at equal load; every non-empty meter equals the formula.

- **Published**: the 800 Gb/s port rate. **Physics, approximate**: 4.9 ns/m.
- **Estimates**: the 200 ns of processing, the 96 KiB buffer (chosen so a 30 m
  link holds about half), and the lengths, 30 m spine to leaf and 3 m leaf to
  rack. A web search on 2026-12-15 found no NVIDIA figure for Q3400 buffer size,
  port latency or maximum reach; the manual itself was not opened.
- **Left out**: virtual lanes, the 64-byte credit unit and packet size.

## When the subnet manager dies

`GET /api/fabric?scenario=manager-lost` (and `manager-lost-no-standby`), ids
from `GET /api/scenarios`; `#scenario=<id>` on the fabric page, `&step=N` to
link a step. `backend/app/scenarios.py` is pure like the engine. The healthy
trace is unchanged; the map gained an idle standby manager block.

The order: the manager dies and no traffic counter moves; a spine link fails
(3 of 12 rack flows wait); the switches steer around it without a manager
(0 stranded, but one spine into rack 2 saturates); a rack-3 port resets and
cannot be activated (6 of 12 stranded); then the standby takes over, sweeps and
repairs the tables, or, with no standby, the job stays hung.

Two departures from the obvious story. A single dead link does not strand
traffic until a manager returns, because NVIDIA's switches can repair it
themselves; what waits for a manager is the returned port and the tables. And a
standby notices within about 40 seconds (UFM's polling defaults), so both
faults land inside that window.

- **Read**: UFM's subnet manager defaults (10 s poll, 4 failures) and the UFM
  appliance HA page. The SHIELD / fast link fault recovery behaviour is from
  search excerpts of NVIDIA's bring-up procedure; the page did not open.
- **Assumed**: that fast link fault recovery is enabled on this fabric (UFM's
  default leaves it to the routing engine) and applies to Quantum-X800 as to
  earlier generations; that a port which comes back waits for the manager to
  activate it (the InfiniBand port-state model this trace already states).
- **Illustrative**: every time and rate, and the twelve flows.
- **Not established**: that Dell delivers this platform with a UFM appliance
  standby pair; how long a UFM HA cluster failover takes; sweep time.
- The twin shows the fabric, not the collective library, which would likely
  time out and abort.

## Sourced, illustrative, unpublished

- **Sourced**: the product facts the twin already cited before the ledger
  was drawn (the anatomy's source list, mirrored in `sources.json`): the
  Quantum-X800 platform, UFM, SHARP, the Q3400 manual and the TACC Horizon
  pages. The ledger adds no product fact and cites nothing new; those pages
  were not reread for it.
- **Illustrative** (written for the lesson, and labelled so in the UI or the
  copy): every timing and capacity in the trace (`elapsedSeconds`,
  `fabricTbps`, `peakLinkPercent`, `stallMicrosPerSec`, `allreduceGbps`), and
  **every per-link number in `linkStates`**. The per-link values are derived
  in `engine.py` from the topology and each step's totals: a spine link's
  load is the step's `fabricTbps` times 16/9 percent per Tb/s (so the
  `collective` step's 36 Tb/s puts every spine link at its 64% peak), a
  rack's link carries `peakLinkPercent`, free credits fall
  linearly with load and with cable length (see DCI-250 above), and under the burst the two held spine links share
  what the hot link drains while the rest share the remaining traffic. Which
  rack receives the incast (the third) is a choice, not a fact. The legend
  under the map says the per-link loads and credit levels are illustrative.
- **Unpublished**: per-link utilisation, buffer sizes and credit counts for
  this fabric. Nothing here should be read as a measurement of one.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, product family and part type. One candidate was read and declined; `images.json` records which and why. Nothing else openly licensed shows this product, so the tour keeps the schematic.
