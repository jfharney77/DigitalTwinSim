# DCI-038 DCQCN and PFC: a fluid model that says when incast pauses the fabric

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-05

## Summary

PhysicsFabric's lossless Ethernet personality (the SN6000 "AI Ethernet"
preset) turns overload into pauses with two hand-set constants:
`incast_concentration = 4.0` ("estimate — many senders, one receiver") and
`pause_spread_factor = 1.5` ("estimate — PFC head-of-line spreading"). Nothing
in the twin says *how many* senders it takes before Priority Flow Control
fires, why ECN marking does not stop it, or what makes it worse or better.
This item replaces those constants for the lossless personality with a
physically grounded congestion episode: RED/ECN marking at the egress queue,
DCQCN rate control at the senders (CNP interval, α, rate cut and recovery),
PFC XOFF and headroom at the ingress ports, and the resulting peak queue,
pause time and recovery. It is solved in closed form per step, so the engine
stays pure and tick-based, and it is checked by a small discrete simulation
in the tests.

The headline it teaches, worked out below: **at 400 Gb/s, each extra incast
sender adds about one CNP interval of line rate to the peak queue (τ·C ≈
2.5 MB at τ = 50 µs)**, because a DCQCN sender can halve its rate at most once
per CNP interval. So a shared buffer of tens of megabytes absorbs a 4-way
incast and pauses on a 16-way one, whatever Kmin and Kmax are set to. The
lever is the reaction time, not the marking thresholds.

## Motivation

- The twin's own README calls congestion "the storage app's 1/(1−ρ) knee, per
  link" and its lossless story "lossless RoCE swaps drops for spreading
  pauses", but the pause count is `excess_fraction * 1000 * pause_spread_factor`
  (`PhysicsFabric/backend/app/engine.py`, the `elif lossless:` branch). Pauses
  appear for any overload above ρ = 1 and never depend on the number of
  senders, the buffer, the link length or the congestion-control settings.
  That is the opposite of the real lesson, where PFC is a backstop that a
  well-tuned fabric rarely touches and a badly-sized one hits on every
  collective.
- `TWIN_IMPROVEMENTS.md` asks, under DellPowerSwitchSN6000, for a
  "Congestion micro-view" that draws queue depth, ECN marks and PFC pauses
  "driven by new per-step fields from the pure engine". Those fields do not
  exist anywhere. This item is the model that would produce them; it does
  not build that panel (which belongs to the narrated SN6000 twin).
- No DCQCN, CNP, RED profile, XOFF threshold or headroom term exists on either
  branch (searched `dcqcn`, `cnp`, `xoff`, `headroom`, `kmin`: no hits in any
  engine). The nearest items do not overlap: DCI-021 is InfiniBand credits
  (lossless by construction, no ECN), DCI-033 is the optical FEC cliff on a
  single link.

## Current state

All paths on `add-ai-factory-twins`; `main` has no PhysicsFabric.

- `PhysicsFabric/backend/app/engine.py`, `simulate(scenario)`: per step,
  `worst_util = worst_link_gbps / cfg.uplink_gbps`; for the incast pattern the
  hot link is `demand / leaves * incast_concentration / spines_alive`. Above
  ρ = 1 the lossless branch sets `delivered = demand * (1 - excess_fraction)`,
  `pauses = excess_fraction * 1000 * pause_spread_factor`, and latency is
  multiplied by `pause_spread_factor`.
- `PhysicsFabric/backend/app/constants.py`: `incast_concentration` (4.0),
  `pause_spread_factor` (1.5), `base_hop_us`, `rho_clamp`, `queue_onset`;
  all estimates. SN6000 preset in `presets.py`: `downlink_gbps=400`,
  `uplink_gbps=800`.
- `SimState.pause_events_s` is the only congestion-control output.
- `labs.py` has three graded labs; `non-blocking-minus-one` and
  `collectives-past-a-liar` read pause and goodput figures, so their pinned
  numbers move.

## Proposed design

### 1. The physics, in four parts

Symbols: C port rate (bytes/s), N incast senders each starting at line rate
(DCQCN starts flows at line rate), τ* feedback delay (marked packet to rate
cut: one RTT plus NIC processing), τ CNP interval (the receiver sends at most
one CNP per flow per τ), RED profile (Kmin, Kmax, Pmax), g the α gain, τ′ the
α timer, B the byte counter, T the rate-increase timer, F fast-recovery
stages, R_AI additive step.

**(a) ECN marking at the egress queue.** p(q) = 0 for q ≤ Kmin;
(q − Kmin)/(Kmax − Kmin)·Pmax for Kmin < q ≤ Kmax; 1 above Kmax.

**(b) DCQCN at the sender (Zhu et al., SIGCOMM 2015; fluid form from Zhu et
al., CoNEXT 2016).** On each CNP: R_T ← R_C, R_C ← R_C(1 − α/2),
α ← (1 − g)α + g. Without CNPs, α ← (1 − g)α every τ′, and the rate recovers
through F fast-recovery stages (R_C ← (R_T + R_C)/2 on each timer or byte
counter event), then additive and hyper increase. The fluid equations the
spec implements as the averaged model:

```
dq/dt   = N·R_C(t) − C                                   (q ≥ 0)
dα/dt   = (g/τ′)·[(1 − (1 − p(t−τ*))^(τ′·R_C(t−τ*))) − α]
dR_C/dt = −(R_C·α / 2τ)·(1 − (1 − p)^(τ·R_C))
          + ((R_T − R_C)/2)·R_C·[ p/((1 − p)^(−B) − 1) + p/((1 − p)^(−T·R_C) − 1) ]
dR_T/dt = −((R_T − R_C)/τ)·(1 − (1 − p)^(τ·R_C))
          + R_AI·R_C·[ (1 − p)^(F·B)·p/((1 − p)^(−B) − 1)
                     + (1 − p)^(F·T·R_C)·p/((1 − p)^(−T·R_C) − 1) ]
```

with p and R_C on the right evaluated at t − τ*, rates in packets per second
and B in packets. Each `p/((1 − p)^(−n) − 1)` term is the per-packet rate of
counter events and tends to 1/n as p → 0; the implementation must take that
limit explicitly.

**(c) The incast peak, in closed form.** Once the queue passes Kmax (a few
microseconds into an incast: Kmax/((N − 1)C)), every packet is marked, so
every flow receives a CNP every τ and halves its rate on each (α starts at 1
and stays there while every interval carries a mark). The first cut lands τ*
after marking starts. After k cuts each flow sends C·2^(−k), so the aggregate
falls below C after ⌈log₂ N⌉ cuts. Summing the overflow per interval:

```
q_peak ≈ (N − 1)·C·τ*  +  Kmax  +  τ·C·Σ_{k≥1, N·2^(−k) > 1} (N·2^(−k) − 1)
       = (N − 1)·C·τ* + Kmax + τ·C·(N − 1 − log₂ N)          for N a power of 2
```

The fluid model (b) averages the halving into a continuous decay
R(s) = C·e^(−s/2τ), which gives the softer
q_peak ≈ (N − 1)·C·τ* + Kmax + 2τ·C·[(N − 1) − ln N]. The two bracket the
truth; the engine uses the discrete form because a NIC really does cut
on each CNP, and the tests pin both.

**(d) PFC at the ingress ports.** In an N-to-1 incast the overflow is shared
across N ingress queues, so each holds about q/N. A port sends XOFF when its
share passes X_off and XON when it falls below X_on. To be lossless each port
must reserve headroom H for the bytes already in flight when the pause is
sent:

```
H = 2·C·(L / v)  +  2·MTU  +  C·t_resp
```

(L cable length, v ≈ 2×10⁸ m/s, t_resp the peer's PFC response time). With a
shared buffer B_sh and P lossless ports, X_off is bounded by
(B_sh − P·H)/P in the static case; the engine takes X_off as a constant with
that bound asserted. PFC fires in the step iff q_peak/N > X_off, and the
pause time is the time q/N spends above X_on, from the same piecewise
trajectory. Pause spreading upstream (what `pause_spread_factor` stands in
for) becomes the number of upstream ports paused: the N senders' leaf
uplinks, each for that pause time.

### 2. Worked numbers (computed while writing this spec)

C = 400 Gb/s (the SN6000 preset's downlink), 1 KB packets, τ* = 4 µs,
τ = 50 µs, Kmax = 200 KB. "Discrete" is the closed form (c), checked against
a 10 ns time-step simulation of per-CNP halving (agreement within 0.1 %);
"fluid" is the averaged closed form, checked against an Euler integration of
(b) with the published defaults (Kmin 5 KB, Pmax 1 %, g = 1/256, τ′ = 55 µs,
T = 55 µs, B = 10 MB, F = 5, R_AI = 40 Mb/s), agreement within 10 %.

| Senders N | Peak egress queue, discrete | Peak, fluid | Per ingress port (discrete ÷ N) |
|---|---|---|---|
| 2 | 0.40 MB | 1.9 MB | 0.20 MB |
| 4 | 3.3 MB | 8.9 MB | 0.83 MB |
| 8 | 11.6 MB | 26.2 MB | 1.45 MB |
| 16 | 30.7 MB | 64.3 MB | 1.92 MB |
| 32 | 71.4 MB | 144 MB | 2.23 MB |
| 64 | 155 MB | 307 MB | 2.43 MB |

Readings the twin should teach from this table:

- The per-sender cost is τ·C = 2.5 MB at 400 Gb/s and doubles at 800 Gb/s.
  Kmin and Kmax barely matter once N > 2: Kmax appears once, the reaction
  time appears N times.
- Headroom is small next to that. With L = 30 m, MTU 4 KB and an assumed
  t_resp of 1 µs: H = 15 KB + 8 KB + 50 KB ≈ 73 KB per port per lossless
  class, so headroom is not what runs out; the shared buffer is.
- Halving τ (a faster CNP cadence) roughly halves the peak; doubling the
  link speed doubles it. That is why faster fabrics lean on receiver-side or
  switch-side telemetry rather than end-to-end ECN alone.
- The integration also shows the cost after the incast: rates overshoot
  downwards (at N = 4 the flows are near 17 Gb/s each 5 ms later against a
  fair 100 Gb/s), because the CoNEXT fluid model has no hyper-increase
  stage. The spec keeps hyper increase out of v1 and says so in the Explain
  text, rather than inventing its constants.

Whether a 16-way incast pauses depends on the switch's shared buffer, which
this spec does not invent: Dell's SN6000 pages read for the existing twin give
no buffer size. The constant ships as an estimate with that stated, and the
lab copy talks in "senders until pause" ratios, not absolute megabytes.

### 3. Data model

New pydantic models in `PhysicsFabric/backend/app/models.py` (camelCase, no
ambiguous keys):

```python
class EcnProfile(BaseModel):
    kmin_kb: float = 5
    kmax_kb: float = 200
    pmax: float = 0.01

class DcqcnParams(BaseModel):
    cnp_interval_us: float = 50      # tau
    alpha_timer_us: float = 55       # tau-prime
    g: float = 1 / 256
    rate_timer_us: float = 55        # T
    byte_counter_mb: float = 10      # B
    fast_recovery_stages: int = 5    # F
    rai_mbps: float = 40
    feedback_delay_us: float = 4     # tau-star

class PfcParams(BaseModel):
    shared_buffer_mb: float          # estimate, flagged
    cable_m: float = 30
    mtu_bytes: int = 4096
    response_us: float = 1.0
    xon_fraction: float = 0.5        # X_on = xon_fraction * X_off

class CongestionEpisode(BaseModel):
    senders: int
    peak_queue_kb: float
    per_port_kb: float
    xoff_kb: float
    headroom_kb: float
    pfc_fired: bool
    pause_us: float
    ports_paused: int
    reaction_cuts: int               # ceil(log2 N)
    time_to_drain_us: float
```

`SimState` gains `episode: CongestionEpisode | None` (None when ρ ≤ 1 or the
personality is not lossless Ethernet) and keeps `pause_events_s`, now derived
from `episode`.

### 4. Algorithm

New pure module `PhysicsFabric/backend/app/rocecc.py`:

```python
def red_p(q_kb, ecn) -> float
def headroom_kb(c_gbps, pfc) -> float
def xoff_kb(c_gbps, ports, pfc) -> float          # asserts > 0
def incast_peak_kb(n, c_gbps, ecn, dcqcn) -> float           # closed form (c), discrete
def incast_peak_fluid_kb(n, c_gbps, ecn, dcqcn) -> float     # averaged form
def trajectory(n, c_gbps, ecn, dcqcn, t_end_us) -> list[tuple[float, float]]
    # piecewise-linear q(t) for the discrete model: exact breakpoints, no dt
def episode(n, c_gbps, ports, ecn, dcqcn, pfc) -> CongestionEpisode
```

`engine.simulate` calls `episode()` in the lossless branch with N taken from
the workload (the incast pattern gets an explicit `senders` field, default
chosen so the current preset's behaviour is close; the uniform pattern uses
the worst link's oversubscription as an effective N = ⌈ρ⌉). Delivered goodput
over the step subtracts the paused time; latency adds peak_queue/C on top of
the existing hop term. `incast_concentration` and `pause_spread_factor` are
deleted for the lossless personality and kept, untouched, for the others.

`backend/tests/check_dcqcn.py` (not run in CI by default; run by the
property test with a small N set) is a 10 ns discrete simulation of per-CNP
halving and an Euler integration of the fluid equations, used to verify the
closed forms.

## Implementation steps

1. Write `PhysicsFabric/spec_rocecc.md`: the equations above with sources
   (Zhu et al., "Congestion Control for Large-Scale RDMA Deployments",
   SIGCOMM 2015; Zhu et al., "ECN or Delay: Lessons Learnt from Analysis of
   DCQCN and TIMELY", CoNEXT 2016; IEEE 802.1Qbb for PFC). Re-read both
   papers for the exact default parameter values before pinning them; this
   spec's values are as recalled and are marked to check.
2. Write `rocecc.py` and `check_dcqcn.py`; pin the table above (discrete
   column exactly, fluid column within 10 %).
3. Add the models and the `episode` field; derive `pause_events_s` from it.
4. Wire the lossless branch; re-pin the engine tests that read pauses.
5. Re-grade the two labs that read pause or goodput figures; update their
   expected numbers and copy.
6. Add an Explain entry `dcqcn` (one paragraph and the closed form) and a
   `senders` control for the incast pattern in `BuildPanel.tsx`.
7. Add the "senders until pause" readout to `Instruments.tsx`.

## Acceptance criteria

- `incast_peak_kb` matches the discrete simulation within 0.1 % for N in
  {2, 4, 8, 16, 32, 64} and the fluid closed form matches the Euler
  integration within 10 %.
- Monotonic in N: peak queue and per-port share never fall as N rises.
- Scaling: doubling C doubles the peak; halving τ cuts the term in τ by half
  (asserted on the formula's parts).
- PFC fires iff per-port share > X_off; with `shared_buffer_mb` large enough
  no pauses occur for any N in the sweep, and with it tiny every N ≥ 2 pauses.
- Lossless invariant kept: drops are zero on every step of the lossless
  personality, under stress.
- The InfiniBand and lossy personalities' traces are byte-identical to today's.
- Root `pytest`, the frontend build and the PhysicsFabric smoke route pass.

## Effort estimate

XL, **Deep reasoning** (~400k to 700k tokens). The code is a few hundred
lines; the cost is in the derivation and its verification: reconciling the
fluid model with per-CNP behaviour, choosing which effects stay out (hyper
increase, multiple priorities, PFC storms across hops), checking every
default against the papers, and re-deriving three graded labs whose numbers
were built on the old constants. Expect several passes of simulate, compare,
re-derive.

## Risks

- The shared-buffer size is not published on the pages the twin cites. Keep
  it a flagged estimate and teach ratios, not megabytes.
- DCQCN's parameters vary by NIC generation and firmware. The twin should
  present them as "the published defaults" and expose τ as the one knob.
- The closed form assumes a synchronized incast (all senders start
  together at line rate). That is the worst case and the one collectives
  produce; staggered starts give smaller peaks, which the Explain text should
  say.
- Re-pinning labs changes graded outcomes learners may already have.

## Status history

- 2026-12-05: Proposed. Checked against `PhysicsFabric/` (engine, constants,
  presets, labs), `DellPowerSwitchSN6000/`, `TWIN_IMPROVEMENTS.md`,
  `future_enhancements/` and DCI-021 and DCI-033. The table was computed in
  this session with a discrete per-CNP simulation and an Euler integration of
  the fluid equations.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `PhysicsFabric/backend/app/rocecc.py`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built; default traces changed. Differs from this spec or still missing: Closed form is 10.5% off at two senders. Buffer, cable and response time are estimates.
