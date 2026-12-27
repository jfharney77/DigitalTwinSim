# Dell PowerEdge R7715: a per-core licence picks the processor

A 2U, one-socket server for AMD EPYC 9005. Dell's page offers eighteen
processors for the socket, from 8 cores at 125 W to 160 cores at 390 W. Which
one is cheapest per unit of work depends on something outside the box: what
the software charges per core. The twin draws cost per unit of work against
the licence as one straight line per processor, and computes where the
cheapest one changes.

```bash
scripts/dev.sh DellPowerEdgeR7715        # backend :8161, frontend :5334
```

Built for catalog item DCI-322 on 2026-12-19.

## The model

```
work(cpu)          = cores x rate(cpu)
cost_year(cpu, L)  = hardware(cpu) / years + cores x L + energy(cpu)
cost per work      = cost_year / work = intercept + slope x L
best(L)            = the lowest line at L
```

`L` is the licence in dollars per core per year. The default (`amd-clocks`)
takes the rate to be AMD's all-core boost clock, so work is in core-GHz, and
the hardware to be Dell's starting price plus the page's price difference for
the processor, over four years. Energy is off unless a price per kWh is set.

## The trace: `GET /api/licence`

Nine licence prices. The response also carries `menu` (the eighteen rows),
`lines` (intercept and slope per part), `crossovers` (computed), `assumptions`,
`basis` (what is sourced and what is the twin's) and `contrast` (the R6715 and
R7725 twins).

| Phase | Licence $/core/yr | Cheapest per core-GHz | Licence share |
|---|---|---|---|
| `no-licence` | 0 | EPYC 9845 (160 cores), $8.75 | 0% |
| `licence-starts` | 10 | EPYC 9845, $11.83 | 26% |
| `most-cores-lose` | 20 | EPYC 9655P (96 cores), $14.58 | 33.4% |
| `licence-bites` | 100 | EPYC 9655P, $34.10 | 71.5% |
| `f-series-wins` | 300 | EPYC 9575F (64 cores), $82.19 | 81.1% |
| `fewer-faster-cores` | 1,000 | EPYC 9575F, $237.75 | 93.5% |
| `licence-is-the-server` | 2,000 | EPYC 9575F, $459.97 | 96.6% |
| `sixteen-cores-wait` | 5,000 | EPYC 9575F, $1,126.64 | 98.6% |
| `sixteen-cores-win` | 15,000 | EPYC 9175F (16 cores), $3,343.04 | 98.6% |

Crossovers: $14.92 (9845 to 9655P), $268.35 (9655P to 9575F) and $12,617.10
(9575F to 9175F). The signature tour beat, `the-licence-is-the-server`, points
at the `licence-is-the-server` step: $128,000 of licences against $4,471 of
hardware a year.

Two more traces on the same route (`GET /api/scenarios` lists all three, an
unknown id is a 404, `#scenario=<id>` in the UI):

- `?scenario=with-liquid` adds Dell's $851.96 liquid cooling to every part
  over 240 W. The same four parts win; the crossovers move to $16.99, $277.50
  and $13,512.32.
- `?scenario=cube-root` is the catalog item's estimate, on its own axis
  (0, 60, 100, 130, 190, 550, 1,000, 2,000, 5,000): rate =
  ((TDP - 60 W) / cores)^(1/3) and $20,000 for every build. Winners 9845,
  9745, 9655P, 9575F, 9475F, then 9175F from $549.16. Every figure in it is an
  estimate and the response and the page say so.

`POST /api/cost` answers any licence under a reader's assumptions (years,
rate model, hardware basis, liquid cooling, electricity price). `GET
/api/menu` serves the eighteen rows alone.

## What the sourced clocks changed

The catalog item's headline was that above about $550 per core per year the
16-core, 320 W EPYC 9175F is the cheapest. That came from the cube-root
estimate, which gives the 9175F 45% more work per core than the 64-core
9575F. AMD's all-core boost clocks are 4.55 GHz and 4.5 GHz: 1.1% apart. On
those clocks and Dell's listed prices the 9575F wins from $268 and the 9175F
only above about $12,600, and then by a fraction of a percent. What the 9175F
does have is cache: 512 MB of L3 for 16 cores, 32 MB a core against 4 MB. The
twin does not model cache, and says so wherever the 9175F appears.

The item's second lesson holds on both models: no winner at any licence fits
the default heat sink (the winners draw 320 to 400 W against 240 W).

## Invariants (pinned in `backend/tests/`)

- Eighteen processors, with cores and TDP exactly as Dell's page lists them;
  five fit the default heat sink and thirteen do not.
- Cost per unit of work is a straight line in the licence for every part, and
  its slope is one over the per-core rate.
- `best` is the minimum of the formula written out again, for any assumptions
  and licence (property test).
- `best` changes only at the computed crossovers, and the lower envelope never
  falls as the licence rises (property tests).
- With no licence the part with the most work per fixed dollar wins; for a
  large licence the part with the highest per-core rate wins.
- On clocks alone the 9175F can never beat the 9575F by more than its 1.1%
  clock edge.
- No winner in any scenario fits the default heat sink.
- Each step carries all eighteen rows with exactly one winner, and the
  winner's hardware, licence and energy sum to its yearly cost.
- The catalog item's estimate table is reproduced: crossovers 57.54, 90.31,
  127.87, 180.63 and 549.16; $912.99 against $1,595.75 at $2,000; $24.55
  against $123.38 at no licence.
- The default request and `?scenario=amd-clocks` are the same answer.
- The signature tour beat points at the `licence-is-the-server` step and its
  script quotes that step's share and dollars; the tour's one question comes
  on the beat before it.
- Engine, menu, scenarios and tour are pure (AST-checked); the trace is
  deterministic.
- `frontend/test/fixtures/licence.json` is what the engine serves, and the
  chart's arithmetic (`npm test`) agrees with it at every step and crossover.

## Sourced, the twin's own, and unpublished

**Sourced, opened on 2026-12-19** (`sources.json`):

- Dell's US product page: the starting price ($11,899.01), all eighteen
  processors with cores, threads, TDP, base clock, L3 cache and price
  difference, the default heat sink's 240 W label, liquid cooling at $851.96,
  the DIMM sizes, the three fan tiers and their prices, the power supply
  ratings, the chassis and the riser configurations.
- AMD's product page for each of the eighteen processors: all-core boost
  speed, maximum boost, 1kU price, launch date. Cores, TDP, base clock and L3
  agree with Dell's page for every part.

**The twin's model, not a vendor's claim:**

- Work as cores x all-core clock. AMD defines all-core boost as the average
  clock under "a low activity workload"; it is a clock, not a benchmark, and
  the model leaves out cache, memory bandwidth and SMT.
- Hardware as the starting price plus the processor's price difference, with
  nothing else in the build changed (the starting build has one 16 GB DIMM).
- Four years, no resale value.
- Every licence price. They are points on an axis, not any vendor's price
  list. Licence minimums and core factors are not modelled.
- Energy as the processor's TDP all year (off by default).
- That every part over 240 W takes the liquid option (`with-liquid` only).
- The whole `cube-root` scenario: the clock rule, its 60 W uncore and the
  $20,000 hardware price.
- The map is a logical drawing. The processor's cooling is drawn beside the
  socket; it sits on it.

**Quoted, not re-read:**

- 24 DIMM slots, from Dell's Installation and Service Manual as the catalog
  item read it on 2026-12-15. The manual's pages answered HTTP 403 today.

**Unpublished here:**

- Which processor needs which heat sink and which fan tier. Dell's thermal
  restriction matrix is in the R7715 technical guide, which answered HTTP 403
  from five regional addresses. No cell of it is in this twin, so the twin
  does not use `twinkit/restrictions.py`; it uses only the 240 W printed in
  the default heat sink's own name. The page lists no heat sink for parts
  over 240 W other than liquid cooling.
- The year in the header is the processor family's launch year from AMD's
  pages, not a Dell launch date.
