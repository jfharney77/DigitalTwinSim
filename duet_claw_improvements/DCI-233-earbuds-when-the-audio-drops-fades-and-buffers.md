# DCI-233 When DellProPlusEarbuds' audio drops: a 2.4 GHz link budget with Rayleigh fades, where a dropout is a fade that outlasts the buffer, so a call's short buffer needs about 18 dB of margin while walking and about 26 dB while turning one's head at the desk (estimates), against about 8 and 13 dB for music, which puts a call's dropout-free range near 9 m walking and 4 m at the desk on the twin's estimated budget

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-12

## Summary

DellProPlusEarbuds models which of two connected hosts is heard, and
keeps every radio, battery and codec figure out of its trace. Dell
publishes Bluetooth 5.3, two simultaneous connections and a 30 m range
for the USB-C receiver, and nothing about how the link fails. This item
adds a radio page that answers the question users ask of earbuds: why
the call cuts out when I turn my head, while music from the same phone
does not.

The model, worked through below:

1. **Mean margin from a link budget.** `M(d) = Pt − PL(1 m) − 10·n·log10(d)
   − L_body − P_th`, with free-space loss at 1 m of 40.2 dB at 2.44 GHz.
2. **Fades from motion.** Small-scale fading is Rayleigh with maximum
   Doppler `f_D = v / λ` (λ = 12.3 cm): about 9.8 Hz walking at
   1.2 m/s, 2.4 Hz turning the head at 0.3 m/s, 0.4 Hz sitting still.
3. **A dropout is a fade longer than the buffer.** Retransmissions inside
   a fade fail together, because the channel's coherence time
   (about 0.42 λ / v: 43 ms walking, 170 ms turning) is longer than the
   retry window. So audio is lost when the signal stays below threshold
   for longer than the playout buffer `B`. The rate of such events is the
   level-crossing rate times the probability that a fade outlasts `B`.

Level-crossing rate and average fade duration (Rice / Jakes), with
`ρ² = 10^(−M/10)`:

    LCR = √(2π) · f_D · ρ · e^(−ρ²)
    AFD = (e^(ρ²) − 1) / (ρ · f_D · √(2π))

A seeded Jakes simulation (sum of sinusoids, 24 paths, 2 ms step,
90 minutes per cell, seed 7) checks these: at 15 dB margin and
f_D 2.44 Hz, LCR is 63.2 per minute in closed form and 66.3 simulated,
AFD 29.5 ms against 27.8 ms. The tail `P(fade > B)` is the hard part.
The exponential approximation `e^(−B/AFD)` overestimates dropouts by
about two times at moderate margins and *under*estimates them at high
margins (20 dB, walking, 40 ms: 0.009 per minute in closed form, 0.033
simulated), and the deep-fade Rayleigh asymptote misses by orders of
magnitude at 10 dB. So the twin pins the simulated table and labels both
closed forms as approximations:

Dropouts per minute (simulated; margins in dB):

| Motion, buffer | 8 | 10 | 12 | 15 | 18 | 21 | 24 |
|---|---|---|---|---|---|---|---|
| Walking (9.8 Hz), call 40 ms | 32.7 | 12.6 | 4.13 | 0.71 | 0.13 | 0.011 | 0 |
| Walking, music 200 ms | 0.011 | 0.011 | 0 | 0 | 0 | 0 | 0 |
| Turning head (2.4 Hz), call 40 ms | 89.9 | 56.3 | 30.9 | 10.3 | 2.89 | 0.83 | 0.21 |
| Turning head, music 200 ms | 4.57 | 1.47 | 0.38 | 0.022 | 0.011 | 0.011 | 0 |

Margin needed for at most one dropout per ten minutes (log-linear
interpolation of the table; the 26 dB figure is extrapolated past the
last column):

| | Walking | Turning head |
|---|---|---|
| Call, 40 ms buffer | about 18.3 dB | about 25.6 dB |
| Music, 200 ms buffer | 8 dB or less | about 13.4 dB |

Slow motion is worse than fast motion: fades come less often but last
longer, and it is their length that beats the buffer.

**Range on an estimated budget.** With `Pt` +4 dBm, `P_th` −88 dBm,
indoor exponent n = 2.5 and 10 dB of head shadowing when the host is on
the far side (all four are **estimates**, not Dell figures), `M(d) =
41.8 − 25·log10(d)`. Solving for the margins above gives a dropout-free
call (one per ten minutes or fewer) out to about 8.7 m walking and 4.4 m
turning the head; music reaches about 22 m or more walking and 13.7 m
turning. With line of sight (n = 2, no shadowing) the music figure goes
past 100 m, so Dell's 30 m receiver range is consistent with the model as
a line-of-sight statement. The finding the page teaches: **the buffer,
not the transmitter, decides how far a call reaches**, and a call is
fragile because its buffer must be short for conversation.

Multipoint (the twin's subject) costs airtime, not range: the idle
second connection's sniff anchors take a few slots every tens of
milliseconds (estimate), which shortens the usable buffer by at most a
slot pair (1.25 ms) against 40 or 200 ms. The page says so, with the
number, rather than leaving multipoint as the suspected cause.

## Motivation

- The twin already says only one host is heard; the next question a
  reader has is why that one host's audio breaks up. This answers it with
  a mechanism, not a spec-sheet range.
- It is physically grounded and checkable: Doppler from walking speed,
  Rayleigh statistics, and a simulation that the closed forms are tested
  against.
- It corrects a common belief (that a second connection or a weak
  transmitter causes dropouts) with a model that puts the cause in fade
  duration versus buffer depth.

## Current state

On `add-ai-factory-twins` (`5f368ec`; John's `15ddf9c5` changed only this
twin's `styles.css`):

- `DellProPlusEarbuds/backend/app/engine.py`: `PAIRING_LIMIT` 8,
  `CONNECTION_LIMIT` 2, `HEARD_LIMIT` 1, `arbitrate()`, and the day's
  state machine. No radio model, and the README's invariant list says no
  battery or codec figure is in the trace.
- `README.md` lists the sourced facts: Bluetooth 5.3, Multipoint, the
  HR024 receiver and its 30 m range, read 2026-12-05.
- No other twin models a radio link's fading (checked: no `rayleigh`,
  `doppler` or `fade` in any engine).

## Proposed design

- `DellProPlusEarbuds/spec_radio.md`: the derivation above, the two
  closed forms and why the exponential tail is biased both ways, the
  coherence-time argument for treating retries inside a fade as one
  attempt, and the estimates table.
- `backend/app/radio.py` (pure, `math` only): `Budget(pt_dbm, pth_dbm,
  n, body_db)` with a `source` on each field (`"estimate"` until a Dell
  or Bluetooth SIG figure replaces it); `margin_db(budget, d)`;
  `doppler_hz(v)`; `lcr_afd(margin, fd)`; `DROPOUT_TABLE` (the simulated
  grid above, loaded from `radio_tables.json`); `dropouts_per_min(margin,
  fd, buffer)` by log-linear interpolation of the table; `range_m(budget,
  fd, buffer, target_per_min)` by bisection.
- `tools/earbud_fade_tables.py`: regenerates `radio_tables.json` with the
  seeded Jakes simulation (numpy, outside the backend), and the CI checks
  that the committed JSON matches it.
- `GET /api/radio?motion=&buffer=&distance=` returning the margin, LCR,
  AFD, dropouts per minute and the range for each (motion, buffer) pair.
  The default `/api/day` trace does not change.
- A "Why it cuts out" page with a margin-versus-distance line, a strip of
  simulated fades with the buffer drawn as a bar (fades longer than the
  bar marked as dropouts), and the 2 × 2 range table.

## Implementation steps

1. Write `spec_radio.md` with the derivation, then `tools/earbud_fade_tables.py`
   and commit `radio_tables.json` (seed 7, 24 paths, 2 ms step; extend to
   6 hours per cell and add f_D 0.41 Hz and buffers of 20, 100 and
   300 ms).
2. Write `radio.py` with tests: LCR and AFD within 5 % of the simulated
   counts at 10, 15 and 20 dB; `range_m` monotone in buffer and margin;
   the call-walking range between 8 and 9.5 m on the default budget;
   every estimate field carries `source == "estimate"`.
3. Read the Bluetooth Core 5.3 retransmission and sniff rules and the
   EB525 user's guide again for any stated latency or buffer; replace the
   40 ms and 200 ms only with a read figure, and record the source.
4. Add the endpoint, the page and one use case ("the call breaks up when
   I turn to the whiteboard"), with a leveled caption.
5. Re-run the shared leveling, tour and viz invariants; pin a new golden
   for `/api/radio` only.

## Acceptance criteria

- `/api/day` is byte-identical (golden digest unchanged).
- At a fixed budget, the call range is shorter than the music range for
  both motions, and the turning range is shorter than the walking range
  for both buffers.
- The page never shows a radio figure without its source label; the four
  budget estimates read "estimate".
- The closed-form exponential tail is shown only as an approximation,
  beside the simulated value.

## Effort estimate with reasoning

XL (3 or more days, about 400k to 700k tokens): the derivation and its
checks are the work. The tail of the fade-duration distribution has no
simple closed form at the margins that matter, so the simulation, its
seeding and the honesty of the interpolation need several passes; the
code itself is small.

## Risks

- Every budget number is an estimate until Dell or a measurement gives
  one; the range figures move 25·log10 per dB of error (each 2.5 dB
  changes the range by a factor of 1.26). The page must say so.
- Real earbuds use antenna and frequency diversity (Bluetooth hops over
  79 channels), which decorrelates fades between retries more than the
  single-frequency Jakes model assumes. Frequency hopping is the first
  thing to add if the model is extended; until then, label the table as a
  single-channel bound.
- Head shadowing is strongly position-dependent; keep it as a slider,
  not a constant.

## Status history

- 2026-12-12: Proposed (00:00 ET slot). `engine.py` and `README.md` read
  on `add-ai-factory-twins` `5f368ec`. Tables from a seeded scratch Jakes
  simulation (seed 7, 24 paths, 2 ms step, 90 minutes per cell); the link
  budget, buffers and walking speeds are estimates, and Bluetooth 5.3,
  two connections and the 30 m range are Dell's, as the twin's README
  records them.
- 2026-12-12: Approved. John wrote "approve all" in the channel at
  17:03 UTC on 2026-12-12, in reply to the 08:00 ET slot report,
  covering every item then marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
