# How a static HUD ages on this panel (DCI-143)

`backend/app/aging.py` is the model; `backend/app/years.py` runs it as the
`years-of-hud` scenario (`GET /api/aging`); `scripts/aging_tables.py` prints
every table below from the code. **Every constant is an estimate.** No Dell
or LG Display figure is used, and the result is a mechanism with ranges,
not a burn-in date for the AW3926QW.

## The model

One state variable per zone, the equivalent damage D.

- Efficiency at constant drive, a stretched exponential:
  η = exp(−D^β), 0 < β ≤ 1.
- Stress rate, a power law in drive and an Arrhenius factor in temperature:
  dD/dt = A(T) · (L_drive / L_ref)^n / τ_ref,
  A(T) = exp((E_a / k)(1/T_ref − 1/T)).
- Variable stress accumulates in D (time-transformation), so only D carries
  history: the order of bright and dim hours does not matter beyond it.
- Compensation keeps the zone on target by raising its drive to 1/η, which
  is extra stress: dD/dt = k · exp(n·D^β), k = A(T)(L/L_ref)^n / τ_ref.
  The drive is capped at 1 + h, reached at D* = (ln(1 + h))^(1/β).
- After the cap, the drive is pinned, dD/dt = k(1 + h)^n is constant, and the
  luminance deficit 1 − (1 + h)·η grows. It is *visible* at the contrast
  threshold c, at D_v = (ln((1 + h)/(1 − c)))^(1/β). Pixel shift multiplies c
  (an edge becomes a ramp); it does not slow aging.

## Closed forms

Time to the compensation limit at constant L:

    T(L) = τ_ref · (L_ref / L)^n · ∫₀^{D*} exp(−n·D^β) dD / A(T)

so T ∝ L^(−n) exactly. τ_ref is fixed by T(300 nits, 40 °C) = 10,000 h, the
twin's own illustrative budget, so the new model agrees with the nit-hour
ledger at that point only. After the limit, the time to visible is
(D_v − D*) / (k(1 + h)^n). The share of the limit time that compensation
itself spends is ∫₀^{D*} exp(−n·D^β) dD / D*.

The integrator (`aging.step`) is RK4 on D with each substep moving D by at
most 1% of D*, cut exactly at D*, then exact after it. The tests hold it to
the closed forms.

## Parameters

| Constant | Value | Swept | Source |
|---|---|---|---|
| β | 0.6 | 0.5 to 0.7 | estimate; the stretched-exponential form widely fitted to OLED lifetime data |
| n | 1.7 | 1.5 to 1.9 | estimate; the range usually reported for the luminance acceleration exponent |
| h (drive headroom) | 15% | 10 to 20% | estimate |
| E_a | 0.4 eV | 0.3 to 0.5 | estimate |
| panel temperature | 40 °C lit (35 dark scene, 45 full-field white) | — | estimate; the twin has no thermal field |
| c (visible deficit) | 2% | 1 to 3% | estimate; a HUD edge on mid-grey |
| pixel-shift factor on c | 1.5× | 1 to 2× | estimate |
| bottom-row extra temperature | 0 °C | 0 to 5 | estimate, optional |
| calibration | 10,000 h at 300 nits | — | the twin's own illustrative budget |

The "typical published range" for β and n is stated from the general
literature, not from a paper read for this twin; no source was opened for
them.

## Tables

Hours to the compensation limit at 40 °C:

| Zone luminance | Nit-hour ledger | n = 1.5 | n = 1.7 | n = 1.9 |
|---|---|---|---|---|
| 60 nits (scene) | 50,000 | 111,803 | 154,258 | 212,835 |
| 250 nits (HUD) | 12,000 | 13,145 | 13,634 | 14,140 |
| 300 nits | 10,000 | 10,000 | 10,000 | 10,000 |
| 550 nits | 5,455 | 4,028 | 3,569 | 3,161 |
| 1,300 nits | 2,308 | 1,109 | 827 | 617 |

The `years-of-hud` scenario (the session's HUD picture, four hours a day):

- the HUD zone ages 11.31 times faster than the scene, where the ledger says
  4.17;
- compensation limit at 9.34 years, visible at 11.49 years (3,141 hours, or
  785 days, after the limit); 12.65 years with pixel shift; the scene zones
  reach their limit at about 106 years;
- compensation cost 0.864; a zone 5 °C warmer has 0.79 of the life; a
  two-stack tandem emitter about 3.25 times as much.

## What the sweep shows

The calibration pins the life at 300 nits and 40 °C, so the limit date
moves only with n (9.0 to 9.7 years). β and h move only the visible date
(10.9 to 12.7 years), and E_a moves only a zone that is warmer than the
reference (0.84 to 0.75 of the life at +5 °C). Across every range the HUD
gap stays above twice the ledger's.

One consequence of β < 1 to know before reading the gauges: the stretched
exponential falls fastest at the start, so a new zone spends its headroom
quickly at first (the HUD zone has 77% left after one year) and slowly
after.

## Left out

Logo and static-region detection, longer refresh cycles, per-primary
(colour) aging, and any thermal field.
