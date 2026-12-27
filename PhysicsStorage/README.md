# PhysicsStorage — capacity & performance simulator

Third app of the physics suite (`physics_specs/02-storage-platforms.md`,
plan in `physics_specs/BUILD_PLAN.md`). One shared Archetype-B engine —
workload generator, the 1/(1−ρ) queueing knee, the raw → usable →
effective capacity ladder, rebuild races — parameterized into six
products. One sim-tick = one hour; capacity stories run for sim-months.

Per-product personalities, each pinned by tests:

- **PowerStore** — dual-controller ceiling; failover halves front-end
  capability and moves the knee left (degradation, never outage).
- **PowerMax** — component failures are decaying latency blips
  (`min_delivered_ratio > 0.99` under repeated kills); sync SRDF adds
  distance × 0.005 ms/km × 2 to writes (speed of light, the app's one
  non-estimate performance constant); async RPO = backlog ÷ link, grows
  under bursts, drains after.
- **PowerScale** — near-linear scale-out with a coordination tax;
  rebuild rate ∝ surviving nodes, so bigger clusters heal faster — the
  inversion of the controller array, asserted directly.
- **ObjectScale** — ms-class floor by design, the small-object metadata
  tax (−45% throughput), and WORM buckets whose delete events bounce.
- **PowerFlex** — aggregate = min(node ceilings, NIC bandwidth): the
  network is the array; rebuilds are minutes-class; add-nodes is a live
  event.
- **Exascale** (built last, composes the others) — partition one node
  pool among Lightning/file/object/block, automatic checkpoint
  stampedes, and the north-star instrument: **GPU idle due to data %**,
  PhysicsCompute's data-feed slider seen from the supply side.

## Flash write amplification (DCI-023)

An optional model (`Scenario.flash`, off by default so every earlier trace
is byte-identical): the live fraction of flash sets write amplification by
the FIFO log-cleaning closed form `x = e^(-(1-x)/alpha)`, `WA = 1/(1-x)`;
write cost relative to 50 % used lowers the ceiling for the write share of
the mix, so the knee arrives with no extra demand; and delivered writes
become flash wear (`host x protection x WA / reduction`). The derivation,
the garbage-collection simulation that checks it (`backend/app/gc_sim.py`),
sources, estimates and limits are in [`spec_flash_wear.md`](spec_flash_wear.md).
Guided scenario and lab: `same-load-fuller-array`. Over-provisioning and
rated P/E cycles are estimates and are dials on the Flash panel.

## The knee band (DCI-086)

Under the map's legend, `ProductView` draws the curve the lesson is about:
mean latency on a log axis against offered load. The solid line is the curve
for this hour's ceiling, the faint line is the same service time at the run's
highest ceiling with no rebuild penalty, the dashed vertical is the ceiling,
and the dot is this hour's demand and latency with the last 12 hours behind
it. When a controller fails the solid curve slides left and the dot, which has
not moved sideways, is on the wall. The flat, hatched stretch past 98% of the
ceiling is the model's clamp (`rho_clamp`), not a plateau in a real array, and
the drawing says so. Exascale's band is the whole system, not each pool.

The engine emits the factors of `latency_ms` so the curve sits under the dot:
`latency_ms == service_ms × queue_factor × rebuild_factor + added_ms` on every
online tick, to rounding (`backend/tests/test_knee.py`), with `rho_clamp`
beside them. Offline ticks emit zeros. The geometry is in
`frontend/src/kneeLayout.ts` (pure) and tested with `npm test` against frames
the backend test keeps current (`frontend/test/fixtures/knee.json`). The y
axis spans two decades above the service time, so its three ticks are 10
times apart and the rebuild penalty's taller wall still fits.

A scenario link may name an hour: `#scenario=controller-failover&h=30` opens
the scenario paused on hour 30.

## p99 from the queue (DCI-070)

By default p99 is 3 × the mean on every tick (`p99_multiplier`, an estimate).
A scenario may ask for it to be read off the queue instead:
`queue_tail: "pk"` (default `"fixed"`), with `service_scv`, the service
time's squared coefficient of variation c², from 0 to 1 (null is the
product's constant, `service_scv_<product>`, which is 1 for all six and
flagged as an estimate: no figure is sourced). The arithmetic and its
derivation are in `backend/app/tail.py`.

- The mean wait is Pollaczek–Khinchine. At c² = 1 the mean is the knee's
  `service/(1 − ρ)`, unchanged on every tick; below 1 the mean falls with it.
- A request waits with probability ρ, and a wait is taken as exponential with
  the rate that makes the mean right. Service is Gamma with shape 1/c². p99 is
  the closed form at c² = 0 and c² = 1 and bisection on the closed-form
  convolution between.
- At c² = 1 it is exact: p99 = ln 100 ≈ 4.605 × the mean at every load. At
  c² = 0, p99 over the mean climbs with load: 3.27 at 50% busy, 4.27 at 90%.
- The engine's other terms follow the mean's: the rebuild factor scales the
  quantile, the failover blip shifts it, and the SRDF round trip is paid by
  writes only, so it is a mixture. At 300 km with 30% writes the mean gains
  0.9 ms and p99 is past the 3 ms round trip.

**It is an approximation, and it does not err high everywhere.** Against the
exact M/D/1 queue (`tests/test_tail.py`, Erlang's series) the c² = 0 form
reads high by 2.6% at 90% busy, 5.3% at 80%, 13.3% at 50%, 18.0% at 20%,
never by more than 19%, and reads low below about 5% busy (10% low at 2%).
A seeded Lindley simulation of 2,000,000 requests per row checks the same
rows and three Gamma cases (`TAIL_SLOW=1`, about a minute). One queue stands
in for an array's many parallel ones, which overstates the tail.

No lab outcome depends on the switch: each reference solution passes and the
SRDF lab's start fails its p99 criterion under both models
(`test_no_lab_outcome_depends_on_the_tail_model`). At that start the peak p99
is 2.959 ms fixed and 3.294 ms from the queue; at its reference solution
0.231 ms and 0.354 ms.

On the page the Tail latency panel holds the switch, the c² dial, and p99
over the mean against utilization with this hour as the dot; the knee band
draws p99 as a dotted curve above the mean. `frontend/src/tail.ts` is a port
of `tail.py` for drawing, held to it by `npm test` against
`frontend/test/fixtures/tail.json`. A scenario link may ask for the model:
`#scenario=find-the-knee&h=47&tail=pk&c2=0`.

## PowerStore 3200Q: QLC flash (DCI-087)

`drive_class` gains `"qlc"`: NVMe flash at four bits per cell. It reads the
NVMe latency and ceilings, because Dell's blog of 2026-01-13 claims "the
same ultra-fast NVMe performance, sub-millisecond latency" as the TLC
models, and only the wear model differs: it uses `flash_pe_cycles_qlc`
(1,710) where every other flash class uses the TLC figure (3,000). Dell
publishes no endurance for the 3200Q's drives, so 1,710 is an estimate: the
Solidigm D5-P5430 30.72 TB QLC drive's rating ("Up to 0.57 DWPD (8K RW)",
5-year warranty, read 2026-12-10) put through the same rating relation the
TLC figure assumes. It is another maker's drive, and every QLC
configuration shows a warning that says so.

Two presets hold the same 768 TB raw: `powerstore-3200q-25x30` (the base
enclosure's 25 slots, 30.72 TB drives) and `powerstore-3200q-50x15` (50 ×
15.36 TB), each the other's A/B foil. The guided scenario
`fewer-bigger-drives` fails a drive at hour 24: the rebuild is
`drive_tb × 1000 GB` at the estimated 1.2 GB/s, 7.1 h against 3.6 h. The
ratio is exactly the drive-size ratio (the trace rounds each to 0.01 h);
the hours are estimates. Flash writes are `host × protection × WA ÷
reduction`, so Dell's 5:1 reduction leaves a fifth of the 1:1 wear. Explain
entry `qlc`. The twin's PowerStore ceiling is per appliance, so halving the
drive count does not change steady IOPS here: that matches Dell's claim and
hides any per-drive limit.

Limits: up to 93 drives per appliance, only on a PowerStore with QLC drives
(validation error elsewhere above 24; the schema stops at 93), and QLC
drives of 15.36 or 30.72 TB only. The 93 is page text from Dell's US
product page; the drive sizes, slot counts and 5:1 guarantee were in the
part of that page the fetch returned as a summary, and the spec sheet PDF
returned HTTP 403.

Open, not resolved:

- 25 base slots + 3 × 24 ENS24 slots is 97, against "Max drives: 93 per
  appliance". The slot counts were not read verbatim; the twin enforces 93.
- 5.90 PBe per appliance ÷ 5 is 1,180 TB usable: 83% of 93 × 15.36 TB raw
  but 41% of 93 × 30.72 TB. The page may predate the 30.72 TB drive. The
  blog's "2PBe in just 2U" implies about 400 TB usable from 768 TB raw
  (52%). The twin's RAID 6 overhead (25%) gives 576 TB usable and 2.88 PBe
  at 5:1 for the same 768 TB; that overhead is the twin's estimate, not
  Dell's raw-to-usable, which is unpublished.
- The 23% power-efficiency claim compares two QLC drive sizes in a full
  appliance; it is not watts per TB against TLC and the twin does not use
  it.

## Requests in flight (TI-142)

`Workload.outstanding` (0 = off, the open-loop demand dial, left off the wire)
is the number of requests the application keeps in flight. Each hour's demand
is then the throughput X that solves `X = N / R(X)` with the engine's own
latency (`backend/app/closedloop.py`): closed form `N·C / (C·s + N)` with
nothing added to the queue, bisection otherwise. States gain `littlesN`
(delivered × latency) and `pastClamp`.

- R is **not** clamped at `rho_clamp` here: a closed loop cannot pass the
  ceiling, and clamping would break Little's law. `pastClamp` flags the hours
  above 98%, where the drawing runs past the open-loop wall.
- Write bursts and Exascale's checkpoint stampede multiply open-loop demand, so
  they do nothing here; the log says so, and a lab that needs a burst does not
  count one. Exascale is solved on the whole system, not per pool.
- Mixed fixed-concurrency and open traffic is not modelled.
- SRDF/S is charged one round trip per write. **Assumption:** plain Fibre
  Channel SCSI writes take two; Dell's SiRT removes one, and whether a current
  PowerMax does so by default was not confirmed.
- With one in flight at 100 km, all writes: 1.065 ms, about 940 a second
  (about 15,300 at 0 km). Estimates from the app's constants.

Guided scenario `one-thread-commit-log`: N = 1, then 64 at hour 24, then twice
the node pairs at hour 48. While they rebalance (hours 48 to 50) throughput
dips about 4%; afterwards it is what it was.

## Run

```
./scripts/start_all.sh     # backend :8033 background, frontend :5206 foreground
./scripts/stop_all.sh
```

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`
Frontend unit tests: `cd frontend && npm test` (node --test)

## Companions

Narrated twins of the same machines: `DellPowerStore/` (:5175),
`DellPowerMax/` (:5178), `DellPowerScale/` (:5196), `DellPowerFlex/`
(:5189), `DellExascale/` (:5184). `PhysicsCompute/` (:5205) is the
demand side of the Exascale meta-sim's GPU-idle gauge.

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.
