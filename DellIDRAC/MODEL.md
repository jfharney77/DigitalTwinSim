# The predictive-failure model

This file derives the equations behind the `predictive-failure` scenario
(`backend/app/prognostics.py`, narrated by `backend/app/predictive.py`) and
says what they leave out. Every constant, with its unit and source, is in the
`CONSTANTS` table at the top of `prognostics.py`; the tests in
`backend/tests/test_predictive_failure.py` check each result below against a
hand calculation.

What is Dell's and what is not. Dell documents that iDRAC monitors fans and
power supplies without an agent, reads fan speed as `RPMReading` every five
seconds, keeps a System Event Log, sends alerts by email, SNMP and remote
syslog, streams telemetry with the Datacenter licence, and reports FAN0000 and
FAN0001 when a fan falls below its lower warning and lower critical
thresholds. Dell's telemetry article says the stream "can be fed to popular
analytics tools to predict failure events". No Dell document read for this
scenario describes a fan-bearing or power-supply trend predictor inside iDRAC.
The wear curves, the thresholds' values, the efficiency sensor, the noise and
the detector below are this twin's illustration, and the page says so.

## Wear law

Each part carries a wear fraction `w`, zero before an onset day and then

    w(t) = ((t - t_on) / D) ** beta

reaching 1, the hard failure, at `t_on + D`. This is the shape of the Weibull
cumulative hazard: with `beta > 1` the damage accumulates slowly and then
accelerates, which gives the knee the spec asks for. The fan uses `beta = 3`
(onset day 8, `D = 32`, failure day 40), the supply `beta = 2` (onset day 14,
`D = 40`, failure day 54). These are teaching values, not field data.

## Fan: a torque balance

A fan's motor torque falls roughly linearly with speed, from a stall torque
`T_s` at rest to zero at the no-load speed `w_0`. The load is aerodynamic
torque `k w^2` plus bearing drag `T_b`, taken as a constant (Coulomb) torque.
Write `u` for speed over the healthy operating speed `w_h`, `rho = w_h / w_0`
(0.80), `S = T_s / (k w_h^2)` and `phi = T_b / (k w_h^2)`. The balance is

    S (1 - rho u) = u^2 + phi

At the healthy point `u = 1` and `phi = phi_0` (0.05), so
`S = (1 + phi_0) / (1 - rho) = 5.25`. For any drag the speed is the positive
root of

    u^2 + S rho u + (phi - S) = 0

and, inverted, the drag that gives speed `u` is `phi(u) = S (1 - rho u) - u^2`.
The drag at the lower critical threshold `u_c = 0.75` is
`phi_c = 5.25 x 0.4 - 0.5625 = 1.5375`. Drag rises linearly with wear,
`phi = phi_0 + (phi_c - phi_0) w`, so `w = 1` is exactly the speed at which
FAN0001's condition would hold. The healthy speed at the scenario's 60 % duty
is 9,600 rpm and the critical one 7,200 rpm (illustrative: Dell does not
publish the threshold values).

Limiting cases: `w = 0` gives `u = 1`; `w = 1` gives `u = 0.75`; speed falls
monotonically with wear (tested on a grid).

## Power supply: capacitor ESR

Output electrolytic capacitors lose electrolyte and their equivalent series
resistance (ESR) rises; a rise past three times the initial value is the usual
end-of-life criterion. Take ESR linear in wear, `ESR = ESR_0 (1 + 2 w)`.

The capacitors carry the AC part of the rectifier's output current. For a
resonant (LLC) converter that current is close to a full-wave rectified sine
of peak `I_p`. Its RMS is `I_p / sqrt 2` and its mean `2 I_p / pi`, so the AC
part is

    I_ac^2 = I_p^2 / 2 - 4 I_p^2 / pi^2 = I_avg^2 (pi^2 / 8 - 1)

giving `I_ac = 0.4834 I_o`. The extra loss at end of life over the healthy
figure is

    dP_eol = (0.4834 I_o)^2 ESR_0 (3 - 1)

With the scenario's load, each supply carries half of 1,259.4 W (1,240 W of IT
load plus six fans at 60 % duty, `6 x 15 x 0.6^3 = 19.4 W`), so
`P_o = 629.7 W`, `I_o = 52.5 A`, `I_ac = 25.4 A` and `dP_eol = 1.93 W`.
Efficiency is the healthy curve (copied from the R760 thermal twin: 0.9528 at
57 % load) with the extra loss added on the input side:

    eta(w) = P_o / (P_o / eta_0 + dP_eol w)

which falls from 95.28 % to 95.00 % at end of life, about a quarter of a
percentage point. Ripple is taken as proportional to ESR (40 mV to 120 mV) and
the internal temperature rises by `8 K/W x dP_eol w`, about 15 K at end of
life.

## Noise

Each daily reading carries a seeded Gaussian draw (Irwin-Hall: twelve
uniforms minus six, variance exactly 1) from a 64-bit linear congruential
generator keyed by the seed and the part. Fan speed has 0.3 % one-sigma noise;
supply efficiency 0.01 percentage points. Expressed as wear at the healthy
point, by the slope of the inverse map, these are

    sigma_w,fan = (S rho + 2) x 0.003 / (phi_c - phi_0) = 0.0125
    sigma_w,psu = P_o x 1e-4 / eta_0^2 / dP_eol

## Detector

Every reading is turned back into a wear estimate through the inverse maps
above. Estimates inside a three-sigma deadband are dropped. The rest of the
last ten days are straightened with `z = w ** (1 / beta)`, which under the wear
law is exactly linear in time, `z = (t - t_on) / D`, and an ordinary least
squares line is fitted through them (at least five points, positive slope).
The line reaches `z = 1` at the projected crossing. An alert is raised when the
crossing is seven days away or less on two consecutive days; the part is
swapped two days later and the slot's history cleared.

With the noise off the fit recovers `t_on + D` exactly (tested for both parts
and several onsets). A flat signal never alerts.

## Counterfactual

The same seed and the same wear with no detector. On day 40 the fan reaches
`w = 1` and stops. Using the R760 thermal twin's fan law (airflow linear in
duty, power cubic), the five survivors need 6/5 of the duty to move the same
air, and fan power changes by `5 x 1.2^3 / 6 = 1.44`. On day 54 the supply
fails. The host then draws 1,240 W plus 28.0 W of fans, above
`1.05 x 1,100 W = 1,155 W`, so by the thermal twin's rule the surviving supply
trips after 30 s of sustained overcurrent and the host goes dark. The 1,240 W
load is chosen above one supply's trip level on purpose, so that the pair is
not redundant at this load.

## Seed sweep

`sweep()` runs 250 seeds per part kind. Each seed puts three parts on test:
one that fails inside the window (onset day 2 to 20, duration 20 to 36 days),
one that never wears, and one that wears too slowly to fail within the window
plus twice the horizon. A detection is an alert at least 3 days before the
noise-free failure day and no more than 14 days before it. A false alarm is an
alert on a part whose failure is more than 14 days away or never comes.
Results at the time of writing: fan 250 of 250 detected (lead 3.75 to 7.47
days), supply 248 of 250 (lead 3.14 to 8.56 days), no false alarms on 500
non-failing parts each. The test asserts at least 95 % detection, a minimum
lead of 3 days and under 5 % false alarms.

## What the model does not capture

- **The efficiency sensor is optimistic.** iDRAC reports supply input and
  output power, but a power meter good to a percent or two cannot resolve a
  drift of a quarter of a percentage point, let alone 0.01-point noise. The
  noise figure assumes a daily average removes nearly all random error and
  that the meter's systematic error is constant. A real detector would more
  likely watch ripple, internal temperature or a manufacturer's own health
  register, which the twin does not claim iDRAC exposes.
- **Fan control is open loop here.** iDRAC's fan control raises duty when
  temperatures rise, which would partly hide a slowing fan and make speed at
  fixed duty a poorer signal. The scenario holds duty, load and inlet constant.
- **Not every failure wears out first.** Sudden failures (a connector, a
  shorted component, a seized bearing with no warning) have no trend, and a
  trend detector cannot see them. The sweep only tests parts that wear along
  the assumed law.
- **One law, known exponent.** The detector straightens with the true
  `beta`. A real part's wear law is unknown and varies; fitting the wrong
  exponent would bias the projection.
- **No vibration or acoustic signal**, which is how bearing wear is usually
  found first in rotating machinery.
- **Daily means only.** The sensor reads every five seconds; the twin keeps
  one value a day.
