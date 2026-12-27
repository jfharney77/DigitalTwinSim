# Slow drain from credits (DCI-148)

Derivations behind `backend/app/slowdrain.py` and `backend/app/credits_trace.py`.
Every closed form below is checked against a seeded frame-level simulation by
`scripts/slowdrain_tables.py` (21 rows, all within 3 % at 50 ms per row), and
`backend/tests/test_slowdrain.py` runs the same check at 20 ms.

The constant model (`SLOW_GBPS = 1`, `VICTIM_STALL_MICROS = 700_000`, full
recovery at quarantine) is still what `GET /api/fabric` serves, byte for byte.
The credit model is served by `GET /api/slowdrain?scenario=slow|stuck`.
Changing the nominal trace is the owner's decision.

## 1. Setting

A **credit pool** is a set of receive buffers whose credits are granted per
link or per virtual channel (VC), without knowing the destination of the next
frame: the buffers behind a switch F_Port, or an inter-switch or backplane VC.
Notation: `λ` line rate; `B` credits in a pool; flows `f` with demand `d_f`
and an ordered path of pools; slow destinations `j` with drain `r_j < d_j`.

**A1 (interleave).** Frames entering a pool are bound for each flow in
proportion to its offered rate. At the first hop this is the sender's
scheduler; at a VC it is the switch's arbiter. A1 is an assumption, not a
source; §6 shows what a different arbiter gives.

## 2. Lemma 1: the first hop

At an F_Port the switch returns an R_RDY when a buffer frees, before the
sender has chosen the next frame. A rule that held credits back for
slow-bound frames would need the destination of a frame not yet sent, so it
cannot exist. A rule acting after arrival can only hold the frame or discard
it (hold time). So at the first hop the only levers are hold, discard, and
the sender's own scheduling. Quarantine (a low-priority VC) acts on VCs past
the first hop and cannot separate flows that share the sender's port.

## 3. Theorem 1: coupling

Let pool `q` be full in steady state, which happens whenever some slow `j` in
it has `r_j < a_j` (frames for `j` arrive faster than they leave and nothing
else removes them). Over a window `T`:

- the pool is bounded, so frames entering = frames leaving + O(B);
- by A1 a fraction `a_j / A_q` of entries are bound for `j`, `A_q = Σ a_f`;
- frames for `j` leave at no more than `r_j`, and, the pool being full of
  them, at exactly `r_j` (the egress toward `j` is never idle for want of a
  frame).

So `R_q · a_j / A_q = r_j`, i.e. `R_q = A_q · r_j / a_j`, and every flow in the
pool is scaled by the same factor. With several slow destinations the
tightest binds: `s_q = min(1, min_j r_j / a_j)`.

The proof uses conservation and the entry fraction only. It does not say in
what order the pool is served, so it holds for FIFO (only the head may
leave) and for per-destination queues sharing the pool (VOQ) alike, and for
any `B ≥ 1`. The simulation agrees: at `r = 1` the victim gets 3.00 (FIFO, 8
credits), 2.99 (FIFO, 64), 3.00 (VOQ, 8 and 64).

With the engine's flows (h2 30, h3 10 through the PowerStore port, r = 1):
`s = 1/10`, the victim gets **3 Gb/s, not 9**, a stall of 900,000 µs/s. The
engine's 700,000 is what a drain of 3 Gb/s gives.

| Drain r (Gb/s) | Victim (Gb/s) | Stall (µs/s) |
|---|---|---|
| 0.5 | 1.5 | 950,000 |
| 1 (engine) | 3.0 | 900,000 |
| 2 | 6.0 | 800,000 |
| 3 | 9.0 | 700,000 (the engine's constant) |
| 5 | 15.0 | 500,000 |
| 10 | 30.0 | 0 |

## 4. More than one pool on a path

Back-pressure fills pools from the slow device backwards: the pool nearest
`j` fills first, and each pool before it fills once its outflow for `j` is
held to `r_j`. Every full pool on `j`'s path sees `j`'s *offered* rate `a_j`
(what the sender attempts), not its delivered rate, so each applies
`s = r_j / a_j`: a flow sharing two of `j`'s pools is scaled once, by the
tightest, not twice. A flow's rate is `d_f · min over its path of s_q`.

`a_j` is `j`'s demand times the tightest scale some *other* slow device puts
on its path. The spec proposed iterating `a ← d · min s(a)` and citing
Tarski; that map is antitone (`s = r/a` falls as `a` rises), not monotone,
so Tarski does not apply. What holds: with one slow destination per pool,
`a_j` for each slow flow depends only on other slow flows' pools, so the
iteration from `a = d` is exact after two rounds; in general the code runs at
most `|pools| · |slow| + 2` rounds and raises if the offered rates still move,
rather than claiming a bound it has not proved. Every case the twin serves
settles in two.

**Corollary (outstanding I/O).** If the sender keeps at most `k` frames
outstanding for `j` (queue depth × I/O size), and `k` is no more than the
slow device's own receive credits, every frame for `j` can sit in the
device's buffers and none waits in the shared pool: the victim is
unaffected (simulated 30.0 with `k = B = 8`, VOQ). The spec put the threshold
at the pool's `B`; with the device's own buffers counted it is the sum of the
two. At 32 outstanding 64 KiB reads, 993 frames, nothing self-limits
(simulated 3.0).

## 5. Regimes

- Fill time `B / (p·λ − r)`: 10.2 µs (8 credits), 40.9 µs (32) at 64G,
  `p = 0.25`, `r = 1`.
- Wait in a full FIFO pool `B / R_q` (Little): 34.4 µs (8) and 137.5 µs (32)
  at `R_q = 4 Gb/s`. Far below any hold time: slow drain discards nothing,
  which is the engine's "waiting is not losing".
- Stuck (`r = 0`): frames for `j` leave only by discard at the hold time `H`.
  Each lives exactly `H`, and with VOQ the pool is full of them, so by Little
  they are discarded at `B / H` per second (16 at `H = 500 ms`, 36.4 at 220;
  simulated 15.7 and 36.1), and each discard lets `(1−p)/p` other frames in
  behind it on average. The victim is starved to a trickle.

## 6. Detection, remedies, and the arbiter

**Transmit credit zero.** A switch egress port with frames always waiting
sends the moment a credit returns, and credits return at the device's drain,
so it holds a credit only while sending: zero credit `1 − r/λ` of the time,
98.3 % at 1 Gb/s against 57.8 (simulated 98.27 %), about 393,000 ticks a
second at a 2.5 µs tick. The victim's port gets credits back at once and is
never at zero. A throughput-drop alarm, by contrast, flags every flow below
its demand: the victim and the slow host both (the spec said it never flags
the culprit; the culprit's own flow is below its demand too).

**Remedies** (victim h2, slow host h3, r = 1):

| Victim meets h3 | No action | Quarantine (low-priority VC past the first hop) | Sender throttles h3 to r |
|---|---|---|---|
| only on an inter-switch or backplane VC | 3.0 (arbiter by demand) or 1.0 (round robin) | 30 | 30 |
| at the array's own port (the engine's case) | 3.0 | 3.0 (Lemma 1) | 30 |

With the throttle the sender offers h3 only `r`, so `a_j = r_j`, `s = 1`, and
the victim is whole while the slow host still gets its `r` (simulated 30.0
with the sender's choice made by smooth weighted round robin; with a purely
random choice the burstiness of an exactly critical queue costs a few
percent).

The VC row depends on how the switch admits frames from its input ports into
a shared VC. In proportion to demand (A1 extended), Theorem 1 gives 3.0. In
turn among backlogged ports, the slow host's port enters `r` per second and
so does every other: the victim gets `min(d, r)` = 1.0. Neither arbiter is
sourced for Gen 7 ASICs. In a director, backplane VCs are taken as keyed by
destination (this twin's reading), so h1's 40 Gb/s through the other array
port meets nothing of h3's.

## 7. Constants and their status

| Constant | Value | Status |
|---|---|---|
| Line rate | 57.8 Gb/s | As the spec gives it from Dell's DS-7700B material; not re-read here: estimate |
| F_Port credits `B` | 8 | Fabric OS factory setting per a search excerpt of the administrator's guide (mirror refused): estimate |
| Edge hold time `H` | 500 ms | Fabric OS 8.0.1 default on 16G/32G platforms per search excerpts (80–500 allowed; 220 a predefined value on older ones). Gen 7 not stated: estimate |
| Zero-credit tick | 2.5 µs | Estimate, unchecked |
| Interleave `p` | demand-proportional | Assumption A1; `p = 0.5` gives the victim 1.0 Gb/s |
| Frame | 2,148 bytes | The engine's |
