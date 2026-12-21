# Fan tones and the write rate (DCI-323)

Built 2026-12-19. Code: `twinkit/vibration.py` (the chain), `backend/app/vibration.py` (this twin's use of it), `tools/h710_vibration_tables.py` (an independent second implementation), `twinkit/tests/test_vibration.py` and `backend/tests/test_vibration.py`.

## The chain

A fan with `B` blades at `N` rpm has its strongest tone at `f = B N / 60`.

The rotational acceleration at a drive grows with speed squared and is shaped by the drive carrier's rotational mode (natural frequency `f_n`, damping `ζ_m`):

    T(f) = sqrt(1 + (2 ζ_m r)²) / sqrt((1 − r²)² + (2 ζ_m r)²),  r = f / f_n
    α(N) = k (N / 1000)² T(f)

When the base turns, the platters turn with it and the actuator does not, so a head at radius `R` moves `d = R α / (2π f)²` off track. The track-following loop leaves the fraction `|S(f)|` (a second-order high-pass with crossover `f_c`, damping `ζ_s`), and a drive with rotational-vibration feed-forward leaves a further fraction `g`:

    A(N) = g |S(f)| R α / (2π f)²

A wedge is written only if the position error, the tone plus Gaussian runout `σ0`, is inside the write-inhibit limit `T_w`. Averaged over the tone's phase,

    p(A, T) = mean over φ of Q((T − A sin φ)/σ0) + Q((T + A sin φ)/σ0)

An aborted wedge is tried again one revolution later. If aborts were independent, the run of good wedges is geometric and each abort costs `W` wedge times:

    η(A, T) = 1 / (1 + W p(A, T))
    pool write ceiling = 4 nodes × 15 drives × 200 MB/s × η

For band-limited random vibration the residual is Gaussian, so it adds to the runout in quadrature: `σ² = σ0² + (α_rms ρ)²`, with `ρ` the RMS of `g |S| R / (2π f)²` over the band, and `p = 2 Q(T / σ)`.

## What was read, and what it changed

Seagate, *Exos X18 SATA Product Manual*, 100865854 Rev. A (July 2020), text extracted from the PDF on 2026-12-19:

| Read | Used for |
|---|---|
| Track density 482 ktracks/in (average) | Track pitch 25.4 mm / 482,000 = 52.70 nm. The catalog spec assumed 45 nm. |
| Spindle speed 7,200 rpm | Confirms the spec's 8.33 ms revolution. |
| Random rotary operating vibration, 20 to 1,500 Hz: 12.5 rad/s²; "greater than 90% throughput for sequential and random write operations" | The one point the model can be fitted to. |
| Maximum drive-reported temperature 60 °C | One of the two drive limits the skip-band rows use. |
| Sustained transfer rate 270 MB/s at most (18 TB) | Noted beside the twin's 200 MB/s; not adopted. |

The third row contradicts the catalog spec's drive. With the spec's inputs, a tone of about 4 rad/s² takes writes to 90%, and 12.5 rad/s² RMS of random vibration would leave about 1%. A current nearline drive is promised more than 90% there.

So the twin serves two drives:

- **`no-feed-forward`**: the spec's inputs unchanged, `g = 1`.
- **`exos-x18`** (default): the manual's pitch, and `g` fitted so that 12.5 rad/s² RMS, spread evenly over 20 to 1,500 Hz, leaves exactly 90%. That gives **g = 0.2101 (−13.6 dB)**. The manual says "greater than", so a real drive's `g` is no larger and this drive is a lower bound on the real one. The manual's spectrum is "shaped" and its shape is in a figure that was not read; a flat spectrum is an assumption.

Not found: any Dell figure for the chassis's fans (count, speed, blades) or its drive carriers, a servo text for crossover and write-inhibit fractions, or a published feed-forward gain. Those inputs stay estimates.

## Results

Catalog spec's drive, forcing 3 rad/s² at 6,000 rpm (closed form; wedge count with seed 321, 400 revolutions, in brackets):

| Fan rpm | Tone Hz | α rad/s² | A nm | Write share |
|---|---|---|---|---|
| 4,000 | 467 | 0.75 | 0.33 | 0.997 (0.998) |
| 6,000 | 700 | 3.00 | 1.46 | 0.969 (0.962) |
| 6,500 | 758 | 4.57 | 2.28 | 0.837 (0.844) |
| 7,000 | 817 | 7.43 | 3.80 | 0.243 (0.257) |
| 7,700 | 898 | 12.89 | 6.83 | 0.013 (0.005) |
| 8,000 | 933 | 12.21 | 6.56 | 0.015 (0.028) |
| 9,000 | 1,050 | 6.95 | 3.87 | 0.223 (0.227) |
| 10,000 | 1,167 | 4.92 | 2.78 | 0.656 (0.656) |
| 12,000 | 1,400 | 3.53 | 1.83 | 0.932 (0.932) |

Band (write share under 0.9): 6,368.3 to 11,479.2 rpm. Worst 7,784 rpm, 0.0122, 146 MB/s. Reads never below 0.9997.

Fitted drive, worst speed 7,784 rpm in every case:

| Forcing at 6,000 rpm | Peak tone, RMS | Write share at worst | Band |
|---|---|---|---|
| 3 rad/s² | 9.2 rad/s² | 0.981 | none |
| 6 rad/s² | 18.3 rad/s² | 0.777 | 7,378 to 8,289 rpm |
| 12 rad/s² | 36.7 rad/s² | 0.063 | 6,713 to 9,955 rpm |

The band appears once the tone at resonance passes the manual's 12.5 rad/s².

## Where independence fails

`η` assumes each wedge's abort is independent. It is not when the tone dominates: a retry comes exactly one revolution later, when the tone's phase has moved by `f / 120` turns. At 7,700 rpm the tone is 898.3 Hz, 7.486 turns per revolution, so a retry meets the tone half a period on: the same size of excursion with the sign flipped. Wedges that abort keep aborting, and the wedge count gives 0.005 where the closed form gives 0.013. Both are under 2%, so the absolute gap stays inside 0.02 (largest 0.014, at 7,000 rpm) while the relative gap is a factor of 2.5. The closed form is too kind wherever the tone sits near a whole or half multiple of the spindle frequency. `test_where_independence_fails_the_closed_form_is_too_kind` pins it.

## The skip band

    if N* outside [N_lo, N_hi]:                    run N*
    elif T_in + ΔT_ref N_ref / N_lo <= T_max:      run N_lo
    elif N_hi <= the fans' top speed:              run N_hi
    else:                                          run N_lo, over the limit

The fourth branch is not in the catalog spec. With the spec's drive at twice the forcing the band's high edge is 15,179 rpm, past this fan curve's 12,000, so there is nowhere to jump. `skip_with_hysteresis` holds an edge until the demand clears the band by 200 rpm.

Fan curve (estimate): 4,000 rpm at 25 °C inlet, 400 rpm per degree, 12,000 at most. Drive temperature (estimate): inlet plus 12 °C at 6,000 rpm, falling as airflow rises.

The hot-aisle case: 34.25 °C inlet asks for 7,700 rpm. The spec's drive writes at 152 MB/s there. With a 60 °C limit the fans hold 6,368 rpm (drives 45.6 °C, 0.57 times the fan power, 10,800 MB/s). With a 45 °C limit they jump to 11,480 rpm (3.31 times the power, drives 40.5 °C).

## Deviations from the catalog spec

| Spec | Built | Why |
|---|---|---|
| One drive, all estimates | Two drives; the default is fitted to the Exos X18 manual | The manual's tolerance contradicts the spec's drive by a factor of about three in acceleration. The spec's figures are pinned in tests beside the fitted ones. |
| "Writes fall below 90% between 6,370 and 11,480 rpm" as the headline | True of the spec's drive only. The fitted drive keeps 98% at the spec's forcing | Same. |
| Track pitch 45 nm | 52.70 nm on the fitted drive | Read. |
| Feed-forward left out for want of a source | One fitted gain, 0.2101 | The manual gives a point to fit; no gain is published. |
| Band 6,370 to 11,480, worst 7,780 rpm | 6,368 to 11,480 (edges 6,368.3 and 11,479.2), worst 7,784 | The spec rounded to 10 rpm. |
| 5.85 times the fan power | 5.857 from the edges; 5.853 from the rounded edges | Rounding. Served as 5.86. |
| Simulation within 0.015, largest gap 0.012 at 8,000 rpm | Largest 0.014 at 7,000 rpm with 400 revolutions, seed 321 | The spec does not give its revolution count. |
| "The move runs at 146 MB/s at 7,700 rpm" | 146 MB/s is at 7,784 rpm; at 7,700 it is 152 MB/s | Arithmetic. |
| `fan_rpm` on the trace request, `vibration` on every state, a `hot-aisle-write` scenario | A separate route, `GET /api/vibration`, and a page | The trace has no write path and no fan; a scenario would have had to invent both. The default trace is byte-identical. |
| Fan forcing fixed | 3, 6 or 12 rad/s² at 6,000 rpm | It has no published basis and decides the answer. |
| No limit on the jump | A fourth outcome when the high edge is past the fans' top speed | See above. |
| `k` sets 3.0 rad/s² at 6,000 rpm | `k = 0.0343` gives 3.004 | Kept the spec's constant so its table reproduces. |
