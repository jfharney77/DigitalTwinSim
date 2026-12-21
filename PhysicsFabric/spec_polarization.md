# Hash polarization: ECMP over LAGs (DCI-393)

What `backend/app/polarization.py` computes, why it is right, and where it
differs from the catalog spec it was built from. Every number here is produced
by `tools/fabric_polarization_tables.py`, which shares no code with the
backend, and `backend/tests/test_polarization.py` compares the two.

    python3 tools/fabric_polarization_tables.py

## 1. The setting

A leaf reaches each of S spines over a port-channel (LAG) of m wires. For
every flow it chooses twice: ECMP picks the spine, the LAG picks the wire.
With a w-bit hash h of the flow's key (w = 32), uniform over flows,

    spine   a = h mod S
    member  b = g(h) mod m

`g` is whatever the LAG stage does to the hash. The twin offers four choices
as configurations. None is claimed to be any vendor's default (section 8).

| `lag_hash` | g | Wires a leaf can reach |
|---|---|---|
| `same` | identity | S·m / gcd(S, m) |
| `affine-seed` | h xor c, c fixed | S·m / (power of two in gcd(S, m)), for every c |
| `other-polynomial` | a second CRC of the same key | S·m |
| `bit-slice` | ECMP reads the low 16 bits, the LAG the high 16 | S·m |

## 2. Lemma 1: one value, two moduli

**Claim.** Let d = gcd(S, m) and N = lcm(S, m). If h is uniform on Z_N, the
pair (h mod S, h mod m) is uniform on the N pairs (a, b) with a ≡ b (mod d).
Given the spine a, the member b is uniform on the m/d residues congruent to a
modulo d. A leaf reaches S·m/d of its S·m wires: the fraction 1/d.

**Proof.** The map r ↦ (r mod S, r mod m) on Z_N is injective: two values
with the same image differ by a multiple of S and of m, so of N. Its image
lies in the set of pairs that agree modulo d, since d divides both S and m.
That set has S·(m/d) = N elements, so the map is a bijection onto it. Each
pair then has probability 1/N, each spine 1/S, and P(b | a) = S/N = d/m for
each of the m/d admissible b. ∎

**Bias.** h is uniform on [0, 2^w), not on Z_N. Write 2^w = qN + r. Then r
residues are hit q + 1 times and N − r are hit q times, and the
total-variation distance of h mod N from uniform is exactly

    r (N − r) / (N · 2^w)  ≤  N / 2^(w+2)

It is zero when N is a power of two (the preset: S = 4, m = 2, N = 4). For
S, m ≤ 8 the largest period is 56 and the bias is 3.2e-9 at w = 32. (The
catalog spec's bound, lcm / 2^w, is correct and four times looser.) The tool
counts every 16-bit hash against the closed form.

| S | m | d | wires reached |
|---|---|---|---|
| 4 | 2 | 2 | 4 of 8 |
| 4 | 4 | 4 | 4 of 16 |
| 6 | 4 | 2 | 12 of 24 |
| 3 | 2 | 1 | 6 of 6 |

The tool checks all 64 pairs with S, m ≤ 8 by enumeration, and the backend's
`lit_members` against the pairs enumeration finds.

**Reached is not the same as used.** With F flows a group touches, on
average, n(1 − (1 − 1/n)^F) of the n wires it can reach: 3.96 of 4 and 7.06
of 8 for F = 16. The twin's `wiresUsedFraction` is the reachable share.

## 3. Lemma 2: which seeds change nothing

A CRC's register update is linear over GF(2) in the register and the data.
After a key x of fixed length n from initial register s,

    R(s, x) = Aⁿ s ⊕ L(x)

with A the one-byte shift map and L linear. A 5-tuple has a fixed length.

- **Seed as the initial register value.** CRC_s(x) ⊕ CRC_0(x) = Aⁿ s: a
  constant in x. It depends on the seed and on the key length.
- **Seed XORed into the key.** L(x ⊕ k) = L(x) ⊕ L(k): a constant.
- **Seed as bytes before the key.** The register after the prefix is some
  s′; the rest is the first case.
- **Seed as bytes after the key.** R = Aʲ R(s, x) ⊕ L(t). The earlier result
  is multiplied by Aʲ, an invertible linear map that is not the identity. This
  is **not** an XOR by a constant.

Measured over 10,000 random 13-byte keys: one distinct difference for each of
the first three schemes, 10,000 for the suffix, and with S = 4, m = 2 the
suffix reaches all 8 (spine, member) pairs where the others reach 4.

**What an XOR by a constant does to the member.** Let d₂ be the largest power
of two dividing d = gcd(S, m). XOR acts bit by bit, so for any constant c

    (h ⊕ c) mod d₂ = (h mod d₂) ⊕ (c mod d₂)

and since d₂ divides both S and m, b mod d₂ = (a mod d₂) ⊕ (c mod d₂). Given
the spine, the member is confined to m/d₂ residues, whatever c is. So:

- **m a power of two:** d = d₂ and the leaf reaches exactly S·m/d wires, the
  same count as with no seed. The seed moves which wires are dark.
- **Any m:** at most S·m/d₂ wires are reached, for every constant. The odd
  part of d is not protected: XOR is not arithmetic modulo an odd number, and
  the count depends on c.

Enumerated for every S, m in 2..8 and every c < 64 (fraction of wires reached,
least to most over the constants):

| S, m | gcd | d₂ | reached |
|---|---|---|---|
| 4, 2 | 2 | 2 | 0.500 |
| 4, 4 | 4 | 4 | 0.250 |
| 6, 4 | 2 | 2 | 0.500 |
| 8, 6 | 2 | 2 | 0.500 |
| 6, 6 | 6 | 2 | 0.167 to 0.500 |
| 3, 3 | 3 | 1 | 0.333 to 1.000 |
| 5, 5 | 5 | 1 | 0.200 to 1.000 |

The engine counts d₂, the part that holds for every constant, and sets
`approximate` when d has an odd factor. In those cases its worst wire is a
lower bound on what a particular seed gives.

## 4. Lemma 3: what does decorrelate

**A different polynomial.** For two generator polynomials P₁, P₂ of degree
32, the map from an n-bit key to (CRC₁, CRC₂) is affine over GF(2). If its
linear part has rank 64, every pair of outputs has the same number of
preimages, 2^(n−64), so a uniform key gives a uniform pair and the two hashes
are exactly independent. The tool finds rank 64 for CRC-32 and CRC-32C on a
104-bit key by Gaussian elimination (and rank 32 for CRC-32 alone). The rank
is full exactly when the two polynomials are coprime and the key has at least
64 bits.

**Disjoint bits of one hash.** a = (h mod 2¹⁶) mod S and b = (h ≫ 16) mod m
are functions of disjoint bits of a uniform h, so they are independent for
every S and m. Each choice carries a modulo bias of at most S / 2¹⁸.

Both statements are for a uniform key. They say nothing about a workload whose
keys differ in a few bits only.

**Monte Carlo on real CRCs** (seed 391, 500 trials of 16 leaves, 16 flows a
leaf, S = 4, m = 2, random 13-byte keys; standard error in brackets):

| LAG hash | Worst wire, Monte Carlo | Exact | Wires touched a leaf |
|---|---|---|---|
| `same` | 8.316 (0.039) | 8.344 | 3.96 of 8 |
| `affine-seed` (initial value 0x12345678) | 8.316 (0.039) | 8.344 | 3.96 of 8 |
| `other-polynomial` | 5.994 (0.034) | 5.997 | 7.06 of 8 |
| `bit-slice` | 5.984 (0.036) | 5.997 | 7.06 of 8 |

The first two rows are the same draw for draw, as Lemma 2 says they must be.

## 5. Lemma 4: the next stage

A spine sees only flows with h ≡ a (mod S). If its own LAG toward a leaf
picks h mod m, Lemma 1 applies unchanged: it uses m/d members toward every
leaf, and the same ones the leaf used on the way up. In a three-tier fabric
with S₁ ways at the first choice and S₂ at the second, each spine uses
S₂ / gcd(S₁, S₂) of its super-spine links. The tool enumerates S₁, S₂ ≤ 8.
The engine has two tiers; `three_tier_fraction` is there for the record and
is not wired in.

## 6. Pricing

A group is a leaf's F flows on the wires they can reach. The L uplink groups
reach n_up = S·m/d_up wires (the leaf's `lag_hash`), the L downlink groups
n_down = S·m/d_down (the spine's `spine_lag_hash`). Within a group the flows
are a multinomial over the reachable wires, which is DCI-048's model with n
bins:

    P_n(max ≤ k) = F! / n^F · [x^F] (Σ_{j≤k} x^j / j!)^n
    E[fullest wire] = Σ_k (1 − P_up(max ≤ k)^L · P_down(max ≤ k)^L)
    fair = F / (S·m)        imbalance = E[fullest wire] / fair − 1

The fair share is over every wire bought, dark ones included.
`uplink_gbps` is the port-channel's rate, so a wire carries `uplink_gbps / m`
and the imbalance feeds the same utilisation formula a single link does.

Exact values, 16 groups (rational arithmetic):

| F | S | m | d | independent | polarized | ratio | fair |
|---|---|---|---|---|---|---|---|
| 16 | 4 | 2 | 2 | 5.997 | 8.344 | 1.391 | 2 |
| 64 | 4 | 2 | 2 | 15.522 | 24.479 | 1.577 | 8 |
| 16 | 4 | 4 | 4 | 4.514 | 8.344 | 1.848 | 1 |
| 16 | 6 | 4 | 2 | 3.911 | 5.053 | 1.292 | 0.667 |
| 16 | 3 | 2 | 1 | 6.841 | 6.841 | 1.000 | 2.667 |

These are the catalog spec's five rows and they reproduce to every digit.

Further results the twin shows:

- **The second wire bought nothing.** Polarized S = 4, m = 2 is, to the
  digit, S = 4 with single links of the member's speed: 8.344 flows either
  way.
- **Leaf polarized, spine not** (8 groups on 4 wires, 8 on 8): 7.845.
- **A spine failure cools the worst wire.** 4 → 3 spines makes d = 1; all 6
  surviving wires are reached and the worst wire falls from 8.344 to 6.841
  flows. The independent hash goes the other way, 5.997 to 6.841.
- **More flows do not average it away.** Polarized over independent, 16
  groups: 1.391 at F = 16, 1.577 at 64, 1.736 at 256, 1.850 at 1,024, 1.889
  at 2,048 (the last three from the backend's floating evaluator), tending
  to d = 2.
- **Adaptive routing** is modelled as placing chunks by load on any of the
  S·m wires, so it does not see the hash: DCI-048's bound with S·m links,
  S·m / (F·k). Whether a given product's adaptive routing chooses among LAG
  members is not something the twin has a source for.

The independence of groups is DCI-048's assumption and has the same
structure here: a flow uses wire (a, b) at both ends when leaf and spine hash
alike, exactly as it used link a at both ends before.

## 7. What is modelled loosely or not at all

- The hash is uniform over flows. Real 5-tuples with sequential ports or few
  distinct addresses can do worse. Not modelled.
- Modulo selection. Hash-bucket tables and resilient hashing change which
  residues map to which next hop and are not modelled; a table of size not a
  multiple of the group size adds its own bias.
- PFC accounting, the gray link and the drain decision treat a port-channel
  as one link. Only the hash model and the optics count know about wires.
- Optics: every wire has an optic at both ends at the app's per-port estimate
  (18 W pluggable, 6 W co-packaged), whatever its speed. An estimate.
- Above 2,048 flows a group with unequal uplink and downlink reach, the
  fabric maximum is taken over the groups with fewer wires only, a lower
  bound.
- InfiniBand does not hash per flow. The LAG settings are accepted on the
  X800 personality with a warning and applied as on Ethernet.

## 8. What vendors say, as read on 2026-12-18

The twin presents the four hashes as configurations. None of the pages below
says how a seed enters the hash function, so none is said to be affine or not.

- NVIDIA, Cumulus Linux 5.15, "Equal Cost Multipath Load Sharing"
  (<https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-515/Layer-3/Routing/Equal-Cost-Multipath-Load-Sharing/>):
  a unique hash seed per switch is offered "to prevent hash polarization";
  the range is 0 to 4294967295 and the default is random. The configuration
  file describes one `ecmp_hash_seed` "for Equal cost multipath entries and
  for custom ecmp and lag hash". The page describes polarization between
  switches. It does not say how the seed is applied, or whether the ECMP and
  LAG stages of one switch use different functions.
- Cisco, "CEF Polarization", document 116376, 2013, Catalyst 6500
  (<https://www.cisco.com/c/en/us/support/docs/ip/express-forwarding-cef/116376-technote-cef-00.html>):
  defines polarization as the same algorithm on the same input choosing one
  path at each layer; says its per-router unique ID "does not work for an even
  number of equal-cost paths due to a hardware limitation, but it works
  perfectly for an odd number"; and advises alternating even and odd numbers
  of ECMP links between layers. That is the parity effect of Lemma 1 on
  another platform, cited as such and not as a model of any Dell or NVIDIA
  switch.
- SONiC, generic hash design
  (<https://raw.githubusercontent.com/sonic-net/SONiC/master/doc/hash/hash-design.md>):
  the ECMP hash algorithm and the LAG hash algorithm are set separately, from
  CRC, XOR, RANDOM, CRC_32LO, CRC_32HI, CRC_CCITT and CRC_XOR; hash seed
  configuration is out of that document's scope. The document does not define
  the algorithms.

Dell: nothing was read. The one Dell knowledge-base page tried returned 403
and was left alone, so no Dell figure or default appears here.

## 9. Differences from the catalog spec

| Spec | Built | Why |
|---|---|---|
| Lemma 2: a seed as "fixed bytes appended" is an XOR by a constant | Bytes **before** the key are; bytes **after** it are not | A suffix multiplies the register by a power of x. Measured: 10,000 distinct differences in 10,000 keys, all 8 pairs reached |
| `affine-seed` polarizes only "with power-of-two m", else d = 1 | d = the power of two in gcd(S, m) for any m; `approximate` when gcd has an odd factor | (h ⊕ c) mod d₂ is a relabelling for every c. S = m = 6: at most 18 of 36 wires, not 36 |
| `bit-slice` is "approximate" unless S and m are powers of two | Exact for every S and m, no flag | Low 16 bits for ECMP and high 16 for the LAG are disjoint bits whatever the moduli; only the modulo bias (≤ S/2¹⁸) remains |
| Bias bound lcm / 2^w | Exact r(N − r)/(N·2^w) ≤ N/2^(w+2) | Counted on every 16-bit hash |
| Table for "16 leaves, uplink groups only, G = 16" as the preset | The preset has 8 leaves and 2L = 16 groups | Same number of groups, so the same 8.344 and 5.997. With 16 leaves and both directions (32 groups) they would be 8.827 and 6.408 |
| Monte Carlo rows 5.98 (other polynomial) and 6.03 (bit slices) | 5.994 ± 0.034 and 5.984 ± 0.036 | The prototype was not in the repository; this is a new deterministic run with the stated seed. Both are within 0.1 of exact |
| "Wires used: all 8" | 8 reachable, 7.06 touched on average by 16 flows | Reachable and touched are different counts |
| `docs/spec_polarization.md` | `spec_polarization.md` in the component | The build brief's naming |
| A lab question | The guided scenario's question, and a "split every spine link into a LAG" attempt that must fail the elephants lab | The three graded labs and their grading were left as they are |
| `wiresUsedFraction` | Also `downlink…` twins, `litMembers`, `approximate`; under adaptive routing the fraction reads 1 while `polarizationGcd` stays the hash's | The view needs to know which wires, and the leaf and spine are set separately |
| Power not mentioned | A LAG adds 2·S·L·(m − 1) optics | Otherwise a LAG would be free in the power ledger |
| Spine and three-tier case | The spine's own LAG is in the engine; three tiers is a function and a test | The engine has two tiers |
