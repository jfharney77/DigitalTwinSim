# Which DIMM to replace: the memory-fault model (DCI-058)

The derivation behind `backend/app/memfault.py` and the `memory-ce-history`
scenario (`backend/app/memhistory.py`). Tests: `backend/tests/test_memfault.py`.
The recommendation is this twin's model, not Dell's policy, and its threshold
is a choice.

## 1. Geometry (sourced)

A 16 Gb x4 DDR5 device: 8 bank groups of 4 banks (32 banks), rows R0 to R15
(65,536), columns C0 to C10 (2,048), 4 bits per column address, 1 KB page.
32 x 65,536 x 2,048 x 4 = 2^34 bits = 16 Gib. Source: Micron, *16Gb DDR5
SDRAM Addendum*, MT60B4G4 die revision D, Table 1 "16Gb Addressing". The same
addendum lists on-die ECC (bounded fault), ECS error scrub, and sPPR / hPPR.

`D = 10` devices per codeword (a DDR5 RDIMM sub-channel of 32 data bits and 8
check bits from x4 devices) is an **estimate**: not read from a Dell document.

## 2. Footprints and overlap

A fault is a rectangle in (bank, row, column) of one device:

| Mode | Banks | Rows | Columns |
|---|---|---|---|
| bit | 1 | 1 | 1 |
| row | 1 | 1 | C |
| column | 1 | R | 1 |
| bank | 1 | R | C |
| multibank | B | R | C |

With uniform placement, per dimension of size `N`, two intervals of extents
`a` and `b` share a point with probability 1 if either spans `N`, otherwise
`(a + b - 1) / N` (exact for `a = b = 1`, the only case below that is not
spanning). The dimensions are independent, so the overlap is the product.
Row and column: 1/B = 1/32. Bit and bank: 1/32. Two rows: 1/(B R). Anything
and a whole device: 1. The test checks four pairs against a seeded Monte
Carlo (100,000 placements each) within five standard errors.

## 3. The UE hazard of an existing fault

New faults arrive per device as a Poisson process of rate `lambda` (FIT) with
mode mix `m`. `S(f) = sum_g m_g P_overlap(f, g)`.

- `device` ECC (corrects any one device of a codeword): a UE needs a new
  fault in one of the other `D - 1` devices overlapping `f`:
  `h(f) = (D - 1) lambda S(f)`.
- `bit` ECC (single-bit correction): any fault wider than one cell is a UE
  when read (`P = 1`); a bit fault fails when any of the `D` devices gets an
  overlapping fault, `h = D lambda S(bit)`.

`P(UE within H | f) = 1 - exp(-h H)` with no growth.

## 4. Growth: a continuous-time Markov chain

States bit, row, column, bank, multibank, UE. bit -> row and bit -> column at
`e1` each, row -> bank and column -> bank at `e2`, bank -> multibank at `e3`,
every mode -> UE at `h(mode)`. `P(UE by H | s) = [exp(Q H)]_{s, UE}`,
computed by uniformisation (non-negative terms; long horizons split so that
`exp(-L t)` cannot underflow). The tests check it against scaling and squaring
of a 30-term Taylor series to 1e-9 at five horizons and three growth settings.

## 5. Reading the mode from the log

For one device's `k` events with `j_b, j_r, j_c` distinct banks, rows and
columns, per dimension: `falling(N, j) / N^k` if the mode spans it, 1 if it
does not and `j = 1`, 0 if it does not and `j > 1`. This is the probability
of the observed equality pattern of `k` uniform draws. Posterior proportional
to `m_mode L(mode)`, computed in log space (forty events at one cell would
underflow otherwise).

## 6. The recommendation

Per DIMM, devices' risks combine as `1 - prod(1 - p)`.

- **Replace** if any device's posterior on `multibank` exceeds 0.5 (the rank
  has spent its correction), or if P(UE by H) after any row repair exceeds
  theta.
- **Repair the row** if a device's most likely mode is `row` and post-package
  repair is available; the repaired device's risk is counted as zero (a
  device with no fault needs two new faults).
- **Keep** otherwise, with the horizon at which P(UE) would reach theta (a
  quarter-year grid of `exp(Q dt)^n`, interpolated).

## 7. Parameters

| Parameter | Value | Source |
|---|---|---|
| Geometry | 32 x 65,536 x 2,048 x 4 | Micron MT60B4G4 rev D addendum, Table 1 |
| `lambda` | 25 FIT per device | Sridharan et al., *Memory Errors in Modern Systems*, ASPLOS 2015, section 7.2 (Hopper, DDR3). Cielo: 40 FIT |
| Mix | bit 78.9, row 9.2, column 5.9, bank 4.3, multibank 0.6 + multi-rank 1.0 (%), renormalised over 99.9 | same paper, Table 2 (Hopper, total faults). Single-word 0.0 folded into bit |
| `D` | 10 | estimate |
| ECC scheme | device | estimate. The class is the paper's chipkill-correct (section 2). Dell's PowerEdge memory RAS paper returned 403 and was not read |
| Growth `e1, e2, e3` | none; slow 2e-6, 5e-6, 1e-5 /h; fast ten times slow | estimate: the spec's illustrative settings. No study read gives rates |
| theta | 0.1 % by the horizon | a choice |
| Horizon | 3 years (slider 1 to 5) | a choice |
| PPR | available | Dell KB 000053203: certain correctable errors schedule PPR on a DIMM slot, it runs at the next reboot and maps in a spare row. That article covers DDR4 on Intel Xeon Scalable; not confirmed for DDR5 PowerEdge |

Caveats the sources raise. The mix and rate are DDR3 data from 2012-era
supercomputers, applied to a DDR5 geometry with four times the banks; the
paper itself shows a 1.6x spread between vendors and a strong altitude effect
on transient faults. Transient faults are counted as arrivals like permanent
ones. DDR5's on-die ECC can hide single-cell faults from the host, which would
make the host-visible mix less dominated by single bits; that is not modelled.
Two existing faults in different devices of one rank are not checked against
each other.

## 8. Results

With the spec's illustrative fixture (`lambda = 30`, mix 0.50 / 0.15 / 0.15 /
0.15 / 0.05) the model reproduces the spec's three tables to the printed
precision (`test_spread_and_no_growth_table`, `test_growth_table`,
`test_posterior_table`).

With the sourced rate and mix, at three years:

| Existing fault | S(f) | vs bit | none | slow | fast |
|---|---|---|---|---|---|
| bit | 0.0174 | 1.0 | 0.010 % | 0.010 % | 0.047 % |
| row | 0.0192 | 1.11 | 0.011 % | 0.015 % | 0.154 % |
| column | 0.0203 | 1.17 | 0.012 % | 0.016 % | 0.154 % |
| bank | 0.0468 | 2.69 | 0.028 % | 0.095 % | 0.391 % |
| multibank | 1.0000 | 57.6 | 0.590 % | 0.590 % | 0.590 % |

The sourced mix has fewer whole-device arrivals (1.6 % against the spec's
5 %), so a device that has already failed whole stands out further: 58 times
a bit fault, where the fixture gave 18.

## 9. The scenario

Three scripted faults (addresses and times illustrative, drawn with the
seeded generator from `prognostics.py`, seed 58): A1 device 3 a single cell
read 40 times; B2 device 7 a row, 6 events; A3 device 5 a bank, 4 events in
weeks 2 to 8, then 3 events in other banks. Thirteen weekly steps and a
verdict. At week 12, with no growth and a three-year horizon: A1 (40 CEs)
keep, 0.010 %, crossing 0.1 % after about 29 years; B2 repair the row; A3
(7 CEs) replace, 0.590 %. Before A3 widens it reads as a bank fault: kept
with no growth, replaced with fast growth. Which DIMM is riskiest depends on
the addresses, not the count, and whether the fault mode matters below
"whole device" depends on whether faults grow.
