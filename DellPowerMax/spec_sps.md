# SPS vault-energy budget (DCI-193)

How much write cache a director's standby power supply (SPS) can still save,
today, at this temperature. The model is `backend/app/sps.py`; the independent
recomputation is `tools/powermax_sps_tables.py` (Gauss-Legendre quadrature of
the closed-form current, its own crossing and probability methods);
`backend/tests/test_sps.py` holds the two together and pins the tables.

## Sources, and what is an estimate

One document was read: Dell's RAS white paper H17064.2 (October 2018), from a
mirror (`sources.json`), for the earlier PowerMax 2000/8000 generation. Dell's
own copies returned 403. It states: lithium-ion SPS modules, two per engine;
they maintain power during vaulting for up to 5 minutes; "the part of global
memory that is saved" is written to the flash I/O modules in multiple copies;
the system resumes once the supplies can support another vault. It does not say
whether only write-pending data is saved, and gives no capacity, resistance,
load, vault write rate, test interval or write-pending policy. Nothing was read
for the 2500/8500.

**Every constant in this file is an illustrative estimate.**

## Model

Pack of N = 14 series cells: `V_oc(s) = V_min + dV s`, `V_min = 3.0 N = 42 V`,
`dV = 1.1 N = 15.4 V`, series resistance R. The director draws P = 450 W
through a converter of efficiency 0.92, so `P_b = P / 0.92`, and
`P_b = I (V_oc - I R)` gives

    I(s) = (V_oc - sqrt(V_oc^2 - 4 P_b R)) / (2R),     ds/dt = -I / (3600 Q).

**Lemma 1 (power collapse).** A real current exists only while
`V_oc^2 >= 4 P_b R`.

**Lemma 2 (voltage cut-off).** Discharge stops when `V_t = V_oc - I R` reaches
`V_min`; there `I = P_b / V_min`, so `s* = P_b R / (V_min dV)`. The charge below
s* is stranded. At power collapse `V_t = V_oc / 2 = sqrt(P_b R)`, so Lemma 1
binds first only if `V_min^2 < P_b R`. Here `V_min^2 = 1764` against
`P_b R` of 147 to 347, so the cut-off always comes first. The engine checks
both, and "empty", on every step.

**Theorem 1 (runtime).** `tau = 3600 Q * integral from s* to 1 of ds / I(s)`.
To first order in R,
`tau ~ (3600 Q / P_b) [V_min (1 - s*) + dV (1 - s*^2) / 2]`, which is 366 s
against 344 s for a new pack: 6% high, and not used.

**Ageing.** `k = exp(-E_a/R_g (1/T - 1/T_ref)) sqrt(t / t_ref)`,
`Q = Q0 (1 - 0.20 k)`, `R = R0 (1 + 0.60 k)`, with E_a = 50 kJ/mol,
T_ref = 25 C, t_ref = 5 y, Q0 = 1.25 Ah, R0 = 0.30 ohm.

**Flush and limit.** `t_flush(D) = 5 s + D / (4 GB/s)`; margin M = 1.25;
`D_max = 4 (tau / M - 5)` GB per director.

**Theorem 2.** The safe write-pending limit is D_max, not a fixed share of
cache. It falls with age and temperature because tau does, so a fixed limit has
a crossing age after which the battery is the constraint.

**Mirrored pair.** A write is lost only if both flushes fail. With the measured
runtime's relative error sigma = 6% taken against the reading, one flush fails
with probability `Phi(-z)`, `z = (1 - 1/M) / sigma = 3.33`. With correlation
rho between the two errors, `P(both) = Phi2(-z, -z; rho)`, computed by
Plackett's identity

    Phi2 = Phi(-z)^2 + (1 / 2 pi) * integral from 0 to asin(rho) of exp(-z^2 / (1 + sin u)) du.

The convention matters. If the error is defined against the true runtime
(`measured = true (1 + sigma Z)`), then `z = (M - 1) / sigma = 4.17` and one
flush fails with 1.6e-5 instead of 4.3e-4. The twin uses the more cautious 3.33
and shows both.

## Table 1: runtime, stranded charge and limit

Values are the engine's; the quadrature agrees within 0.1 s.

| Age | 25 C tau (s) | s* | D_max (GB) | 35 C tau (s) | s* | D_max (GB) |
|---|---|---|---|---|---|---|
| new | 344.2 | 0.227 | 1,081.6 | 344.2 | 0.227 | 1,081.6 |
| 1 y | 286.5 | 0.288 | 896.9 | 238.1 | 0.344 | 742.0 |
| 2 y | 264.2 | 0.313 | 825.6 | 200.2 | 0.393 | 620.5 |
| 3 y | 247.8 | 0.332 | 772.9 | 173.4 | 0.430 | 534.8 |
| 5 y | 222.9 | 0.363 | 693.1 | 135.0 | 0.489 | 412.0 |
| 7 y | 203.6 | 0.388 | 631.5 | 107.5 | 0.537 | 324.0 |

## Table 2: energy divided by power against the model

`naive tau = Q (V_min + dV/2) 0.92 * 3600 / 450`.

| Case | naive tau (s) | model tau (s) | naive D_max (GB) | model D_max (GB) |
|---|---|---|---|---|
| new, 25 C | 457.2 | 344.2 | 1,443.2 | 1,081.6 |
| 5 y, 25 C | 365.8 | 222.9 | 1,150.5 | 693.1 |
| 3 y, 35 C | 320.9 | 173.4 | 1,007.0 | 534.8 |
| 5 y, 35 C | 281.3 | 135.0 | 880.0 | 412.0 |

## Table 3: when a fixed 512 GB limit stops being safe

| Cabinet air | Age (years) |
|---|---|
| 20 C | 24.4 |
| 25 C | 12.3 |
| 30 C | 6.3 |
| 35 C | 3.3 |
| 40 C | 1.8 |

## Table 4: both flushes fail, per power loss

| rho | P(both) |
|---|---|
| 0 | 1.8e-7 |
| 0.5 | 1.7e-5 |
| 0.9 | 1.8e-4 |

These illustrate correlation. They are not a field data-loss rate.

## Sensitivity to the linear curve

A real lithium-ion curve has a knee near empty. Bending the open-circuit
voltage down by up to 1.4 V below 30% charge takes a new pack from 344.2 s to
342.4 s (1,081.6 to 1,075.7 GB) and changes nothing for the old warm rows,
whose cut-off is already above 30% charge. A knee that reached higher would
matter more.

## Dump-all

Saving a whole cache of 1,024 GB per director (an estimate) needs
`1.25 (1024 / 4 + 5) = 326 s`, which only a nearly new pack at 25 C has. Which
policy PowerMax follows was not found.

## Comparison with the one stated figure

The paper's "up to 5 minutes" (previous generation) is 300 s. The model's new
pack runs 344 s, and a flush sized at its limit takes 275 s. This is a
consistency check, not a validation: the constants were not fitted to it.

## In the twin

- `GET /api/poweron?scenario=battery-aging&ageYears=0..10&cabinetC=20..40`
  adds `spsRuntimeS`, `spsStrandedSoc` and `writePendingLimitGb` to the SPS
  self-test step only, and appends the battery sentence to its copy. Without
  the scenario the three keys are absent and the trace is unchanged.
- `GET /api/sps` serves the sweep, replace-by ages and pair table.
- `GET /api/scenarios` lists `power-on` and `battery-aging`.
- UI: `#scenario=battery-aging[&age=5&temp=35]`. The selectors offer the ages
  and temperatures that `frontend/static.json` snapshots.
- `limit_from_runtime_gb` takes a measured runtime directly.
