# DellPowerSwitchSN6000 — AI-fabric digital twin (fourteenth component)

A digital twin of the **Dell PowerSwitch SN6000** series — NVIDIA
Spectrum-6 silicon, 800 Gb/s ports (two per 1.6 Tb/s cage; Dell's
announcement headlines the series as 1.6 Tb/s), 102.4 Tb/s per ASIC and up to
409.6 Tb/s of switching capacity and 2,048 breakout connections in the
four-ASIC SN6800-LD, with liquid cooling and co-packaged optics options, optimized for NVIDIA Spectrum-X Ethernet. Globally available from
July 2026.

The **fabric** pillar of the AI Factory quartet in this repo — compute
(XE9712), cooling (IR7000), data (Exascale), fabric (this). Unlike the
E3200 twin (one campus switch booting), the subject here is the *fabric*
several switches form.

## The one idea

An AI fabric's product is **what it refuses to do**. Ordinary Ethernet
drops packets when a buffer fills and lets senders retransmit. In
distributed training, where every GPU must finish the same all-reduce
before any can start the next step, one retransmission stalls the entire
fleet — so this fabric signals congestion early (ECN), pauses selectively
(PFC), and spreads flows across the alternate paths leaf/spine holds in
reserve. `droppedPackets` is zero on every step of the trace, including at
98% link utilization, and `test_engine.py` asserts it.

## What it shows

- **Fabric in motion** (`/`) — bring-up (power, link training, routing
  convergence) then a training step's all-reduce, the many-to-one traffic
  that overloads one spine downlink (a link with an alternate path, which is
  why routing can help; a last-hop incast is left to congestion control), and
  adaptive routing clearing it: 98% → 71% on the hot link while total
  throughput rises from 24 to 31 Tb/s. The panel shows what zero drops costs:
  ECN-marked packets and PFC pauses.
- **Inside the fabric** (`/#anatomy`) — leaf/spine topology with the mesh
  drawn from the region data: spines, leaves, GPU racks, optics, congestion
  control, cooling, management.
- **Components & options** (`/#components`) — switch platform, topology and
  oversubscription, lossless/congestion control, optics (CPO vs pluggable),
  endpoints and SuperNICs, collective acceleration, cooling, management,
  services.
- **Use cases** (`/#usecases`) — scale-out fabric for an eight-rack
  training cluster, storage fabric for a parallel file system, multi-tenant
  AI cloud.

## Run

```
./DellPowerSwitchSN6000/scripts/start_all.sh   # backend :8012, frontend :5185
./DellPowerSwitchSN6000/scripts/stop_all.sh
```

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`

## Key invariants (backend/tests/)

- Engine purity (AST-checked); the playback clock lives in `App.tsx`.
- Phase order `off→power→linktrain→topology→ready→collective→congestion→
  reroute→steady` never regresses.
- **Zero packet loss on every step** — the defining property.
- **Congestion is real**: the congestion step must drive the busiest link
  to ≥95%, so the lossless claim is actually tested.
- **Adaptive routing relieves without losing work**: after the reroute the
  hot link is cooler *and* total throughput has not fallen.
- No traffic before links train and routing converges; spine and leaf tiers
  light in lockstep during bring-up; any traffic crosses both tiers (two
  hops); link training is the longest stage.
- Anatomy: tiers vertically ordered (spines above leaves above endpoints),
  uniform sizing within each tier, matched leaf/endpoint counts.

Capacities and timings are illustrative, anchored to Dell's SN6000 spec
sheet and the 2026 AI Factory announcements (see anatomy `sources`).

## Failure scenario: the gray link

The healthy trace proves the fabric never discards a packet for want of
buffer. The second trace, `GET /api/fabric?scenario=gray-link` (listed by
`GET /api/scenarios`, deep link `/#scenario=gray-link`, which composes as
`/#scenario=gray-link&phase=blind`), is the failure that guarantee does not
cover. One leaf-to-spine optic degrades. Forward error correction hides the
first errors; then the errors outrun it, corrupt frames fail the frame check
at the receiving port, and the NICs retransmit. The link never goes down, so
link state reads 8 of 8 up while the all-reduce stretches from 120 ms to
205 ms. Per-link error counters (NIC RoCE retransmits, switch symbol errors)
name the port, an operator withdraws routing from the link so it leaves the
equal-cost group adaptive routing sprays across (the link stays up), then
shuts the port, the optic is replaced, and the link retrains.

Phases: `steady→degrade→blind→telemetry→steer→drain→replace→restored`. The
hero number is `collectiveMs`. `FabricState` gained only defaulted fields
(`sickLink`, `sickLinkStatus`, `sickLinkLocated`, `trafficSteered`,
`symbolErrorsPerSec`, `retransmitsPerSec`, `collectiveMs`, and since
DCI-033 `linkMarginDb`, `uncorrectableCodewordsPerSec`, `fecHistogramPerSec`,
`linkState`), and `tests/test_gray_link.py` pins the healthy trace to its
earlier hash over the original fields.

### Counts from margins (DCI-033)

No error count in the trace is typed. Each live step gives the sick link an
SNR margin over the FEC's design threshold (pre-FEC BER 2.4e-4), and
`twinkit.linkphy` (the model PhysicsFabric's gray link runs on; derivation
and sources in `PhysicsFabric/MODEL.md`) turns it into the corrected-symbol
count, the per-codeword correction histogram, the uncorrectable codewords,
the frame loss ratio, and the go-back-N goodput. The port is modelled as four 200 Gb/s PAM4 lanes (NVIDIA's SN6000 hardware
manual, <https://networking-docs.nvidia.com/sn6000hw/specifications>, read
2026-12-26) under RS(544,514) alone (assumed: the manual names no FEC mode) at
one margin, 4,158-byte frames and 122 frames in flight. Until 2026-12-26 it
was eight 100 Gb/s lanes; the switch changed no served number, because under
independent errors the cliff sits at the same margin whatever the lane rate,
and half the lanes at twice the codewords each count the same for the port
(`tests/test_gray_link.py` checks every step).

| Step | Margin | Corrected symbols/s (port) | Uncorrectable codewords/s | Policy | Frame loss | Fabric | All-reduce |
|---|---|---|---|---|---|---|---|
| steady, restored | +1.5 dB | ≈15.8 million | 0 | healthy | ≈3e-29 | 29 Tb/s | 120 ms |
| degrade | +0.5 dB | ≈95 million | 0 | watch | ≈6e-17 | 29 Tb/s | 120 ms |
| blind, telemetry, steer | −1.25 dB | ≈985 million | ≈124,000 | drain | ≈5.6e-3 | 17 Tb/s | 205 ms |

The hero number did not change: the blind steps' 17 Tb/s is now
`round(29 × goodput_gbn(−1.25 dB))`, and 205 ms follows from it as before.
That coupling charges the whole fabric the goodput of the gray member, on
the grounds that per-packet spraying puts every leaf-2 flow across it and
the all-reduce waits for its slowest flow; it is an approximation, and the
margins themselves are chosen (illustrative). Under selective repeat the
same loss would cost about 0.6%, not 40%. Both figures are the limit of no
reorder wait: a receiver that is told of a loss at once. With per-packet
spraying it cannot be, and the wait it needs changes both (see "The reorder
wait" below). The trace keeps the no-wait figures. Retransmits are the frame loss
ratio times the frames the link carries at its drawn load (about 55,000 a
second on the blind steps; it was a typed 1,400). The old counts (40 and
9,000 symbol errors a second) sat deep inside the region where RS(544,514)
corrects everything; a healthy port corrects millions a second, so the
early warning is the histogram's tail and the margin's trend, not a counter
leaving zero. Labelled limits: errors are independent (no DFE bursts, and
the 4-way codeword interleave 802.3dj adopted for 200 Gb/s lanes is not
modelled); the 200 Gb/s lane classes come from IEEE P802.3dj task force
motions and contributions read 2026-12-26, not the published standard.

### The margin forecast (DCI-033's prediction)

The spec asked for an extra trace step before the failure: the margin
trending down and a drain date while every light is green. A step at the
front would renumber every `#step=` link, tour stop and course stop, so the
prediction is served beside the trace instead: `GET /api/linkforecast`
(`app/linkforecast.py`), drawn by `ForecastPanel` on the gray-link scenario.
It is the 20 days before the trace's first step: a steady week at +1.5 dB,
then a straight drift of 0.05 dB a day to the degrade step's +0.5 dB, with
a ±0.03 dB daily temperature swing (all illustrative). Each hour the margin
is estimated from that hour's FEC histogram on one lane
(`linkphy.estimate_margin`), a one-week Theil–Sen line gives the slope, and
`linkphy.lane_state` turns margin and days-to-drain into a state.

| Day | Margin | Slope | Days to drain (0 dB) | State |
|---|---|---|---|---|
| 0 | +1.50 dB | 0 | not falling | healthy |
| 6 | +1.20 dB | −0.049 dB/day | 24.5 | watch |
| 20 | +0.50 dB | −0.050 dB/day | 10.0 | watch |

The lane goes to watch on day 6, two weeks before the trace starts and with
the margin 0.7 dB above the watch line, while uncorrectable codewords and
retransmits are zero on every day. The trace's own fall from +0.5 dB to
−1.25 dB is a step no trend can foretell; the forecast's job is to have the
link drained before that. The panel also compares the three lane classes in
`twinkit.linkphy` (8×100G, 4×200G RS-only, 4×200G with the Hamming(128,120)
inner code): same port counts and the same cliff in margin; the inner code
moves the line threshold to 4.85e-3, about 2.76 dB lower SNR. Derivation,
sources and deviations: `spec_lane_200g.md`.

What the tests hold, because the failure happened:

- `droppedPackets` is still zero. It counts congestion loss; corruption loss
  is counted separately as retransmits, because the cure is different.
- The sick link reports `up` and is unlocated on every blind step, while the
  damage is demonstrably present (all-reduce ≥1.5× baseline, retransmits
  nonzero, no link saturated). Both halves are asserted.
- Finding the link fixes nothing: throughput on the telemetry step equals
  the blind steps. It recovers at `steer` and not before.
- Steer precedes drain, so the shutdown costs no work, and the link's status
  sequence is exactly `up → admin-down → training → up` — it never goes down by
  itself.
- Seven uplinks are not eight: throughput stays below healthy until the
  repair, and never exceeds healthy capacity.
- The blind hunt is the unique longest stage.
- Every count on a live step is `twinkit.linkphy`'s at that step's margin,
  the blind steps' throughput is the go-back-N goodput at the gray margin,
  and the repaired link is back at the steady step's margin (so it still
  corrects millions of symbols a second).
- Symbol errors need a live link and retransmits need job traffic on it;
  the steer and drain steps show the management plane acting, because
  adaptive routing never leaves a corrupting link unprompted.

`FabricView.tsx` draws the sick link like the other seven until
`sickLinkLocated` is true, then in the diagram's error colour (`--core-hot`).
Keep that if you touch the component; marking the link early undoes the
lesson. Adaptive routing does not rescue the fabric unaided here, and the
prose says why: it selects paths by congestion, a corrupting link is not
congested, and per-packet spraying puts every flow through that leaf across
it.

Behaviour follows NVIDIA's Spectrum-X telemetry write-up (symbol errors
pinpointed on one spine port of Israel-1; disabling the port restored
bandwidth), NVIDIA's fabric-resiliency write-up (NCCL has no heavy error
recovery) and the SprayCheck paper on gray failures under adaptive routing.
NVIDIA's account disables the port directly; splitting the recovery into
"withdraw routing, then shut the port" is ordinary operator practice (RFC
8326), not something that write-up describes. Disabling adaptive routing on
the port would not drain it, since the port stays an equal-cost next hop
(Cumulus Linux ECMP documentation). A link that errs badly enough is taken
down by its own physical layer; the gray window modelled here sits below
that threshold. Each drawn uplink stands for a bundle of eight 800 Gb/s
links, so the gray optic is one member of leaf 2's bundle to spine 1: the
corruption behaves as drawn, but the recovery drains the whole drawn uplink
where an operator would shut the one erring port, which makes the capacity
dip from `steer` on a worst case. Step 0's text says so. The URLs ride on the scenario data. Rates, error counts and times are
illustrative. `PhysicsFabric/` has the same fault as a toggle with a dial.
The guided tour stays on the healthy trace.

## Per-link loads (DCI-291)

`GET /api/linkloads` gives every drawn leaf-spine line a load on the four
traffic steps of the healthy trace, and the map draws them: each line as
thick as its load, the two lines into leaf 2 as one bar beside rack 2 (142 %
of a link, split 98 / 44 under congestion and 71 / 71 after the reroute, the
same length both times), and PFC pause marks on the uplinks from leaves 1, 3
and 4 into spine 1. The loads are beside the trace, not in it, so
`/api/fabric` is byte-identical.

The shares are chosen, and `tests/test_linkloads.py` holds them to the trace:
the largest is `peak_link_percent`; the loads times 6.4 Tb/s a line sum to
`fabric_tbps` within 0.5 (281, 375, 484 and 453 % give 18.0, 24.0, 31.0 and
29.0 Tb/s); leaf 2's pair sums to 142 on both steps; pauses are on the three
other uplinks into spine 1 on the congestion step only. One line standing for
eight 800 Gb/s ports is an estimate: Dell states the port speed, not how many
ports a leaf bonds to a spine.

## The reorder wait (DCI-293)

`GET /api/spray` (and the Reorder wait panel) models what spraying costs the
receiver. Frames of one flow take both spines and arrive out of order, so a
gap is usually a late frame and the NIC waits a reorder timeout before it
calls it a loss. `twinkit/spray.py` computes that timeout from the two paths'
loads (M/D/1 queues) and what it then costs a real loss;
`spec_spray_reorder.md` has the derivation, the second implementation's
results (`tools/spray_check.py`) and the differences from the catalog spec.

| Step | Loads into rack 2 | Wait that leaves 1 frame in 100,000 late |
|---|---|---|
| collective | 62 / 34 | 0.52 µs |
| congestion | 98 / 44 | 11.86 µs (41.7 µs if a PFC pause runs its full 41.9 µs) |
| reroute | 71 / 71 | 0.69 µs |
| steady | 68 / 64 | 0.62 µs |
| gray link, blind | 41 / 41 | 0.28 µs |

On the gray link's blind steps the same 0.56 % frame loss keeps 59 % of the
link under go-back-N with no wait (the trace's 17 Tb/s), 30 % with the 11.86 µs
wait the congestion step needs (9 Tb/s, 387 ms), and under selective repeat
60 %, 97 % or 99.4 % at that wait with a window of 244, 512 or 1,024 frames.
Selective repeat with no wait keeps 99.4 % of the rate and still takes 36 %
longer over a 256-frame message.

Sourced: go-back-N and selective retransmission as the IRN paper describes
them, per-packet adaptive routing (NVIDIA's Cumulus Linux page), the pause
quantum. Options, never product claims: the timeout, the window cap, the
recovery policy; no public page read states them for a named NIC. Estimates:
pause length, the 256-frame message, the per-link loads, and the queue model.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).

## Failure scenario: the pause storm

`GET /api/fabric?scenario=pause-storm` (`#scenario=pause-storm`). One NIC in
rack 2 hangs and sends PFC pause without end. Pause spreads endpoint to leaf,
leaf to spine, spine to leaf, then leaf to rack, until all 12 drawn links are
held: 0 Tb/s, every link up, `droppedPackets` 0. The PFC watchdog (300 ms:
100 ms polls, 3 intervals) discards the hung port's packets, ignores its
pauses and cuts off that one port. `&watchdog=off` ends the trace stopped.

Invariants (`tests/test_pause_storm.py`): the spread is computed from the map's
adjacency and the traffic matrix `FLOWS`, never typed per step; racks 3 and 4
never send to the hung NIC and are stopped anyway; drops appear only when the
watchdog fires; the job that owns the hung NIC stays stalled until it is reset,
so throughput after the watchdog is job B's alone (15 of 29 Tb/s). The new
state fields are left off the wire at their defaults, so the healthy and
gray-link answers are unchanged.

- Sourced: the spread order and the watchdog's action (Guo et al., SIGCOMM
  2016, section 4.3, on a 2016 network of other switches); Cumulus Linux's
  watchdog timers and per-interface enable; SONiC's drop behaviour and
  off-by-default design.
- Illustrative: the two jobs and their rates, spread times, the 8 MB queue,
  late discards, the 840 s restart.
- Unpublished or not read: the watchdog's default and timers on Spectrum-6 as
  Dell ships it.
