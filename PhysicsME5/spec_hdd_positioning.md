# Scattered reads on a 7,200 rpm drive and a RAID 6 set (DCI-278)

Status: built 2026-12-19. Code: `twinkit/hdd.py` (the model), `backend/app/hddmodel.py`
(pinned tables and the served payload), `GET /api/drive-model`, `#drive-model` in the UI.
Second implementation: `tools/hdd_stripe_tables.py`. Tests: `twinkit/tests/test_hdd.py`,
`backend/tests/test_hdd_model.py`, `frontend/test/driveModel.test.ts`.

The engine is untouched. No constant moved, every existing trace and golden digest is
byte-identical, and the model is served on its own route.

## Inputs

| Symbol | Meaning | Value | Basis |
|---|---|---|---|
| rpm | spindle speed | 7,200 | Seagate Exos X20 datasheet (WD HC560 agrees) |
| R_out | outer-track sustained rate | 285 MB/s | Exos X20 datasheet. HC560 prints 291. The catalog spec used 270. |
| t_min | track-to-track seek | 0.5 ms | estimate; neither datasheet prints a seek time |
| t_full | full-stroke seek | 16 ms | estimate |
| rho | inner ÷ outer data radius | 0.45 | estimate; no inner-zone rate is printed |
| capacity | per drive | 20 TB | the preset's drive |

Both datasheets print "average latency 4.16 ms", which is half a revolution at 7,200 rpm
(8.333 ms ÷ 2), so it settles nothing beyond the speed.

## One drive

**Seek.** `t(d) = t_min + (t_full − t_min)·√d` for a stroke fraction d, and 0 for d = 0. A
constant-acceleration arm covers distance as the square of time. No coast segment was added:
no datasheet gave an average seek to fit one against.

**Zoning.** Bytes are laid out by area. With f the logical position (0 at the outer edge) and
the outer radius 1, `r(f) = √(1 − f(1 − ρ²))`, the rate is `R_out·r(f)` and the arm position
is `x(f) = (1 − r)/(1 − ρ)`.

**Streaming.** Reading the whole drive takes `∫₀¹ df / (R_out·r(f)) = 2 / (R_out(1 + ρ))`, so
the whole-drive mean is `R_out(1 + ρ)/2` = 206.6 MB/s, between 285 at the outer edge and
128.25 at the inner. Ten data drives stream 2,066 MB/s.

**Mean seek.** For two arm positions uniform over the stroke, |U₁ − U₂| has density 2(1 − x)
and `E[√|U₁ − U₂|] = 8/15`, giving 8.77 ms. That is the spec's figure. Random *bytes* are not
uniform over the stroke: the arm position of a uniform byte has density `g(x) = a − bx` with
`a = 2/(1 + ρ)`, `b = 2(1 − ρ)/(1 + ρ)` (more bytes on the outer tracks). Then

    E = 2 ∫₀¹ g(y) ∫₀ʸ g(x) √(y − x) dx dy
      = 2 [ (2/3)(2a²/5 − 4ab/7 + 2b²/9) + (2b/5)(2a/7 − 2b/9) ]  = 0.5248

and the mean seek is 8.63 ms. At ρ = 1 this reduces to 8/15. The tool's 300 × 300
quadrature and a Monte Carlo in the tests agree with the closed form to 0.1% and 0.5%.

**Queue depth 1.** Seek + half a revolution + transfer: 8.63 + 4.17 + 0.02 = 12.82 ms, 78.0
IOPS for 4 KiB reads.

**Queueing.** The platter angle is a function of the clock alone (`phase + t/T`), so it turns
through idle time and service time alike; nothing freezes it. A free drive takes the queued
request with the least seek-plus-wait from its arm position and the angle on arrival. The
closed loop keeps Q requests outstanding.

| 4 KiB random reads, queue depth | 1 | 2 | 4 | 8 | 16 | 32 |
|---|---|---|---|---|---|---|
| IOPS (3 seeds × 20,000 requests) | 78.1 | 94.0 | 112.0 | 134.6 | 162.7 | 198.5 |

Fit `iops(Q) = iops(1)·Q^a`: a = 0.266 for 4 KiB (worst error 1.1%), 0.228 for 256 KiB (1.2%),
0.174 for 1 MiB (2.2%).

**Against the datasheets** (acceptance: within 15%).

| Drive | Published | Model | Difference |
|---|---|---|---|
| Seagate Exos X20, 4K random read at queue depth 16 | 168 IOPS | 162.7 | −3.2% |
| WD Ultrastar DC HC560, 4KB random read at queue depth 32 | 212 IOPS | 198.5 | −6.4% |

Both are inside the bound with the estimated seek constants, so none was changed.

## Chunks on RAID 6

Layout: n drives, left-symmetric. In row j, P is on drive `n − 1 − (j mod n)`, Q on the next,
and the n − 2 data strips follow Q in order, wrapping. A chunk of c bytes at a uniformly random
byte offset forks into one part per drive it touches. A part is one positioning and one
contiguous read from the first byte that drive owes to the last (a parity strip in between is
passed over at the platter's speed). The parts of a chunk sit at the same rows, so at the same
arm position on every drive; each has its own random angle. The chunk completes with its
slowest part, and `readers` chunks are kept outstanding. Throughput is chunks × c ÷ elapsed
time over 5,000 chunks after 500 of warm-up, mean and 95% interval (Student's t) of 10 seeds.

With a drive failed, a row whose wanted strip was on it is rebuilt from whole strips of the
survivors: all but Q's holder with one drive out, all of them with two.

Twelve 20 TB drives, MB/s (± is the 95% half-width):

| Chunk / strip | 1 | 2 | 4 | 8 | 16 | 32 | 64 readers |
|---|---|---|---|---|---|---|---|
| 2 MiB / 64 KiB | 121.5 | 143.3 | 170.4 | 202.4 | 235.8 | 273.3 | 318.9 |
| 2 MiB / 1 MiB | 106.9 | 184.4 | 288.9 | 413.0 | 542.2 | 666.7 | 784.8 |
| 4 MiB / 64 KiB | 229.4 | 268.4 | 316.1 | 372.2 | 428.0 | 487.9 | 552.7 |
| 4 MiB / 1 MiB | 198.1 | 306.9 | 430.6 | 563.4 | 696.0 | 823.6 | 945.9 |

Half-widths are 0.2 to 2.4 MB/s.

Findings:

1. 2 MiB chunks, 64 KiB strips, 16 readers: 235.8 MB/s against 2,066 streaming, 8.8 times
   slower. Reading the set's 200 TB once takes 9.8 days at that rate and 1.1 days streaming.
2. A 2 MiB chunk in 64 KiB strips covers 33 strips over four rows and, with rotating parity,
   lands on all **twelve** drives (the spec says ten). In 1 MiB strips it lands on 2.98.
3. At 16 readers the 1 MiB strip is 2.3 times faster (542.2 against 235.8).
4. With one reader the small strip wins (121.5 against 106.9). The crossover is before two
   readers (143.3 against 184.4).
5. Drives failed, 2 MiB chunks, 16 readers: 64 KiB strips 235.8 / 233.1 / 232.6 MB/s with
   0 / 1 / 2 failed; 1 MiB strips 542.2 / 334.2 / 276.5. Small strips already read every
   drive; large strips lose the drives they had been skipping.

## Two limits that check the simulation

- **One reader, small strips.** Every chunk moves all twelve arms to the same rows, so the
  seek is common and only the waits differ. The slowest of m uniform waits is `T·m/(m + 1)`,
  so latency = 8.63 + 8.333·12/13 + 0.91 (transfer) = 17.24 ms and 2 MiB ÷ 17.24 ms =
  121.7 MB/s. Simulated: 121.5.
- **Many readers, chunk no larger than a strip and strip-aligned sizes.** Each chunk is one
  read on one drive, so the set is twelve drives at their queued rate. 64 KiB chunks on 1 MiB
  strips with 96 readers matches 12 × `random_iops(64 KiB, Q = 8)` within 8% in the test.

## The closed form, and its error

`chunk_read_estimate` is the smaller of a reader limit (readers × chunk ÷ slowest unqueued
part, mixing the common-seek form above with the slowest of m independent positionings by the
share of drives a chunk touches) and a drive limit (every drive busy, positioning shortened as
`q^−0.266`). Against the simulation it is within 2% at one reader on all four rows and 13% to
54% **high** everywhere else (worst: 4 MiB / 1 MiB / 4 readers). It ignores the time a drive
idles waiting for a chunk's other parts. It is served with its error per cell, and the page
draws the simulation, not the closed form. A better closed form is open work.

## The second implementation

`tools/hdd_stripe_tables.py` uses only the standard library and none of this repo's code:
Python's `random` (the model uses its own SplitMix64), quadrature for the mean seek, a zone
sum for the streaming mean, a role table per row and a piece-by-piece walk for the layout,
and angles in degrees.

| Check | Result |
|---|---|
| Layout, 1,350 random chunks × 0 / 1 / 2 failed | identical byte ranges on every drive |
| Mean seek (bytes) | 8.6332 ms against 8.6345 |
| Mean seek (uniform arm) | 8.7654 ms against 8.7667 |
| Streaming mean | 206.625 MB/s both |
| IOPS, 3 sizes × 6 depths | within 0.5% |
| Chunk grid (16 cells run on 2026-12-19, 10 seeds each, 285 and 270 MB/s) | within 0.53%, most inside the intervals |

## Deviations from the catalog spec

| Spec | Built | Why |
|---|---|---|
| R_out 270 MB/s | 285 MB/s | Exos X20 datasheet, read 2026-12-19. The 270 drive is kept as `SPEC_SCRATCH`. |
| Mean seek 8.77 ms, 77 IOPS at depth 1 | 8.63 ms, 78.0 IOPS | random bytes crowd the outer tracks; 8.77 is the uniform-arm figure, pinned beside it |
| Streaming 270 / 196 / 122, set 1.96 GB/s | 285 / 206.6 / 128.25, set 2.07 GB/s | follows R_out; at 270 the code gives 195.75 / 121.5 / 1.96 |
| "about eight times slower" | 8.8 times | 2,066 ÷ 235.8 |
| A 2 MiB chunk in 64 KiB strips touches ten drives, about 205 KiB each | twelve drives, about 183 KiB each | parity rotates, so four rows reach every drive |
| Chunk grid | reproduced: at 270 MB/s every cell is within 2% of the spec's table (121 / 170 / 234 / 317 and 106 / 285 / 535 / 770 for 2 MiB) | |
| Exponents 0.27 / 0.22 / 0.17 | 0.266 / 0.228 / 0.174 | agree |
| `twinkit/hdd.py` and `twinkit/stripe.py` | one module, `twinkit/hdd.py` | the pass allows one new twinkit module |
| `twinkit/docs/hdd.md` | this file | |
| Derive `hdd_72k_iops` from the model | constants untouched, shown beside the derived values | keeps `/api/constants` and every trace byte-identical |
| Queue depth as a lab input | built 2026-12-26 | see "Queue depth in the engine" |
| Wire into DCI-277 (R5715) | not built | that twin is not in this tree's scope |
| Sensitivity sweep (DCI-050) | not built | |

## Queue depth in the engine (2026-12-26)

The engine's `hdd_72k_iops` (80) and `hdd_72k_latency_ms` (10) stay pinned for the
default path, so no trace, lab or golden moves. The model derives 78.1 IOPS (the
simulated depth-1 rate; the closed form gives 78.0) and 12.80 ms (1,000 / 78.1; the
closed-form service time is 12.82 ms). The pinned figures are 2.4% high and 21.9% low.

`ArrayConfig.queue_depth = q` on a 7.2k array switches to the model:

    mu(n) = IOPS_4K(min(n, q))      simulated at 1, 2, 4, 8, 16, 32; log-log between
    p(n)  = p(0) prod_{k<=n} lambda / mu(k),  geometric past q
    W     = N / lambda              (Little), the time at the drive
    ceiling = IOPS_4K(q)

At q = 1, `W = 1 / (mu(1) - lambda)`, the engine's `base / (1 - u)` with
`base = 1 / mu(1)`, so the chain generalises the knee the engine already uses. The
engine feeds it `lambda = min(u, 0.95) x ceiling`, the same knee cap. A deeper queue
never costs mean time in this model (real firmware trades tail latency, which is not
modelled). `tools/hdd_stripe_tables.py` gains `queue_time_ms`, a state-by-state sum
with a power-law interpolation written separately; `tests/test_queue_depth.py`
compares the two on every depth 1 to 32 at eleven rates (rel 1e-9).

| Rate a drive is asked for | q = 1 | q = 4 | q = 8 | q = 32 |
|---|---|---|---|---|
| 40 IOPS | 26.3 ms | 19.0 ms | 18.8 ms | 18.8 ms |
| 70 IOPS | 123.5 ms | 29.7 ms | 27.1 ms | 26.9 ms |
| 120 IOPS | past 78.1 | past 112.0 | 86.5 ms | 55.7 ms |
| 190 IOPS | past | past | past 134.6 | 214.9 ms |

Twelve 20 TB drives in RAID 6 asked for 0.6 kIOPS at 70/30: unset, saturated at 0.352
served and 140 ms; q = 1, 0.344 and 180 ms; q = 4, 0.493; q = 32, all 0.6 served at
50 ms.

| Spec | Built | Why |
|---|---|---|
| "derive `hdd_72k_iops` (77 at QD 1)" | 78.1 derived, 80 kept on the default path | The golden digests and Learn pin the default; the derived figures apply when a depth is set. 77 was the spec's 270 MB/s scratch drive. |
| "keep the trace byte-identical by pinning the derived value" | Default unchanged, verified by `golden.py --check` (48 routes ok) before the new route was accepted | |
| "add queue depth as a lab input" | A `Scenario` input every lab grades; no new lab | Adding a fifth lab would change `/api/labs` and the course's lab count. |
| (not in the spec) the 10k drive and SSDs | ignored, with a `queue-depth` warning | No model behind them. |

## For the owner

- Queue depth opens a second way through the rebuild-window lab: 12 TB drives at the
  start's 0.3 kIOPS pass at depth 4 or more (94.7 h), where the pinned 80 IOPS saturate.
  It rests on estimated seek times. Keep it, or hold the lab to the pinned constant.
- The engine's `hdd_72k_latency_ms` is 10 ms. The model gives 12.82 ms, and 80 IOPS implies
  12.5 ms. Changing it moves every 7.2k trace and the course's pinned numbers.
- Whether the Exos X20's 285 MB/s or the spec's 270 should be the default drive.
- The ME5's real strip (chunk) sizes were not read from Dell; 64 KiB and 1 MiB are model inputs.

## Not modelled

Read-ahead, track skew, the drive cache, head switches, settle time that differs for reads
and writes, an ageing rule in the queue (pure shortest-positioning-time-first can starve a far
request; real firmware bounds it), chunk placement that is closer than uniform, writes.
