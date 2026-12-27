# When the 90 TB SmartPools move can run (DCI-243)

Built 2026-12-19. Code: `backend/app/move_plan.py` (pure), served by
`GET /api/move-plan?start=&target=&level=`, drawn on `#planner`. An
independent reckoning is in `tools/f910_move_schedule.py`;
`backend/tests/test_move_plan.py` compares the two.

Everything here is an estimate. Dell publishes no job throughput, no read
service time and no client profile. What Dell does publish is quoted in
section 6.

## 1. The rate

The move reads from the F600 pool and writes protected stripes to the F910
pool. With every resource to itself it moves file data at

    R_max = min(R_read, R_write / a)

- `R_read` = 4 F600 nodes x 4 GB/s (assumed) = 16 GB/s.
- `R_write` = 3 F910 nodes x 6 GB/s (assumed) = 18 GB/s of physical writes.
- `a`, write amplification. The twin's +2d:1n bound puts at most two stripe
  units on a node (one node lost must cost no more units than there is
  parity). Three nodes hold six units, two of them parity: a 4+2 stripe,
  `a = 6/4 = 1.5`. So 90 TB of files is 135 TB written. The tool gets the
  same figure by laying the stripe out unit by unit and counting.

`R_max = min(16, 18 / 1.5) = 12 GB/s`, write-bound. At full speed each F910
node receives `12 x 1.5 / 3 = 6 GB/s` over a back end of 2 x 100 GbE
(Dell), which is 2 x 12.5 = 25 GB/s. The network is not the bound.

## 2. Impact level as a share

A Job Engine impact policy is modelled as the share `phi` of the bottleneck
the job takes: LOW 0.1, MEDIUM 0.3, HIGH 0.6. The job moves `phi x R_max`.

| Level | phi | Rate | 90 TB takes |
|---|---|---|---|
| LOW | 0.1 | 1.2 GB/s | 20.83 h |
| MEDIUM | 0.3 | 3.6 GB/s | 6.94 h |
| HIGH | 0.6 | 7.2 GB/s | 3.47 h |

0.1 and 0.3 are Dell's own ceilings ("10 percent or less", "30 percent or
less") on *Job Engine allocated resources*. Dell does not say what share of
a pool the Job Engine is allocated, so reading them as shares of the
bottleneck is an assumption. HIGH is "maximum amount of Job Engine
allocated resources" with no number; 0.6 is assumed.

## 3. Client latency

Clients load the same bottleneck with utilisation `rho`. Take the
bottleneck as one M/M/1 server with mean service time `S` = 0.5 ms
(assumed), shared by clients and job, so its utilisation is `rho + phi`.

For M/M/1 with arrival rate `lambda` and service rate `mu = 1/S`, the
response time (wait plus service) of a first-come-first-served customer is
exponential with rate `mu - lambda`. (Condition on the number found in the
system, which is geometric; a geometric sum of exponentials is
exponential.) So `P(T > t) = exp(-(mu - lambda) t)`, the mean is
`S / (1 - rho - phi)`, and setting the tail to 1% gives

    p99 = ln(100) S / (1 - rho - phi)

The target `p99 <= L` bounds the job's share:

    phi_max(rho) = 1 - rho - ln(100) S / L

With S = 0.5 ms and L = 5 ms, `ln(100) S / L = 0.4605`:

| Client load | phi_max | Highest level that fits | p99 there |
|---|---|---|---|
| 0.10 night | 0.439 | MEDIUM | 3.84 ms |
| 0.30 shoulder | 0.239 | LOW | 3.84 ms |
| 0.45 working day | 0.089 | none | 4.19 ms with no job |

HIGH at night is 7.68 ms and LOW by day is 5.12 ms, both over.

The tool checks the formula two ways that do not use it: bisection on the
distribution, and a seeded simulation of 400,000 customers through
Lindley's recursion `W' = max(0, W + S - A)`. Simulated p99 at 40% load is
3.85 ms (formula 3.84) and at 70% is 7.69 ms (formula 7.68).

Where M/M/1 is a fair first cut: many independent readers make arrivals
close to Poisson, and it has one free parameter. Where it is not: a real
pool is many servers, not one (that pools variance and helps); reads on
flash are not exponential; and the job is modelled as extra customers of
the same kind, where a real restriper issues large sequential I/O that
OneFS throttles by worker count. Section 5 shows the conclusion is
sensitive to the second of these.

## 4. The schedule, and why greedy is optimal

Rule: in each hour `h`, run the highest level with
`phi <= phi_max(rho(h))`, else pause.

Claim: among schedules that keep the target in every hour, this one
finishes first. Proof: let `A(h)` be the set of shares admissible in hour
`h` (0, and each level whose p99 at `rho(h)` is at or under `L`). `A(h)`
depends only on `rho(h)`, not on what ran in any other hour, and progress
by time `T` is `R_max` times the integral of `phi` over `[0, T)`. Greedy
picks `g(h) = max A(h)`. Any admissible schedule `f` has `f(h) <= g(h)` for
every `h`, so its progress by any `T` is at most greedy's, and it cannot
reach 90 TB sooner. The argument needs only that choices do not couple
across hours. It would fail with a cap on level changes or a cost for
pausing, and the model has neither.
`test_greedy_is_as_fast_as_any_plan_that_keeps_the_target` checks it
against random admissible schedules.

Assumed profile: 0.10 from 22:00 to 06:00, 0.30 from 06:00 to 09:00 and
18:00 to 22:00, 0.45 from 09:00 to 18:00. From Dell's default 22:00:

| Plan | Hours | Ends | Worst p99 | Keeps 5 ms |
|---|---|---|---|---|
| Greedy | 6.94 | 04:56 next day | 3.84 ms | yes |
| LOW until done (Dell's default policy) | 20.83 | 18:50 next day | 5.12 ms | no |
| HIGH until done | 3.47 | 01:28 | 7.68 ms | no |
| LOW in working hours only | 61.83 | 11:50, third working day | 5.12 ms | no |

A drive fails in the F910 pool at 01:00, three hours in, with 38.88 TB
moved. Dell: "By default, FlexProtect is the only job allowed to run if a
cluster is in degraded mode. Other jobs will automatically be paused." With
an assumed six-hour rebuild (to 07:00):

| Plan | Hours | Ends |
|---|---|---|
| Greedy after the pause | 25.94 | 23:56 the next night |
| MEDIUM by night only | 27.94 | 01:56, second night |

## 5. If reads are burstier

Replace the exponential service time with a two-phase hyperexponential of
the same mean and squared coefficient of variation `c2` (balanced means):
phase 1 with probability `p = (1 + sqrt((c2 - 1)/(c2 + 1)))/2` and rate
`2p/S`, phase 2 with rate `2(1 - p)/S`. Pollaczek-Khinchine gives the
response-time transform `(1 - rho) B(s) s / (s - lambda (1 - B(s)))`. For
this `B` it is a ratio with a quadratic denominator, so the response time
is a mix of two exponentials whose rates are the quadratic's roots, and the
p99 is found by bisection (`bursty_p99_ms`). The tail starts at 1, its mean
equals Pollaczek-Khinchine's, and the tool's simulation of the same queue
agrees within 1% (7.82 against 7.87 ms at 20% load, 10.80 against 10.84 at
40%, 400,000 customers each).

At `c2 = 4` the idle server's own p99 is 5.37 ms. A 5 ms target is met at
no load, so no level fits at any hour. At an 8 ms target the load limit is
0.214, which leaves LOW by night and three nights for the move. So the
bracket is: one night at MEDIUM if reads are exponential, not at all on a
5 ms target if they are this bursty. "MEDIUM by night" is a result of the
M/M/1 assumption, not a robust conclusion.

The shortcut the catalog item suggested, `ln(100)` times the
Pollaczek-Khinchine mean, puts the `c2 = 4` limit at a load of 0.319.
Simulated at that load the p99 is 9.5 ms, nearly twice the target, so the
shortcut is not used.

Rates: if the assumed per-node rates are doubled, `R_max` is 24 GB/s and
every duration halves (MEDIUM 3.47 h). Halved, MEDIUM needs 13.9 h and no
longer fits one night. The latency side does not depend on the rates.

Out of scope: inline data reduction (on by default) lowers physical writes
and moves the bound toward the read side; SmartPools transfer limits; the
extra raw space a file holds mid-move.

## 6. What Dell says (read 2026-12-19)

- Storage Tiering with Dell PowerScale SmartPools: the four impact
  policies with "10 percent or less", "30 percent or less" and "maximum"
  of Job Engine allocated resources; "The default schedule for the file
  pool policy engine process is every day at 10 p.m., and with a low
  impact policy."
- PowerScale OneFS Best Practices: FlexProtect alone runs in degraded mode
  and other jobs pause; "schedule the SmartPools job to run during
  off-hours"; "Exclusion sets: These jobs cannot run together (FlexProtect
  and AutoBalance)". The page does not list which set SmartPools is in or
  any job priority, so the pause rests on the degraded-mode sentence.

## 7. Where this differs from the catalog item

| Item said | Built | Why |
|---|---|---|
| Dell publishes no impact fractions | LOW 0.1 and MEDIUM 0.3 labelled as Dell's, HIGH 0.6 assumed | The SmartPools paper states 10% and 30% of Job Engine resources; the mapping to the bottleneck is still an assumption |
| LOW-only is a comparison case | Named as Dell's default (22:00, LOW) | Same paper |
| Back-end ports are 25 GB/s each | 12.5 GB/s each, 25 GB/s a node | 100 Gb/s is 12.5 GB/s |
| After a drive failure the remaining 51 TB rolls to the next night, another 3.9 h | Two plans: night-only ends 01:56 on the second night (3.94 h into it); greedy ends 23:56 | The item's own greedy rule runs LOW on the shoulders, which moves 25.92 TB before 22:00 |
| Exclusion sets and FlexProtect's priority pause the move | Degraded-mode rule quoted instead | It is what the page read says |
| M/G/1 moves phi_max; keep the conclusion as a bracket | Exact M/H2/1 tail; at c2 = 4 a 5 ms target is unattainable | The mean-times-ln(100) shortcut is off by a factor of two when simulated |
| Optional `movePlan` field on the `move` step | A link from the move step to `#planner`; nothing on the trace | The pass keeps every golden-pinned answer byte-identical |
| LOW takes 20.8 h | 20.83 h | Rounding |
