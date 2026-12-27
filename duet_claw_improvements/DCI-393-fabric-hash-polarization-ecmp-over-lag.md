# DCI-393 Hash polarization in PhysicsFabric: when each spine is reached over a LAG and the LAG hashes with the same function as ECMP, a flow's spine fixes its member, so a 4-spine fabric with 2-member LAGs uses exactly half its uplink wires; the fraction used is 1 / gcd(S, m), a seed that enters a CRC as an initial value or XOR is no cure, and the worst wire carries 8.34 flows instead of 6.00 for 16 elephants per leaf (exact)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~300k to 600k tokens)
- **Added:** 2026-12-17

## Summary

PhysicsFabric's ECMP model (`ecmp.py`, DCI-048) is exact for what it
assumes: each flow is hashed once, uniformly and independently, onto one
of `S` spines. Real fabrics hash more than once. The commonest case is a
leaf that reaches each spine over a port-channel (LAG) of `m` links, so
a flow is hashed twice in the same switch: ECMP picks the spine, the LAG
picks the wire. If both use the same hash value with modulo selection,
the second choice is not independent of the first: it is a function of
it. This is **hash polarization**, and its size is a number theory fact,
not a tuning detail.

This item adds the second hash to the twin, proves how much of the
fabric it leaves dark, prices it with the twin's own exact
expected-maximum machinery, and shows which fixes work. The headline,
for the twin's elephant preset shape (16 flows per leaf, 4 spines, 16
leaves) with 2-member LAGs:

| Hashing | Wires used per leaf | E[worst wire, flows] | Worst ÷ fair (fair = 2) |
|---|---|---|---|
| Independent (ideal) | all 8 (up to the flow count) | **5.997** | 3.00 |
| Same hash, mod `S` then mod `m` | **4 of 8** | **8.344** | 4.17 |
| Same CRC, different initial value or XOR seed | 4 of 8 | 8.344 | 4.17 |
| Different CRC polynomial (CRC-32 vs CRC-32C) | 8 | 5.98 (Monte Carlo) | 2.99 |
| Same hash, disjoint bit slices (low bits for ECMP, high for LAG) | 8 | 6.03 (Monte Carlo) | 3.01 |

Exact values from the combinatorial formula below; Monte Carlo rows from
a scratch prototype (seed 391, 500 trials × 16 leaves, real CRC-32 on
random 13-byte 5-tuples), within 0.03 of the exact independent value.
The polarized fabric's worst wire is exactly the worst wire of the same
fabric **without** the LAG's second member: the extra 25 or 100 GbE of
each port-channel buys nothing for elephants.

## Motivation

- The twin teaches that static ECMP is "usually fair and occasionally
  unlucky" (its anatomy copy) and prices the unluck exactly. A
  polarized fabric is unlucky by construction, and it is the failure an
  operator actually meets when doubling each spine link into a LAG does
  not move the hot link's counter.
- Dell's leaf builds commonly bundle links per spine, and the S5448F,
  SN6600 and Z9964F twins all draw leaves with more than one wire per
  spine. None says how those wires share flows.
- The fix list (seeds, polynomials, bit slices, symmetric hashing) is
  folklore; the twin can show which items are proofs and which are
  myths.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `PhysicsFabric/backend/app/ecmp.py`: `group_max_cdf(flows, spines)`
  (roots-of-unity filter for `P(max ≤ k)` of a multinomial),
  `imbalance(flows, spines, groups)` = `E[fabric max] / (F/S) − 1` over
  `2L` independent groups, `adaptive_imbalance`, `p_no_collision`.
- `PhysicsFabric/backend/app/engine.py`: `ecmp_state()` builds
  `flows = endpoints_per_leaf × flows_per_endpoint`, `groups = 2 ×
  leaves`, and reports `EcmpState` (`flowsPerGroup`, `linksPerGroup`,
  `fairFlows`, `worstLinkFlows`, `imbalanceStatic`, `pNoCollision`). The
  campus path (`e3200`) has a two-member LAG uplink but no hash: losing a
  wire halves capacity, nothing more.
- No hash function, seed, LAG member count or tier coupling anywhere in
  PhysicsFabric. "polarization" appears in no spec in this catalog.

## The mathematics

Notation: a flow's hash `h` is a `w`-bit value (`w = 32`), treated as
uniform on `[0, 2^w)` over flows. ECMP picks spine `a = h mod S`; the
LAG picks member `b = g(h) mod m`, where `g` is the LAG stage's hash.

**Lemma 1 (same value: CRT).** If `g = id`, then given `a`, `b` is
uniform over the `m / d` residues `r ≡ a (mod d)`, where `d = gcd(S,
m)`, up to a bias below `lcm(S, m) / 2^w`. So each leaf uses exactly
`S · m / d` of its `S · m` wires, the fraction `1 / d`.

*Proof sketch.* `h mod lcm(S, m)` is uniform up to the stated bias and,
by the Chinese remainder theorem, determines `(h mod S, h mod m)`
bijectively onto the pairs that agree mod `d`. Fixing `a` leaves
`lcm / S = m / d` admissible `b`, each equally likely. ∎

Cases: `S = 4, m = 2` → `d = 2`, half the wires. `S = 4, m = 4` → a
quarter. `S = 6, m = 4` → half. `S = 3, m = 2` → `d = 1`, no
polarization, which is why odd spine counts "fix" it in practice and
why the effect appears and vanishes when a spine fails (4 → 3 alive).

**Lemma 2 (affine seeds do not decorrelate).** CRC is affine over GF(2)
in its register: for a key of fixed length (a 5-tuple always is),
`CRC_s(x) = CRC_0(x) ⊕ c(s)` whether the seed `s` is the initial
register value, a constant XORed into the key, or fixed bytes appended
to it. For `m = 2^j`, `CRC_s(x) mod m = (CRC_0(x) mod m) ⊕ (c mod m)`,
a fixed relabelling of members. Polarization is unchanged. (For `m` not
a power of two the identity is not exact, but the dependence remains;
the prototype measured it at full strength for `m = 2`, `m = 4`.)

**Lemma 3 (what does decorrelate).** If `g` is a different polynomial,
or takes bits of `h` disjoint from those `h mod S` reads (only exact
when `S` and `m` are powers of two), `b` is independent of `a` for a
uniform `h`. Measured: indistinguishable from ideal in the prototype.

**Lemma 4 (the spine's own LAG).** At a spine, the downlink to the
destination leaf is also a LAG of `m`. The spine sees only flows with
`h ≡ a (mod S)`, so if it hashes the same way it uses only `m / d`
members toward every leaf. In a three-tier fabric the same argument
applies between leaf → spine (`S1` ways) and spine → super-spine (`S2`
ways): each spine uses `1 / gcd(S1, S2)` of its super-spine links.

**Pricing.** With `n` wires actually reachable per group and `F` flows
per group, the group is the twin's existing multinomial with `n` bins.
So, exactly,

    n_eff = S · m / d   (polarized)        n_eff = S · m   (independent)
    P(max ≤ k) = F! / n_eff^F · [x^F] e_k(x)^n_eff
    E[fabric max] = Σ_k (1 − P(max ≤ k)^G)

with `G` the number of groups. Exact values (rational arithmetic,
uplink groups only, `G = L = 16`):

| F | S | m | d | indep. E[max] | polarized E[max] | ratio | fair |
|---|---|---|---|---|---|---|---|
| 16 | 4 | 2 | 2 | 5.997 | 8.344 | 1.391 | 2 |
| 64 | 4 | 2 | 2 | 15.522 | 24.479 | 1.577 | 8 |
| 16 | 4 | 4 | 4 | 4.514 | 8.344 | 1.848 | 1 |
| 16 | 6 | 4 | 2 | 3.911 | 5.053 | 1.292 | 0.667 |
| 16 | 3 | 2 | 1 | 6.841 | 6.841 | 1.000 | 2.667 |

Note the ratio grows with `F`: more flows do not average polarization
away, because the dark wires carry nothing whatever `F` is; the
polarized worst wire tends to `2 ×` (for `d = 2`) the ideal one as the
multinomial concentrates.

## Data model

`FabricConfig` (opt-in, defaults reproduce today's traces byte for
byte):

- `lag_members: int = 1` (1 means no LAG; the current model).
- `lag_hash: Literal["same", "affine-seed", "other-polynomial",
  "bit-slice"] = "other-polynomial"`.
- `spine_lag_hash`: the same choices for the spine's downlinks.

`EcmpState` gains `lagMembers`, `polarizationGcd` (`d`, 1 when not
polarized), `wiresUsedFraction`, and `effectiveLinksPerGroup`
(`n_eff`). Worst-wire utilisation uses a member's capacity
(`uplink_gbps / lag_members`).

## Algorithm

1. `d = gcd(S, m)` if the stage is polarizing (`same`, or `affine-seed`
   with power-of-two `m`), else `1`; `bit-slice` with non-power-of-two
   `S` or `m` is flagged "approximate" and treated as independent.
2. `n_eff = S · m / d` for uplink groups; the same for downlink groups
   with the spine's choice.
3. Reuse `ecmp.group_max_cdf(F, n_eff)`, combine uplink and downlink
   groups as today, and report imbalance against the fair share over
   *all* `S · m` wires (so the dark wires count as capacity bought and
   unused).
4. Adaptive routing: unchanged formula with `n_eff` replaced by `S · m`
   when AR picks among members (it measures load, not hashes), which is
   the honest reason AR also cures polarization; the twin shows both.

## Implementation steps

1. Read `ecmp.py`, `MODEL.md` section 3 and `tests/test_ecmp*` to reuse
   the exact CDF, and the engine's `ecmp_state()`.
2. Write `PhysicsFabric/docs/spec_polarization.md` with Lemmas 1 to 4,
   proofs, and the bias bound; and `tools/fabric_polarization_tables.py`
   (independent: exact rational multinomial, as in the prototype) that
   regenerates the table above.
3. Add `polarization.py` (pure): `gcd_stage`, `n_eff`, and a reference
   CRC-32 / CRC-32C on 13-byte keys for a Monte Carlo test (fixed seed,
   no randomness in the engine).
4. Tests: Lemma 1 on all `S ≤ 8, m ≤ 8` by enumeration of `h mod lcm`;
   Lemma 2 by checking `CRC_s ⊕ CRC_0` is constant over 10,000 keys for
   three seeds; the five-row table to 3 decimals; Monte Carlo within
   0.1 of exact for `same` and `other-polynomial`.
5. Wire the opt-in fields through `ecmp_state()`; add presets
   `lag-polarized` (S = 4, m = 2, `same`) and `lag-fixed`
   (`other-polynomial`); a lab question: "You doubled each spine link
   into a 2-member LAG. Why did the hottest wire not cool?"
6. Frontend: on `FabricView`, draw each spine link as `m` thin wires and
   gray out the dark ones (the DCI-106 queue beads sit on lit wires
   only).

## Acceptance criteria

- With `lag_members = 1` every existing preset's trace is unchanged.
- The engine reports `wiresUsedFraction = 0.5` and `E[worst] = 8.344`
  flows for the `lag-polarized` preset and `5.997` with the fix.
- A spine failure in the polarized preset (4 → 3 alive) shows `d = 1`
  and all surviving wires lit, with the twin's text explaining why.
- `docs/spec_polarization.md` states which ASIC seeding schemes are
  affine only where a vendor document says so; otherwise it describes
  the scheme generically.

## Effort estimate

XL, deep reasoning (~300k to 600k tokens): four lemmas to prove and
check by enumeration, an independent exact-table tool, a reference CRC
for the Monte Carlo, the opt-in plumbing through an engine with
DCI-048 and DCI-109 already in it, and frontend wires. The arithmetic is
short; making it right for every `(S, m, d)` corner, the spine side and
the three-tier case is not.

## Risks

- Vendors document hash seeds and field selection loosely. The twin
  must not claim a particular Dell or NVIDIA ASIC is affine without a
  citation; it presents the four hash choices as configurations.
- `h` uniform over flows is an assumption; real 5-tuples (sequential
  source ports) can be worse. The twin says so and does not model it.

## Status history

- 2026-12-17: Proposed (catalog run, 08:00 ET slot, started from the
  channel). `ecmp.py` and `engine.py` read on `5f368ec`; exact tables
  from a scratch rational-arithmetic script; Monte Carlo from a scratch
  CRC-32 / CRC-32C prototype, seed 391.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
