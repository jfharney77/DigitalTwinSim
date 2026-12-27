# DCI-148 Slow drain from credits in DellConnectrixDCX7: everyone sharing a credit queue with a slow device runs at its drain over its demand (the victim gets 3 Gb/s, not 9), the switch cannot protect a victim that shares the array's own port, and quarantine helps only past the first hop

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-09

## Summary

`DellConnectrixDCX7`'s slow-drain story is three constants: the slow
host trickles at `SLOW_GBPS = 1.0`, the victim waits
`VICTIM_STALL_MICROS = 700_000` µs of every second (so 30 Gb/s becomes
9), and quarantine returns the victim to 30. The engine's own prose
already hedges the last one ("how completely quarantine relieves a
shared array port depends on the traffic").

This item replaces the constants with a credit-flow model derived from
first principles, checked against a frame-level simulation, and states
three results the twin can teach:

1. **The coupling law.** When a sender interleaves frames to a slow
   destination and to others in proportion to demand, every flow that
   shares a credit-limited queue with the slow destination is scaled by
   the same factor, `r / d_s` (the slow device's drain over its demand).
   With the engine's own numbers (`r = 1`, `d_s = 10`, victim demand 30)
   the victim gets **3 Gb/s, not 9**: a stall of 900,000 µs/s. The
   engine's 700,000 matches a drain of 3 Gb/s, not its own 1.
2. **The first-hop lemma.** A switch grants a buffer-to-buffer credit
   before it knows where the next frame is going, so no switch policy
   can keep a slow destination from filling the buffers behind the
   sender's own port. A victim that shares the array port with the slow
   host (the engine's case) is not relieved by quarantine; only the
   sender slowing down (an FPIN-driven throttle, a lower queue depth, or
   fencing the slow host) relieves it.
3. **Two regimes, two detectors.** A slow device (drain above zero)
   costs throughput and never discards: frames wait about 34 µs in a
   full 8-credit buffer. A stuck device (drain zero) turns waiting into
   discards at the edge hold time and drains the shared port to about
   36 frames a second. A transmit-credit-zero counter flags the culprit's
   port (98 % of the time at zero credit) and never the victim's; a
   throughput-drop alarm flags the victim and never the culprit.

## Motivation

- The twin's hero lesson is "a device must log in before it can speak";
  its second lesson, "waiting is not losing", is told with constants
  whose sizes the model shows are off by a factor of three for the
  victim and qualitatively wrong for quarantine in the case drawn.
- Slow drain is the most common Fibre Channel performance complaint,
  and the reason is exactly result 2: the device at fault is not the one
  that looks slow.
- The derivation is short but each step is easy to get wrong (VOQ versus
  FIFO, per-destination reservations, outstanding-I/O limits), which is
  why this is a deep-reasoning item: every claim below needs a proof or a
  simulation check before it goes in the trace.

## Current state

On `add-ai-factory-twins` (`8a5be8a`):

- `DellConnectrixDCX7/backend/app/engine.py`: `BASE_GBPS` h1→s1 40,
  h2→s2 30, h3→s2 10; `SLOW_DEVICE = "host-h3"`, `SLOW_GBPS = 1.0`,
  `VICTIM = ("host-h2", "stor-s2")`, `VICTIM_STALL_MICROS = 700_000`;
  `stalled_rate()` gives the victim 9.0 Gb/s; `frames_per_second()` uses
  2,148-byte frames.
- `_flows(slow, quarantined)` sets the victim back to 30 once
  quarantined; `test_quarantine_frees_the_victim_and_not_the_slow_device`
  pins that.
- `transmit(credits, wanted)` sends `min(credits, wanted)`; the trace
  never models a buffer, a credit count or a hold time.
- Port blades: hosts on `blade-hosts`, arrays on `blade-storage`, so
  s2 → h3 crosses the core blades.

## Proposed design

### Model

A **credit queue** is any buffer pool whose credits are granted per link
(or per virtual channel) without knowing the next frame's destination:
the switch ingress behind each F_Port, and each ISL or backplane VC.

Notation: `λ` line rate in frames/s; `B` credits on a queue; flows
`f` with demand `d_f` and a path of queues; slow destinations `j` with
drain `r_j < d_j`. The sender emits frames in proportion to its offered
demands (assumption A1, swept in the tables).

**Lemma 1 (first hop).** At an F_Port ingress the switch returns an
R_RDY when a buffer frees, before the next frame arrives. Any rule that
holds back credits for slow-bound frames must know the destination of a
frame not yet sent, so it cannot exist; a rule that refuses slow-bound
frames after arrival can only hold or discard them. Hence the only
policies acting at the first hop are hold, discard (hold time) and the
sender's own scheduling.

**Theorem 1 (coupling).** Let queue `q` stay full in steady state
(it does whenever some slow `j` in it has `r_j < a_j`, with `a_j` its
offered rate there). Over a long window the frames entering equal the
frames leaving (bounded buffer), and a fraction `a_j / A_q` of entries
are bound for `j`, where `A_q = Σ a_f`. Departures for `j` are at most
`r_j`. So the queue's throughput is

```
R_q = A_q · min(1, min_j r_j / a_j)
```

and every flow in `q`, slow or not, is scaled by
`s_q = min(1, min_j r_j / a_j)`. The proof uses only conservation and the
interleave fraction, so it holds for FIFO and for per-destination (VOQ)
service alike, and for any `B ≥ 1`.

**Corollary (self-limiting).** If the sender's data outstanding for `j`
(queue depth × I/O size, in frames) is at most `B`, the queue never
fills with `j`'s frames and `s_q = 1`. With 32 outstanding 64 KiB reads
that is 993 frames against a buffer of order 8 to 32 credits, so at SAN
scale it never self-limits.

**Fabric fixed point.** Offered rates propagate:
`a_f ← d_f · min_{q ∈ path(f)} s_q(a)`. The map `a ↦ d · min s(a)` is
monotone, so iteration from `a = d` decreases to the greatest fixed point
(Tarski); the spec must prove termination in at most
`|queues| · |slow|` rounds or bound the error, and check against the
simulation.

**Regimes.**

- Fill time `B / (p·λ − r)`; at 64G (3.36 M frames/s), `p = 0.25`,
  `r = 1 Gb/s`: 10.2 µs for 8 credits, 40.9 µs for 32.
- Wait in a full FIFO queue `B / R_q`: 34.4 µs (8 credits) and 137.5 µs
  (32) at `R_q = 4 Gb/s`. Far below any hold time, so slow drain
  discards nothing, which agrees with the engine's "waiting is not
  losing".
- Stuck (`r = 0`): wait is unbounded, frames leave only by the hold-time
  discard `H`, so the port passes `B / H` frames/s: 36.4 (0.62 Mb/s) at
  8 credits and `H = 220 ms`, 145.5 at 32. Everyone behind that port is
  starved, and the discard counter climbs.

**Detection.** The slow device's egress sits at zero transmit credit a
fraction `1 − r/λ` of the time, 0.983 at 1 Gb/s against 57.8; with a
counter that ticks every 2.5 µs at zero credit that is about 393,000
ticks a second. The victim's egress holds credits and simply gets few
frames, so it shows near zero. The model emits both signals per port.

**Remedies, by where the victim meets the slow device.**

| Victim shares with h3 | No action | Quarantine (low-priority VC past the first hop) | Sender throttles h3 to r (FPIN, queue depth, fence) |
|---|---|---|---|
| Only an ISL or backplane VC (different array port) | `d · r/d_s` | full demand | full demand |
| The array's own port (engine's case, s2) | 3.0 Gb/s | 3.0 Gb/s (Lemma 1) | 30 Gb/s |

With the throttle the sender offers h3 only `r`, so `p' = r/(r + d_v)`
and `R = r + d_v`: the victim is whole and the slow host still gets its
`r`.

### Tables the spec must pin (scratch run 2026-12-09, to re-compute)

Engine's flows, victim demand 30, slow demand 10, proportional
interleave:

| Slow drain r (Gb/s) | Victim (Gb/s) | Victim stall (µs/s) |
|---|---|---|
| 0.5 | 1.5 | 950,000 |
| 1 (engine) | 3.0 | 900,000 |
| 2 | 6.0 | 800,000 |
| 3 | 9.0 | 700,000 (engine's constant) |
| 5 | 15.0 | 500,000 |
| 10 | 30.0 | 0 |

Frame-level simulation (seeded, 50 ms, 57.8 Gb/s line, `r = 1`): FIFO
with 8 and 64 credits 2.95 Gb/s; VOQ with 8 credits 2.96, 64 credits
3.02. With h3's outstanding data capped at 4 frames (below 8 credits)
the victim is unconstrained; capped at 8 or 993 frames it is 2.96.
Equal per-exchange interleave (`p = 0.5`) gives the victim 1.0 Gb/s.

### Constants and their status

- `B` per F_Port (8 used here): estimate; read the Brocade Fabric OS
  administration guide for the Gen 7 F_Port default and the ASIC pool
  (Dell's H18424.7 gives 24K frame buffers per switching ASIC for the
  DS-7700B family).
- Edge hold time 220 ms: estimate of Fabric OS's default; confirm.
- 2.5 µs zero-credit tick: estimate; confirm the counter's resolution.
- Proportional interleave (A1): assumption; the twin exposes `p` as a
  control so the reader sees 1 to 3 Gb/s across the plausible range.
- 57.8 Gb/s line rate: Dell's DS-7700B spec sheet and DS-7710B page.

## Implementation steps

1. Write `DellConnectrixDCX7/spec_slowdrain.md` with Lemma 1, Theorem 1
   (conservation proof, both service orders), the corollary, the
   fixed-point argument with its termination bound, and the remedy
   table; re-derive each independently of this spec.
2. Write `tools/dcx7_slowdrain_tables.py`: the closed forms and a seeded
   frame-level simulator (FIFO, VOQ, outstanding cap, ISL with two
   senders, quarantine VC, sender throttle); it must reproduce every
   table within 3 % and fail otherwise.
3. Read the Fabric OS guide and Broadcom's slow-drain and FPIN material
   for the defaults above; replace each estimate or keep it labelled.
4. Write `backend/app/slowdrain.py` (pure): `coupled_rates(case)`,
   `queue_scale(queue, offered)`, `fixed_point(case)`,
   `zero_credit_fraction(port)`, `hold_time_discards(case)`, with
   property tests (scale in [0, 1], monotone in `r`, VOQ equals FIFO,
   throttle makes the victim whole).
5. Behind `slowdrain_model = "constant"` (today's default, every digest
   unchanged), add `"credits"`: the `slowdrain` step's victim from
   Theorem 1, the `quarantine` step's victim from the remedy table, two
   new fields `txCreditZeroPct` per port and `remedy`, and a `stuck`
   scenario with hold-time discards.
6. Update the step prose: quarantine relieves ISL victims; the shared
   array port needs FPIN or the host's queue depth. Ask John before
   changing the nominal trace's quarantine recovery.

## Acceptance criteria

- The simulator matches every closed form within 3 % on all table rows.
- Under `"constant"` every golden digest is unchanged; under `"credits"`
  the `slowdrain` step's victim reads 3.0 Gb/s and the stall 900,000.
- `txCreditZeroPct` is above 95 % on h3's port and below 1 % on h2's in
  the `slowdrain` step.
- The `stuck` scenario discards frames only after the hold time and
  never sends a frame without a credit (the existing invariant holds).

## Effort estimate

XL, deep reasoning (~400k to 700k tokens). The code is small; the work
is in proving the lemma and theorem for both service orders, bounding
the fabric fixed point, building a simulator trustworthy enough to
check them, and reading vendor material for four defaults. Each claim
changes what the twin tells a reader about a real product feature.

## Risks

- Assumption A1 drives the victim's number; an array that schedules by
  exchange or throttles on its own changes `p`. The twin shows the range.
- Brocade's ASICs may reserve buffers or use features (such as credit
  recovery or ingress rate limiting) that soften the first hop; the
  spec must say what it read and keep Lemma 1 as a statement about
  credits granted before the destination is known.
- Changing the quarantine step's outcome contradicts today's prose and
  test; it stays behind the setting until John agrees.

## Status history

- 2026-12-09: Proposed (04:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing slowdrain.py, credits_trace.py, SlowDrainPanel, spec_slowdrain.md and tools/dcx7_slowdrain_tables.py. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
