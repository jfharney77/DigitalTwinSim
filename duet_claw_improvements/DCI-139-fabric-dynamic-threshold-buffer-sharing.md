# DCI-139 Dynamic thresholds in PhysicsFabric: each lossless port may fill α times the free buffer, so the SN6000 preset's first pause moves from 9 senders to 24 at α = 1, and the price is paid only when nearly every port is hot

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

PhysicsFabric's PFC model (DCI-038, Implemented) gives every lossless port
a **static** share of the shared buffer: with buffer B, per-port headroom
H and P lossless ports, `XOFF = (B − P·H)/P`. On the SN6000 preset that is
3.06 MB a port, and PFC fires from **9 senders** into one receiver.
`PhysicsFabric/MODEL.md` §2.3 lists "dynamic thresholds" under "Left
out".

Switch ASICs share buffer with **dynamic thresholds** (Choudhury and
Hahne, IEEE/ACM ToN 1998): a queue may grow while it is below α times the
currently free shared buffer,

    T(t) = α · (B_s − Q_total(t)),   B_s = B − P·H.

With S queues congested at once, each settles where Q = α(B_s − S·Q):

    Q* = α·B_s / (1 + α·S),   free reserve = B_s / (1 + α·S).

So one hot port may take α/(1 + α) of the shared pool, a few hot ports
share far more than their static slices, and a fresh burst on a quiet
port still finds α times the reserve. The static scheme is better only
when almost every port is hot: Q* < B_s/P exactly when S > P − 1/α, that
is, S > 19 of the preset's 20 ports at α = 1.

On the SN6000 preset (B = 64 MB estimate, P = 20, H = 138 kB, so
B_s = 61.24 MB), with the incast entering through min(N, 4) spine uplinks
as the engine already models, and the engine's own discrete DCQCN peak
`q_peak(N)`:

| Policy | Per-port XOFF with 4 hot ports | One hot port's limit | Free reserve with 4 hot | First pause (senders) |
|---|---|---|---|---|
| Static | 3.06 MB | 3.06 MB | n/a (slices) | 9 |
| DT, α = 0.5 | 10.21 MB | 20.41 MB | 20.41 MB | 20 |
| DT, α = 1 | 12.25 MB | 30.62 MB | 12.25 MB | 24 |
| DT, α = 2 | 13.61 MB | 40.83 MB | 6.80 MB | 26 |
| DT, α = 4 | 14.41 MB | 48.99 MB | 3.60 MB | 27 |
| DT, α = 8 | 14.85 MB | 54.44 MB | 1.86 MB | 28 |

(`q_peak` at 400 Gb/s: 11.6 MB at 8 senders, 14.0 at 9, 51.05 at 24. The
static row reproduces MODEL.md's "PFC fires from 9 senders"; the DT rows
are new.) Raising α past 1 buys only four more senders while the reserve
left for everyone else falls from 12.25 MB to 1.86 MB. That diminishing
return, and the victim it creates, is the lesson.

## Motivation

- MODEL.md names dynamic thresholds as left out; real lossless fabrics
  use them, so the twin's "PFC from 9 senders" is pessimistic by a factor
  of about 2.7 for a typical α. The twin should say which number holds
  under which policy.
- It is a closed-form, checkable model that slots into the existing
  `pfc` code path: the same headroom, the same `q_peak`, a different
  threshold.
- It teaches the trade nobody draws: a larger α helps the incast and
  shrinks what every other port can absorb, which is how one hot
  collective makes an unrelated flow pause.
- No catalog item covers buffer sharing: DCI-038 is the PFC and DCQCN
  fluid model, DCI-106 and DCI-109 are the gray link, DCI-021 is
  InfiniBand credits. `TWIN_IMPROVEMENTS.md` and `future_enhancements/`
  do not mention dynamic thresholds.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsFabric/MODEL.md` §2.1 to §2.3: headroom
  `H = 2·C·L/v + 2·MTU + C·t_resp`, static `XOFF = (B − P·H)/P`,
  XON = XOFF/2, the `q_peak` closed form; §2.3 lists the 64 MB buffer as
  an estimate and dynamic thresholds as left out.
- `PhysicsFabric/backend/app/constants.py` and `presets.py`: the shared
  buffer and the lossless presets.
- `PhysicsFabric/frontend/src/components/Instruments.tsx`: shows the
  senders-until-pause figure.
- The table above was computed this slot from MODEL.md's own formula and
  constants (C = 400 Gb/s, τ = 50 µs, τ* = 4 µs, Kmax = 200 kB), and the
  static row matches the documented 9.

## Proposed design

- `PhysicsFabric/backend/app/buffer.py` (pure):
  - `shared_pool(B, P, H)` = B − P·H.
  - `static_xoff(B, P, H)` = pool / P (moved here from the PFC code, same
    value).
  - `dt_steady(pool, alpha, S)` → (per-queue limit, reserve).
  - `dt_xoff(pool, alpha, S)` = the per-queue limit with S hot ingress
    ports.
  - `first_pause(policy, ...)`: smallest N whose `q_peak(N) / min(N,
    spines)` exceeds the policy's per-port XOFF.
  - `victim_xoff(pool, alpha, S)`: what a quiet port's fresh burst may
    queue while S ports are hot (α times the reserve).
- A `buffer_policy` setting on the scenario, `"static"` (default, so every
  golden trace is unchanged) or `"dynamic"`, with `buffer_alpha` (default
  1, flagged as an estimate: Dell's SN6000 pages read for the twin give
  neither the buffer size nor the α in use).
- Engine: under `"dynamic"`, the PFC test uses `dt_xoff` with S = the
  number of ingress ports the burst uses; XON stays XOFF/2. New trace
  fields `xoff_mb`, `reserve_mb`, `victim_xoff_mb`.
- Instruments: the senders-until-pause figure shows both policies side by
  side; an α slider (0.25 to 8) with the table's columns as a small
  curve, and the S > P − 1/α crossover stated in one line.
- MODEL.md: a §2.5 with the derivation (fixed point of Q = α(B_s − S·Q),
  its stability for any α > 0, the crossover inequality), the table, and
  the move of "dynamic thresholds" out of "Left out".

## Implementation steps

1. Write `buffer.py` with tests: static 3.06 MB and first pause 9 on the
   SN6000 preset (the documented value); DT α = 1 → 12.25 MB, reserve
   12.25 MB, first pause 24; the whole α table; `dt_xoff < static_xoff`
   exactly when S > P − 1/α (property test over S and α).
2. Add `buffer_policy` and `buffer_alpha`; check every existing golden
   digest is unchanged under the default.
3. Add a `dt-incast` preset (the lossless-incast preset with `dynamic`,
   α = 1) and pin its first pause and pause events.
4. Instruments and the α slider; MODEL.md §2.5; the sensitivity sweep
   entry for α and B (DCI-050).
5. Run the twin's tests, units check (DCI-030) and the build.

## Acceptance criteria

- The table is reproduced exactly from the engine's own `q_peak` and
  preset constants.
- Default traces are byte-identical; `dt-incast` pauses from 24 senders.
- The UI states that B and α are estimates and that the static figure is
  what the twin showed before.

## Effort estimate

M (about 5 hours). One pure module of five small functions, one setting
threaded into an existing test, one preset, one instrument and a MODEL.md
section.

## Risks

- The steady state assumes the hot queues fill together; a transient can
  overshoot T(t) by one round trip of arrivals. The headroom H already
  absorbs that for lossless ports; say so in §2.5.
- Vendors implement α per pool and per priority, often as powers of two,
  and reserve a guaranteed minimum per queue. The twin models one pool
  and no minimum; MODEL.md should list both as left out.
- The 64 MB buffer is already an estimate; the DT result scales with it,
  so the sweep must show both together.

## Status history

- 2026-12-08: Proposed (20:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing buffer.py, bufferreport.py and BufferPanel.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
