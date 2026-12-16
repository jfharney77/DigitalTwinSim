# DellPowerEdgeXE9785L — switchless 8-GPU AMD node digital twin

Same architecture as the other twins in this repo, applied to the **Dell
PowerEdge XE9785L**: a 3 OU direct-liquid-cooled node for Dell's IR7000 rack
with two AMD EPYC 9005 processors and eight AMD Instinct MI355X GPUs (288 GB
of HBM3E and up to 1,400 W each). Its air-cooled sibling, the XE9785, carries
the same GPUs in 10U. Dell announced both in May 2025 and said the XE9785L
was globally available on November 17, 2025.

The one idea: **no switch in the box.** Each MI355X has seven AMD Infinity
Fabric links, one wired straight to each of its seven peers, so the eight
GPUs form a full mesh of 28 point-to-point links and every pair is one hop
apart. It is the deliberate counterpoint to `DellPowerEdgeXE9680/`, where an
NVSwitch complex sits between the eight. The trade is the lesson: a pair
talking alone gets one 153.6 GB/s link, a seventh of the GPU's 1,075.2 GB/s,
where a switch gives any pair the full port; the mesh reaches full rate only
when every GPU talks to every other at once. The second lesson is capacity:
8 × 288 GB is about 2.3 TB of HBM in one node, so a model that elsewhere
needs a multi-node job (a 405B model at 16-bit is ~810 GB of weights) fits in
one.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{NodeView,AnatomyPage,
           CatalogPage,UseCasePage,PowerOnControls,PowerOnCounters,LevelControl}.tsx
           public/xe9785l-mesh.svg (self-made schematic, credited)
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8050 background, frontend :5223
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build` (install with
  `npm install --workspaces=false` so the repo-root lock is left alone).
- Vite proxies `/api` → `http://localhost:8050`. Trace endpoint is
  `GET /api/poweron` returning `PowerOnResponse`. Pages: `/` (trace),
  `#anatomy`, `#components`, `#usecases`, `#tour`, `#tour/<stepId>`, plus
  `#phase=<name>` / `#step=N` deep links.

Phases: `off → coolant → power → post → gpuinit → mesh → fabric → ready`.

Hero counters on `PowerOnState`: `linksTrained` (0 → 28, all or nothing),
`switchHops` (exists to be 0), `hbmGbOnline` (0 → 2,304), `powerWatts`
(0 → ~14 kW, illustrative), plus `pairGbps` / `gpuFabricGbps` (153.6 /
1,075.2 once the mesh is up, so the trade is on screen), `coolantLpm` and
`nicsUp` (0 → 8, one per GPU).

Key invariants (enforced in `backend/tests/`):

- **Every pair one hop, no switch** — the anatomy carries the 28 links as
  data; they cover every GPU pair exactly once, each GPU has seven, both
  ends of every link are GPUs, and no region kind is a switch. `switchHops`
  is 0 on every step and equals the switch count on the worst path through
  the drawn link graph (computed by BFS in the test).
- **The mesh is all or nothing** — `linksTrained` is 0 before `mesh` and
  exactly 28 after; it never grows when the node joins the cluster.
- **The trade is asserted** — once meshed, `gpuFabricGbps == 7 × pairGbps`
  and a pair gets strictly less than a GPU's total.
- **Liquid before silicon** — the `coolant` phase precedes the first watt,
  and every powered step has flow (the XE9712 twin's order).
- **HBM comes online at GPU init** as exactly 8 × 288 GB.
- **GPU init is the longest stage** (unique max `cycleCost`); power is
  monotonic with its largest jump there; the host boots before any GPU.
- **One NIC per GPU joins the fabric after the mesh**; coolant and residual
  fans run on every step where GPUs draw power; GPUs light in lockstep.
- **Geometry carries the lesson** — the GPUs sit on a ring, all equidistant
  from its centre (no GPU privileged), and no other region touches the GPU
  field: the centre where the XE9680 draws its NVSwitch is empty. `NodeView`
  draws the mesh from `anatomy.links`, dim until the trace trains it.

The narrated tour's signature step is `every-pair-one-hop`, pinned to the
`mesh` trace step.

Honest limits: the step order (mesh after GPU init, NICs after the mesh) is
the twin's drawing of inside-then-outside, not a hardware gate. "No switch"
means no switch between GPUs; host and NIC PCIe topology is drawn
schematically and not modelled. Wattages, flows and timings are
illustrative; link counts and bandwidths are AMD's; performance figures
(such as "up to 35x" inference) are vendor claims. Dell's spec sheet lists
"liquid cooled CPUs, GPUs, and NVLink Switches" in the XE9785L column, which
reads as a copy from the NVIDIA-based XE9780L beside it (the MI355X platform
has no NVLink switches); the twin follows AMD's datasheet. Rack density
differs by source: Dell's blog says up to 96 MI350-series GPUs per IR7000
rack, HotHardware's SC25 coverage says 128 in a "42U" rack.

Sources:

- Dell PowerEdge XE9785L product page — https://www.dell.com/en-us/shop/ipovw/poweredge-xe9785l
- Dell PowerEdge XE series AI spec sheet — https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe-ai-spec-sheet.pdf
- Dell press release, May 19, 2025 — https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2025~05~dell-technologies-fuels-enterprise-ai-innovation-with-infrastructure-solutions-and-services.htm
- Dell press release, Nov 17, 2025 — https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2025~11~dell-technologies-accelerates-enterprise-ai-with-powerful-automated-solutions.htm
- Dell blog, Powering AI with Dell and AMD — https://www.dell.com/en-us/blog/powering-ai-from-development-to-deployment-with-dell-and-amd/
- HotHardware — https://hothardware.com/news/dell-announces-poweredge-ai-servers
- AMD Instinct MI355X platform datasheet — https://www.amd.com/content/dam/amd/en/documents/instinct-tech-docs/product-briefs/amd-instinct-miI355x-platform-brochure.pdf

Cross-references: `DellPowerEdgeXE9680/` (the switched counterpoint),
`DellPowerEdgeXE9712/` (liquid before silicon, and a domain moved out to the
rack), `DellIR7000/` and `PhysicsCDU/` (the rack loop this node plugs into),
`DellIDRAC/` (the BMC lineage), and `DellProMaxPlus/` (capacity deciding
which models fit, at laptop scale).

- NVIDIA Fabric Manager user guide (read through a summary, 2026-12-12: H100/H200 partitions of 8, 4 and 2 GPUs keep all 18 NVLinks per GPU) — https://docs.nvidia.com/datacenter/tesla/fabric-manager-user-guide/index.html

## Sharing the node between jobs

The power-on page's "Jobs sharing the node" picker (8, 4+4, 4+2+2, 2+2+2+2)
tints each job's links. A job of k GPUs owns only the links among its members,
k - 1 per GPU: 460.8 GB/s in a job of four, 153.6 in a job of two, both
directions added. The XE9680's switched board keeps each GPU's full port
(a different GPU and vendor, so the panel compares shares). Assumed, not read:
no traffic is relayed through a GPU outside the job, and no other lane
allocation is set for partitions. This is bandwidth on offer, not job speed.

## Which mixture-of-experts skew the mesh punishes

`backend/app/alltoall.py` (DCI-270), served by `GET /api/alltoall` and drawn
under the power-on map (`#alltoall` scrolls to it). Each GPU holds 1 GB of
tokens (illustrative), a fraction s is skewed and the rest is uniform. The
mesh finishes when its fullest directed link does, at 76.8 GB/s; a
hypothetical switch with the same 537.6 GB/s each way per GPU finishes when
its busiest port does. The switch is not the XE9680's NVSwitch or any product.

| Skew | Hot pairs: mesh | Hot pairs: switch | Ratio | Hot expert: both |
|---|---|---|---|---|
| 0 | 1.63 ms | 1.63 ms | 1.00 | 1.63 ms |
| 0.10 | 2.77 ms | 1.65 ms | 1.68 | 2.77 ms |
| 0.25 | 4.48 ms | 1.69 ms | 2.66 | 4.48 ms |
| 0.50 | 7.32 ms | 1.74 ms | 4.20 | 7.32 ms |
| 1.00 | 13.02 ms | 1.86 ms | 7.00 | 13.02 ms |

Invariants in `tests/test_alltoall.py`: uniform traffic takes the same time on
both, a hot expert has a ratio of 1.00 at every skew, hot pairs reach 7.00 at
full skew while every GPU's sent and received bytes stay equal, and ratios do
not depend on the bytes held.

The link rate and count are AMD's, through the engine's constants. Halving the
two-way rate is this twin's arithmetic, and every time is an estimate with no
latency or protocol overhead. Relaying through a third GPU, which would narrow
the hot-pair gap, is not modelled.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and for the Instinct MI355X and MI300X accelerators. It holds no openly licensed photograph of this server, and no candidate for the accelerator could be confirmed, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
