# DCI-250 Where DellQuantumX800's "half the buffer at full load" could come from: credits in flight are the link's rate times its credit loop's round trip, about 21 KB on a 2 m cable, 48 KB at 30 m and 115 KB at 100 m at 800 Gb/s, so with a fixed receive buffer the held share grows with cable length and a long link runs out of credit before it runs out of bandwidth (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

The Quantum-X800 twin's credit ledger (built by DCI-021) fills each
receiver's buffer with load: `credit_fill = 1 − 0.5 × load`, where
`CREDIT_HELD_AT_FULL_LOAD = 0.5` is typed and labelled illustrative
("no source publishes per-link utilisation or buffer occupancy").

Credit-based flow control has a physical reason for that number. A
sender may only transmit against credits the receiver has returned, so
to keep a link busy the credits outstanding must cover everything sent
during one credit loop: the bytes on the wire one way, plus the time for
the credit to come back. That is the link's bandwidth-delay product,
and it grows with cable length:

    BDP = R × RTT,  RTT = 2 × L × 4.9 ns/m + t_proc

At R = 800 Gb/s (100 bytes per ns) and an assumed t_proc = 200 ns
(serialisation, FEC and pipeline at both ends):

| Cable | RTT | Credits in flight (BDP) | Held share if buffer = 96 KB | Most the link can carry |
|---|---|---|---|---|
| 2 m copper | 220 ns | 21 KB | 0.22 | 100 % |
| 5 m | 249 ns | 24 KB | 0.25 | 100 % |
| 30 m optics | 494 ns | 48 KB | 0.50 | 100 % |
| 50 m | 690 ns | 67 KB | 0.70 | 100 % |
| 100 m | 1,180 ns | 115 KB | 1.20 | 83 % |
| 500 m | 5,100 ns | 498 KB | 5.2 | 19 % |
| 2 km | 19,800 ns | 1,934 KB | 20 | 5 % |

The 96 KB buffer is an assumption chosen to show that the twin's 0.5
corresponds to about a 30 m link; NVIDIA does not publish Q3400 per-port
buffer sizes. Whatever the real buffer B, the shape holds: held share =
BDP / B, and throughput is capped at min(1, B / BDP). That is why
long-reach InfiniBand uses deep-buffered range extenders rather than a
longer cable, and why the twin's spine links (longer runs) should hold
more credit than its rack links.

## Motivation

- It turns the twin's one typed occupancy figure into a function of
  something a reader can see on the map (link length), and it explains
  "lossless by construction" honestly: lossless, but only as fast as the
  credits can travel.
- It makes the spine-versus-rack difference in the ledger physical
  instead of uniform.
- The Ethernet counterpart (`DellPowerSwitchSN6000`, and DCI-139 on
  dynamic thresholds) has a related headroom question for PFC; this item
  stays on the credit side.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellQuantumX800/backend/app/engine.py`: `CREDIT_HELD_AT_FULL_LOAD =
  0.5`, `_credit_fill(load_percent)`, `_link_states(state)` building
  `LinkState` per drawn link (spine to leaf, leaf to rack) from the
  step's totals; `SPINE_PERCENT_PER_TBPS = (16, 9)`; the incast `burst`
  step that empties the hot receiver's credits.
- `models.py`: `LinkState` with `load_percent` and `credit_fill`; no
  length, latency or buffer size.
- The anatomy draws spines, leaves and endpoints with no link lengths.

## Proposed design

1. **`backend/app/creditloop.py` (pure):** `rtt_ns(length_m, t_proc_ns
   = 200, ns_per_m = 4.9)`, `bdp_bytes(rate_gbps, rtt_ns)`,
   `held_share(load, bdp, buffer)` = load × BDP / B, and
   `ceiling(bdp, buffer)` = min(1, B / BDP). Constants tagged
   `physics` (4.9 ns/m in fibre and copper is close enough to state as
   an approximation) or `estimate` (t_proc, B).
2. **Link lengths as data:** add `length_m` to each drawn link class in
   the anatomy (estimate: rack links 2 to 3 m copper, leaf-to-spine 30 m
   optics), labelled estimates.
3. **Ledger:** derive `credit_fill = 1 − held_share(load)` per link from
   its length, instead of the typed 0.5. With B chosen as 96 KB the
   spine links reproduce today's 0.5 at full load; rack links hold less.
   Re-pin the golden and say why in the history.
4. **A "How far" panel:** a length slider from 1 m to 2 km with the RTT,
   BDP, held share and throughput ceiling, and a note that long-haul
   links use deep-buffered extenders.

## Implementation steps

1. Look for any NVIDIA statement on Quantum-X800 / Q3400 buffering, link
   latency or supported cable reach; record what was found (or that
   nothing was) in `sources.json`.
2. Write `creditloop.py` and tests: the seven table rows (to 0.1 KB),
   ceiling = 1 when B ≥ BDP, and monotonic held share in length.
3. Add `length_m` to the anatomy and the derived ledger; update the
   invariant tests (fills still in [0, 1]; the incast receiver still
   reaches 0 free credit; spine links now hold more than rack links at
   equal load).
4. Add the panel and one tour beat on the `credits` step.

## Acceptance criteria

- No packet is ever sent without a credit, as before; the invariant and
  its constructive form are unchanged.
- The credit fill is computed from length, buffer and load, and the
  copy labels length, buffer and t_proc as estimates.
- The panel reproduces the table.

## Effort estimate with reasoning

M (about 4 to 6 hours): a closed form, one anatomy field, a ledger change
with a golden re-pin, and a slider panel. The care is in keeping the
estimates labelled and not implying NVIDIA's buffer sizes.

## Risks

- Per-VL buffering and credit granularity (64-byte credit units, MTU up
  to 4 KB) shift the numbers by a packet or two; mention, and keep the
  first version per link.
- t_proc is an estimate; at short lengths it dominates RTT, so the 2 m
  and 5 m rows are mostly t_proc. The sweep should show that.
- Changing the ledger moves the golden; the history line must say the
  story's verdicts (no loss, stalls under incast) do not change.

## Status history

- 2026-12-12: Proposed (12:00 ET slot). Ledger constants and structure
  read from `DellQuantumX800/backend/app/engine.py` and `models.py` on
  `add-ai-factory-twins` `5f368ec`; the 4.9 ns/m propagation, 200 ns
  processing time, 96 KB buffer and link lengths are this item's
  estimates; every table value is this item's own arithmetic.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
