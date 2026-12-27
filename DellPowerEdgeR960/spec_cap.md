# A power cap across the R960's four sockets (DCI-253)

Status: built 2026-12-19. Route `GET /api/cap`, page `#cap`. The placement trace
(`GET /api/placement`) and the tour are unchanged and still state no wattage.

Code: `twinkit/dvfs.py` (the law and the two splits), `backend/app/powercap.py`
(the R960's constants and the served answer), `tools/r960_cap_tables.py` (a
second implementation that shares no code), `backend/tests/test_powercap.py`
and `test_powercap_tool.py`, `twinkit/tests/test_dvfs.py`.

Every power and timing constant below is an estimate. Dell and Intel publish no
per-socket power-versus-clock curve for this server. A per-socket cap target is
a policy question the twin asks. It is not presented as a Dell or iDRAC feature.

## The question

A four-socket server under a power cap has to decide which socket gives up
watts. The model answers that for two cases: all four sockets equally loaded,
and one socket holding a hot shard with twice the load.

## The model

Socket `i` runs at clock fraction `x_i = f_i / f_max` in `[x_min, 1]`.

| Symbol | Meaning | Value | Tag |
|---|---|---|---|
| `P_s` | static watts per socket | 100 W | estimate |
| `D` | dynamic watts per socket at full clock | 250 W | estimate |
| `x_min` | clock floor | 0.4 | estimate |
| `a` | share of a NUMA-aware query's time that scales with the clock | 0.45 | estimate |
| `m` | the rest (waiting on memory) | 0.55 | estimate (`1 - a`) |
| `m'` | the memory term of an interleaved query | 0.784 | from the trace: `m x 1.525 / 1.07`, both illustrative |
| `L` | loads with a hot shard on socket 4 | (1, 1, 1, 2) | estimate |

- **Power.** `P(x) = P_s + D x^3`: 350 W at full clock, 116 W at the floor.
  Four sockets draw 464 W to 1,400 W. The cap `C` binds `sum P_i <= C` and
  covers the processors only.
- **Time.** `t(x) = a / x + m`, so `t(1) = 1` for a NUMA-aware query and
  `t'(1) = 0.45 + 0.784 = 1.234` for an interleaved one.
- **Rate.** `r(x) = 1 / t(x) = x / (a + m x)`.

## Even load: the equal split is optimal

**Claim.** For identical sockets with independent queues, `sum r(P_i)` under
`sum P_i = C` is largest at `P_i = C / 4`.

**Proof.** `dr/dx = a / (a + m x)^2 > 0` and
`d2r/dx2 = -2 a m / (a + m x)^3 < 0`, so `r` is increasing and concave in `x`.
`x(P) = ((P - P_s) / D)^(1/3)` is increasing and concave in `P` on `P > P_s`
(its second derivative is `-(2/9) D^(-1/3) (P - P_s)^(-5/3) < 0`). An increasing
concave function of a concave function is concave, so `r(P)` is concave. By
Jensen's inequality `(1/4) sum r(P_i) <= r((1/4) sum P_i)`, with equality only
at the equal split because the concavity is strict. The clamp at `x = 1` keeps
`r(P)` concave (it becomes flat), and the floor only removes splits. ∎

**Interleaved.** Every query touches all four sockets' memory, so the system
moves at `min_i r_i`. With identical `r` the largest minimum under a fixed sum
is also the equal split: any split with a socket above `C / 4` has one below.

`test_equal_split_is_optimal_for_identical_loads` moves watts between two
sockets and checks that the sum and the minimum both fall. The tool searches
every split on a 5 W lattice at 1,000, 800 and 700 W and finds none above the
equal split.

## Hot shard: split by load

Placement is NUMA-aware, so socket 4 serves its shard alone. Queries arrive in
the mix `L`, so the service level is `s = min_i r_i / L_i`.

For a target `s`, socket `i` needs `r_i >= s L_i`, which is
`x_i(s) = max(x_min, a / (1 / (s L_i) - m))`, and the target is out of reach if
`1 / (s L_i) <= m` or the clock comes out above 1.

**Monotonicity.** `a / (1 / (s L_i) - m)` rises with `s` wherever it is
defined; the `max` with a constant keeps that; `P` rises with `x`. So
`W(s) = sum P(x_i(s))` is non-decreasing in `s`, the feasible set `{s : W(s) <=
C}` is an interval starting at the floor's service, and bisection finds its
upper end. Sockets whose need is below the floor sit at the floor and are served
faster than the mix can use. Watts the plan does not need are left unspent. ∎

The tool reaches the same numbers another way: it gives socket 4 `w` watts and
each other socket `(C - w) / 3`, notes that the first term of
`min(r_other, r_4 / 2)` falls with `w` and the second rises, and takes the
maximum by ternary search, then checks every 2 W.

## Results (estimates)

Even load, equal split:

| Cap | Clock | NUMA-aware rate | Interleaved, of its own full clock | Interleaved, absolute |
|---|---|---|---|---|
| 1,400 W | 1.000 | 100.0% | 100.0% | 0.810 |
| 1,200 W | 0.928 | 96.6% | 97.3% | 0.788 |
| 1,000 W | 0.843 | 92.3% | 93.7% | 0.759 |
| 800 W | 0.737 | 86.2% | 88.5% | 0.717 |
| 700 W | 0.669 | 81.8% | 84.7% | 0.687 |

A 29% cut (1,400 to 1,000 W) costs 7.7% NUMA-aware and 6.3% interleaved; half
power costs 18.2% and 15.3%. NUMA-aware stays faster in absolute terms at every
cap.

Hot shard on socket 4:

| Cap | Even split | By load | By load, watts (1, 2, 3, 4) | Used | Gain |
|---|---|---|---|---|---|
| 1,400 W | 0.5000 | 0.5000 | 116, 116, 116, 350 | 698 W | 0.0% |
| 1,200 W | 0.4832 | 0.5000 | 116, 116, 116, 350 | 698 W | 3.5% |
| 1,000 W | 0.4615 | 0.5000 | 116, 116, 116, 350 | 698 W | 8.4% |
| 800 W | 0.4308 | 0.5000 | 116, 116, 116, 350 | 698 W | 16.1% |
| 700 W | 0.4091 | 0.5000 | 116, 116, 116, 350 | 698 W | 22.2% |
| 600 W | 0.3789 | 0.4625 | 116, 116, 116, 252 | 600 W | 22.0% |

Splitting by load holds the uncapped service down to 698 W
(`3 x 116 + 350`). With no cap it gives the same service on 702 W less.

## Sensitivity

The cut is 1,400 to 1,000 W, even load, NUMA-aware. `D / P_s` is swept with a
full socket held at 350 W; the compute share `a` is swept from 0.2 to 0.7. The
cost is `a (1 - x) / (a + (1 - a) x)`, so the share at which it equals `c` is
`a = c x / ((1 - x)(1 - c))` (the tool finds the same point by bisection).

| `D / P_s` | Clock at 1,000 W | Cost at `a = 0.45` | `a` where the cost is 5% | `a` where it is 15% |
|---|---|---|---|---|
| 1.5 | 0.806 | 9.8% | 0.219 | outside the range |
| 2.0 | 0.830 | 8.4% | 0.257 | outside the range |
| 2.5 (the twin's) | 0.843 | 7.7% | 0.284 | outside the range |
| 3.0 | 0.852 | 7.2% | 0.304 | outside the range |
| 3.5 | 0.859 | 6.9% | 0.319 | outside the range |
| 4.0 | 0.863 | 6.7% | 0.332 | outside the range |

Over the whole sweep the cut costs 3.1% to 14.4%. It crosses 5% at a compute
share between 0.22 and 0.33 and never reaches 15% inside the range. The lesson
(a concave rate, and a socket that sets the pace) does not depend on the
constants; the percentages do.

## Where this differs from the catalog spec

| Spec | Built | Why |
|---|---|---|
| Even cap at 1,000 W with a hot shard: 0.462 | 0.4615 (0.461 to three places) | The value is 0.46145. The spec rounded 0.4615 a second time. The 8.4% gain is right. |
| By load at 600 W: 0.463 | 0.4625 (0.462 to three places) | The value is 0.46246. Same double rounding. The 22.0% gain is right. |
| Step 6 names "where the cost crosses 5% and 15%" | 5% is crossed at `a` = 0.22 to 0.33; 15% is not reached anywhere in the sweep (largest 14.4%) | Computed. |
| Sensitivity "with the DCI-050 harness" | A closed form in `powercap.py`, a bisection in the tool | No shared sweep harness is on this branch. |
| `twinkit/dvfs.py` shared with DCI-084 | Created here; `PhysicsAIFactory` and `NvidiaGraceCPU` keep their own clock models (`twinkit/capcount.py` for Grace) | Those components belong to other work in this pass. Their voltage laws also differ from the cubic used here. |
| A panel on the placement page, bars on `NodeView` | Its own page, `#cap`, with the bars on `NodeView` there | The placement page's traffic overlay already writes on the processors. `#cap=<watts>,<policy>,<workload>` links a choice. |
| `CapState` fields | As listed, plus `load`, `serviceOfUncapped`, `byLoadGainPercent`, and the tables and sweep in the same answer | The page needs them and they are computed from unrounded values. |

## What the model leaves out

- Memory, fans, drives and cards are outside the cap. Counting them shrinks the
  share of the box a clock change can move.
- A socket's watts follow its clock, not how busy it is. Under an even cap the
  three over-served sockets are charged their whole share; a real idle socket
  would draw less, which narrows the gap between the policies in watts but not
  in service.
- Real capping is enforced by firmware and may not accept per-socket targets.
- One clock per socket, no per-core states, no turbo, no thermal limit.
