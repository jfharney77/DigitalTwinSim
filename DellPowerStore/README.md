# Dell PowerStore — inside the box

A digital-twin web app for the Dell PowerStore all-NVMe storage appliance,
following the same pattern as `GPU/` and `DellPowerEdgeR760/`: a pure FastAPI
engine that emits the bring-up sequence as data, and a React/Vite frontend
(Dell clean-design skin) that plays it back.

Written for a technically skilled reader who is new to the product: what's
inside the 2U enclosure (two active-active controller nodes sharing a 25-slot
NVMe drive bay), what happens between connecting AC and serving I/O — there is
no power button — what can be configured into it, and what real deployments
look like.

## Run

```bash
./DellPowerStore/scripts/start_all.sh    # backend :8002 (background) + frontend :5175 (foreground)
./DellPowerStore/scripts/stop_all.sh     # stop both
```

Backend tests: `cd DellPowerStore/backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd DellPowerStore/frontend && npm run build`

Vite proxies `/api` → `http://localhost:8002`, so open http://localhost:5175.
Ports are offset from the GPU app (8000/5173) and the R760 app (8001/5174) so
all three can run at once.

## Pages

- **Power-on** — play the AC-to-serving-I/O trace; enclosure regions light up
  per step (PSUs → BBU vault self-test → both nodes boot PowerStoreOS →
  NVMe/NVRAM discovery → cluster handshake → data services → online).
- **Inside the chassis** (`#anatomy`) — annotated top-down floorplan of the
  base enclosure with real product photos; hover/click for what each block
  does (drive bay, NVRAM, the mirror-image Node A / Node B canisters).
- **Components & options** (`#components`) — the configuration menu:
  appliance tiers (500T–9200T), NVMe drives, NVRAM, expansion shelves,
  clustering, I/O modules, mezzanine cards, power, PowerStoreOS software,
  management, protection, rack hardware.
- **Use cases** (`#usecases`) — VMware storage consolidation, database
  consolidation, edge block + file, each with a resolvable build sheet.

## Write-burst lab (use-case page)

The power-on trace says a write is acknowledged from the mirrored NVRAM drives
and destaged "off the latency path". `backend/app/writeburst.py` is a pure
fluid model of the cache that shows where that stops being true (DCI-135):
level `x`, capacity `C`, burst rate `λ`, destage rate
`μ = min(drive write rate × reduction ratio, reduction throughput × nodes)`,
and `dx/dt = a(x) − μ` with the admitted rate `a` throttled from `λ` to `μ`
between a high-water mark and full. `GET /api/writeburst?rate=&length=&level=`
answers one burst for three kinds of data, with both nodes serving and with
one; the lab sits under the build sheet on `#usecases`.

| Data | Reduction | μ (GB/s) | Reaches high-water | Free burst C/(λ − μ) | Host rate after | Drain from full |
|---|---|---|---|---|---|---|
| Encrypted or pre-compressed | 1:1 | 3 | 4.0 s | 5.3 s | 3 GB/s | 5.3 s |
| Mixed files | 2:1 | 6 | never | unlimited | 6 GB/s | never full |
| Database at the guarantee | 5:1 | 8 (reduction cap) | never | unlimited | 6 GB/s | never full |

That is a 6 GB/s burst. Over 60 s the 1:1 case acknowledges 196 GB of the
360 GB offered. With one node out the reduction cap halves to 4 GB/s and the
5:1 burst fills in 8 s; the acknowledgement path does not change, which is
what the failure scenario below shows.

Every constant is an estimate and the page badges each one: 16 GB usable
cache, high-water at 12 GB, 3 GB/s physical to the capacity drives, 4 GB/s
logical of reduction per node. Dell's Hardware Information Guide was opened on
2026-12-10 (Rev. A13) and says what the NVRAM drives are for, where they sit
and how many there are, with no capacity and no rate. White papers H18149 and
H18157 and the Gen 2 spec sheet returned HTTP 403 on that date and were not
read for this lab. The watermark throttle is the twin's illustration;
PowerStoreOS flow control is not public. "Never fills at 5:1" holds for these
rates only.

`tests/test_writeburst.py` checks the closed forms against a fixed-step
integrator to 10⁻⁶, that the level never passes `C`, that the host rate is
continuous at the high-water mark, that the excess admitted after it is
`C − H`, the table above, and that the power-on and failover answers are
unchanged. The dial positions are listed in `frontend/static.json` so the
hosted build has every answer.

## Drive failure tolerance planner (components page)

Step 9 of the trace names one choice made at initialization: survive one drive
failure or two. `backend/app/resiliency.py` (pure, TI-139) prices it, served
by `GET /api/resiliency?drives=&tolerance=1|2` and drawn under "Drive failure
tolerance" on `#components`. A combination the appliance cannot take is a 422
that names the rule.

    usable = (drives - spare) / drives * k / (k + p)

| Tolerance | Stripe | From drives | Basis |
|---|---|---|---|
| One | 4+1 | 6 | width read (third party); minimum unconfirmed |
| One | 8+1 | 10 | read (third party; Dell H18241.4 for ten drives) |
| Two | 4+2 | 7 | read (third-party summary) |
| Two | 8+2 | 11 | **unconfirmed**: search summary only |
| Two | 16+2 | 19 | read (third-party summary; H18241.4 advises nineteen) |

One drive's worth of spare per resiliency set (25 drives single, 50 double).
The table stops at 21 data drives. It excludes metadata, data reduction,
formatting, later expansion and the QLC models. Dell's platform white paper
(H18149) and current planning guide returned HTTP 403 on 2026-12-12 and were
not read. ESG (2022) puts equal capacity at "18 or more" drives in a
resiliency group; this table reaches it at 19 including the spare.

## Failure scenario: node A fails

The sim page has a scenario picker. `#scenario=node-loss-failover` plays a
second pure trace (`backend/app/failover.py`) that starts from a serving
array, not from AC, and composes with the other deep links
(`#scenario=node-loss-failover&phase=degraded`). It is served by the same
endpoint, `GET /api/poweron?scenario=node-loss-failover`; `GET /api/scenarios`
lists the traces. With no `scenario` the power-on response is byte-identical
to before, and `tests/test_failover.py` pins that.

Phases: `online → fault → failover → degraded → rejoin → resync → rebalance →
restored`. Node A stops; hosts retry on their active/non-optimized paths to
node B (ALUA for SCSI, ANA for NVMe-oF); node B takes over node A's resources
and serves every volume at roughly double its load; node A reboots (the
longest stage), rejoins over the interconnect, catches up, and block volumes
fail back by themselves.

What the tests assert because the failure happened:

- **Zero acknowledged writes lost**, on every step. The hero counter exists to
  be zero, and the failure is checked to be real (all of node A's compute and
  ports down, one node serving) so the zero means something.
- **Writes stay mirrored while single-node.** The write cache is a mirrored
  pair of NVRAM drives in the shared, dual-ported front bay, not memory inside
  a node. Node B still commits every write to two devices before it
  acknowledges, with no fallback to write-through, and each BBU powers one
  drive of every pair, so vaulting on AC loss is still covered. This is the
  1000-through-9200 design; the PowerStore 500 has no NVRAM drives (it caches
  writes in node DRAM and vaults to the M.2 boot module) and the trace does
  not model it. The scenario's `basis` and the degraded step say so.
- **I/O never stops**: a bounded dip at the fault, back to the full rate
  before the degraded phase, paid for in node B's headroom.
- **Rejoin precedes rebalance**: node A is a member again and caught up
  strictly before any volume moves back.

Behaviour follows Dell's white papers H18157 (Clustering and High
Availability) and H18149 (Introduction to the Platform), cited in the scenario
data. Every second, watt and percentage is illustrative: Dell publishes no
block failover time. The `resync` step is this twin's reading of the public
documents, and its prose says so. Down regions are drawn in the shared error
colour with a dashed outline. The guided tour stays on the power-on trace.

See `initial_spec.md` for architecture, data models, and invariants.
