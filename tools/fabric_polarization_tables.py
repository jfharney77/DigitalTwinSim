#!/usr/bin/env python3
"""Hash polarization when ECMP runs over LAGs: the exact tables (DCI-393).

    python3 tools/fabric_polarization_tables.py            # every table
    python3 tools/fabric_polarization_tables.py --json     # the same, as JSON
    python3 tools/fabric_polarization_tables.py --quick    # skip the Monte Carlo

This is the second implementation of what
``PhysicsFabric/backend/app/polarization.py`` and ``ecmp.py`` compute. It
shares no code with the backend and imports nothing from it:

* the multinomial maximum is counted in whole numbers (ways to put F labelled
  flows in n wires with no wire above k) and divided once, as a ``Fraction``;
  the backend reads the same coefficient with a floating roots-of-unity filter;
* the CRCs here are bit-at-a-time shift registers; the backend's are
  table-driven;
* the lemmas are checked by brute enumeration of hash values, and the linear
  algebra (affine constants, the rank of two CRCs side by side) by Gaussian
  elimination over GF(2).

``PhysicsFabric/backend/tests/test_polarization.py`` runs both and compares.
The derivation is in ``PhysicsFabric/spec_polarization.md``.

Everything printed without the words "Monte Carlo" is exact. The Monte Carlo
rows use ``random.Random(391)`` and say so.
"""

from __future__ import annotations

import argparse
import json
import random
from fractions import Fraction
from math import comb, gcd

HASH_BITS = 32
KEY_BYTES = 13          # an IPv4 5-tuple: 4 + 4 + 2 + 2 + 1
MC_SEED = 391

#: (flows per group F, spines S, LAG members m): the spec's five rows.
TABLE_ROWS = [(16, 4, 2), (64, 4, 2), (16, 4, 4), (16, 6, 4), (16, 3, 2)]
TABLE_GROUPS = 16


# --- The exact multinomial maximum ------------------------------------------

def ways_max_le(flows: int, wires: int, k: int) -> int:
    """Ways to give each of ``flows`` labelled flows one of ``wires`` wires
    with no wire holding more than ``k``. A whole number: wire by wire, choose
    which of the remaining flows it takes."""
    if wires == 0:
        return 1 if flows == 0 else 0
    row = [1] + [0] * flows          # row[f]: ways for the wires done so far
    for _ in range(wires):
        nxt = [0] * (flows + 1)
        for f in range(flows + 1):
            total = 0
            for j in range(min(k, f) + 1):
                if row[f - j]:
                    total += comb(f, j) * row[f - j]
            nxt[f] = total
        row = nxt
    return row[flows]


def p_max_le(flows: int, wires: int, k: int) -> Fraction:
    return Fraction(ways_max_le(flows, wires, k), wires ** flows)


def expected_max(flows: int, classes: list[tuple[int, int]]) -> Fraction:
    """E[most loaded wire] over independent groups. ``classes`` is a list of
    (wires reachable in a group, how many such groups); every group holds
    ``flows`` flows."""
    total = Fraction(0)
    for k in range(flows):
        p_all = Fraction(1)
        for wires, groups in classes:
            p_all *= p_max_le(flows, wires, k) ** groups
        total += 1 - p_all
    return total


def wires_reachable(spines: int, members: int, polarized: bool) -> int:
    d = gcd(spines, members) if polarized else 1
    return spines * members // d


def table() -> list[dict]:
    rows = []
    for flows, s, m in TABLE_ROWS:
        ideal = expected_max(flows, [(wires_reachable(s, m, False), TABLE_GROUPS)])
        polar = expected_max(flows, [(wires_reachable(s, m, True), TABLE_GROUPS)])
        rows.append({
            "flows": flows, "spines": s, "members": m, "gcd": gcd(s, m),
            "independent": ideal, "polarized": polar,
            "ratio": polar / ideal, "fair": Fraction(flows, s * m),
        })
    return rows


# --- Lemma 1: the same value, two moduli -------------------------------------

def joint_counts(spines: int, members: int, modulus: int,
                 lag_value=lambda h: h) -> dict[tuple[int, int], int]:
    """How many hash values in [0, modulus) land on each (spine, member)."""
    out: dict[tuple[int, int], int] = {}
    for h in range(modulus):
        key = (h % spines, lag_value(h) % members)
        out[key] = out.get(key, 0) + 1
    return out


def lemma1(max_ways: int = 8) -> list[dict]:
    """Every (S, m) up to ``max_ways``: over one full period lcm(S, m) each
    spine reaches exactly m / d members, each once."""
    rows = []
    for s in range(1, max_ways + 1):
        for m in range(1, max_ways + 1):
            d = gcd(s, m)
            period = s * m // d
            counts = joint_counts(s, m, period)
            per_spine = {a: sorted(b for (x, b) in counts if x == a) for a in range(s)}
            assert all(v == 1 for v in counts.values()), (s, m)
            assert len(counts) == s * m // d, (s, m)
            for a, bs in per_spine.items():
                assert bs == [b for b in range(m) if b % d == a % d], (s, m, a)
            rows.append({"spines": s, "members": m, "gcd": d,
                         "wiresUsed": len(counts), "wires": s * m,
                         "fraction": Fraction(1, d)})
    return rows


def modulo_bias(period: int, bits: int) -> Fraction:
    """Total-variation distance between (h mod period) for h uniform on
    [0, 2^bits) and the uniform law on [0, period). Exact: 2^bits = q period
    + r, r residues are hit q + 1 times."""
    r = (1 << bits) % period
    return Fraction(r * (period - r), period * (1 << bits))


def lemma1_bias(bits: int = 16) -> list[dict]:
    """The bias by counting every ``bits``-bit hash, against the closed form,
    and the closed form at 32 bits."""
    rows = []
    for s, m in ((4, 2), (3, 2), (6, 4), (5, 3), (7, 8), (6, 8)):
        period = s * m // gcd(s, m)
        counts = [0] * period
        for h in range(1 << bits):
            counts[h % period] += 1
        counted = sum(abs(Fraction(c, 1 << bits) - Fraction(1, period))
                      for c in counts) / 2
        assert counted == modulo_bias(period, bits), (s, m)
        assert modulo_bias(period, HASH_BITS) <= Fraction(period, 4 << HASH_BITS)
        rows.append({"spines": s, "members": m, "period": period,
                     "bias16": counted, "bias32": modulo_bias(period, HASH_BITS)})
    return rows


# --- CRCs, one bit at a time ---------------------------------------------------

CRC32_REFLECTED = 0xEDB88320        # CRC-32 (IEEE 802.3), polynomial 0x04C11DB7
CRC32C_REFLECTED = 0x82F63B78       # CRC-32C (Castagnoli), polynomial 0x1EDC6F41


def crc(data: bytes, poly: int = CRC32_REFLECTED, init: int = 0xFFFFFFFF,
        xorout: int = 0xFFFFFFFF) -> int:
    reg = init
    for byte in data:
        reg ^= byte
        for _ in range(8):
            reg = (reg >> 1) ^ poly if reg & 1 else reg >> 1
    return reg ^ xorout


assert crc(b"123456789") == 0xCBF43926
assert crc(b"123456789", CRC32C_REFLECTED) == 0xE3069283


def gf2_rank(vectors: list[int]) -> int:
    basis: dict[int, int] = {}          # leading bit -> vector
    for v in vectors:
        while v:
            top = v.bit_length() - 1
            if top not in basis:
                basis[top] = v
                break
            v ^= basis[top]
    return len(basis)


def _bit_keys() -> list[bytes]:
    return [(1 << i).to_bytes(KEY_BYTES, "big") for i in range(KEY_BYTES * 8)]


def lemma2(keys: int = 10_000) -> dict:
    """Which seeds move a CRC by a constant. For each scheme, the number of
    distinct values of (seeded CRC) xor (plain CRC) over ``keys`` random
    13-byte keys: 1 means the seed is an XOR by a constant."""
    rng = random.Random(MC_SEED)
    sample = [rng.randbytes(KEY_BYTES) for _ in range(keys)]
    plain = [crc(x) for x in sample]
    out: dict = {"keys": keys, "schemes": []}

    def record(name: str, seeded: list[int], note: str) -> None:
        diffs = {a ^ b for a, b in zip(seeded, plain)}
        # Does the seeded hash still polarize a 4-way ECMP on the plain one?
        pairs = {(p % 4, s % 2) for p, s in zip(plain, seeded)}
        out["schemes"].append({
            "scheme": name, "distinctDifferences": len(diffs),
            "constant": f"0x{next(iter(diffs)):08X}" if len(diffs) == 1 else None,
            "pairsSeenOf8": len(pairs), "note": note,
        })

    for seed in (0x00000000, 0x12345678, 0xDEADBEEF):
        record(f"initial register 0x{seed:08X}",
               [crc(x, init=seed) for x in sample],
               "XOR by a constant that depends on the seed and the key length")
    mask = bytes.fromhex("a5c3960f1e2d4b78695a3c0ff0")
    record("constant XORed into the key",
           [crc(bytes(a ^ b for a, b in zip(x, mask))) for x in sample],
           "XOR by a constant")
    record("constant bytes before the key",
           [crc(b"\x5a\xa5\x3c" + x) for x in sample],
           "the same as starting from another register value")
    record("constant bytes after the key",
           [crc(x + b"\x5a\xa5\x3c") for x in sample],
           "NOT a constant: the register is multiplied by x^24 mod P first")
    record("other polynomial (CRC-32C)",
           [crc(x, CRC32C_REFLECTED) for x in sample],
           "a different function of the key")
    return out


def lemma2_xor_enumeration(bits: int = 12) -> dict:
    """b = (h xor c) mod m against a = h mod S, for every h of ``bits`` bits
    and every constant c: the power-of-two part of gcd(S, m) survives every
    constant; the odd part does not."""
    worst: dict[str, dict] = {}
    for s in range(2, 9):
        for m in range(2, 9):
            d = gcd(s, m)
            d2 = d & -d                       # the power of two in d
            fractions = set()
            for c in range(1 << 6):
                pairs = {(h % s, (h ^ c) % m) for h in range(1 << bits)}
                for a, b in pairs:
                    # Whatever c is, b mod d2 is a mod d2 relabelled by c.
                    assert (b ^ c) % d2 == a % d2, (s, m, c)
                fractions.add(Fraction(len(pairs), s * m))
                if d == d2:
                    assert len(pairs) == s * m // d, (s, m, c)
            worst[f"{s},{m}"] = {
                "gcd": d, "powerOfTwoPart": d2,
                "fractionMin": min(fractions), "fractionMax": max(fractions),
            }
    return worst


def lemma3() -> dict:
    """Two CRCs of one key, side by side, as a linear map over GF(2): rank 64
    means a uniform key gives a uniform pair, so the two hashes are exactly
    independent. One CRC alone has rank 32: its low and high halves are
    independent of each other."""
    zero = bytes(KEY_BYTES)
    z1, z2 = crc(zero), crc(zero, CRC32C_REFLECTED)
    both, one = [], []
    for key in _bit_keys():
        a = crc(key) ^ z1
        b = crc(key, CRC32C_REFLECTED) ^ z2
        both.append((a << 32) | b)
        one.append(a)
    # Bit slices: every (S, m) up to 8, low 16 bits for ECMP, high 16 for the LAG.
    for s in range(1, 9):
        for m in range(1, 9):
            lows = {x % s for x in range(1 << 16)}
            highs = {x % m for x in range(1 << 16)}
            assert len(lows) == s and len(highs) == m
    return {
        "rankTwoPolynomials": gf2_rank(both), "rankOnePolynomial": gf2_rank(one),
        "keyBits": KEY_BYTES * 8,
        "sliceBias16": {str(n): modulo_bias(n, 16) for n in (3, 5, 6, 7)},
    }


def lemma4(max_ways: int = 8) -> list[dict]:
    """Two tiers of ECMP on one hash: a spine reached with h mod S1 sees only
    S2 / gcd(S1, S2) of its S2 next hops. And the spine's own LAG."""
    rows = []
    for s1 in range(1, max_ways + 1):
        for s2 in range(1, max_ways + 1):
            d = gcd(s1, s2)
            period = s1 * s2 // d
            for a in range(s1):
                seen = {h % s2 for h in range(period * 3) if h % s1 == a}
                assert len(seen) == s2 // d, (s1, s2, a)
            rows.append({"tier1": s1, "tier2": s2, "fractionUsed": Fraction(1, d)})
    return rows


# --- Monte Carlo on real CRCs --------------------------------------------------

def monte_carlo(flows: int = 16, spines: int = 4, members: int = 2,
                leaves: int = 16, trials: int = 500) -> dict:
    """Uplink groups only. Every trial draws ``leaves`` x ``flows`` random
    13-byte keys and counts the fullest wire under each LAG hash."""
    rng = random.Random(MC_SEED)
    schemes = ("same", "affine-seed", "other-polynomial", "bit-slice")
    sums = {s: 0 for s in schemes}
    squares = {s: 0 for s in schemes}
    used = {s: 0 for s in schemes}
    for _ in range(trials):
        worst = {s: 0 for s in schemes}
        for _leaf in range(leaves):
            load = {s: {} for s in schemes}
            for _flow in range(flows):
                key = rng.randbytes(KEY_BYTES)
                h = crc(key)
                picks = {
                    "same": (h % spines, h % members),
                    "affine-seed": (h % spines, crc(key, init=0x12345678) % members),
                    "other-polynomial": (h % spines, crc(key, CRC32C_REFLECTED) % members),
                    "bit-slice": ((h & 0xFFFF) % spines, (h >> 16) % members),
                }
                for s, wire in picks.items():
                    load[s][wire] = load[s].get(wire, 0) + 1
            for s in schemes:
                worst[s] = max(worst[s], max(load[s].values()))
                used[s] += len(load[s])
        for s in schemes:
            sums[s] += worst[s]
            squares[s] += worst[s] ** 2
    out = {"seed": MC_SEED, "trials": trials, "leaves": leaves, "flows": flows,
           "spines": spines, "members": members, "schemes": {}}
    for s in schemes:
        mean = sums[s] / trials
        var = max(squares[s] / trials - mean ** 2, 0.0)
        out["schemes"][s] = {
            "meanWorstWire": round(mean, 4),
            "standardError": round((var / trials) ** 0.5, 4),
            "meanWiresUsedPerLeaf": round(used[s] / (trials * leaves), 3),
        }
    return out


# --- Output ----------------------------------------------------------------------

def _plain(value):
    if isinstance(value, Fraction):
        return {"exact": f"{value.numerator}/{value.denominator}"
                if value.denominator.bit_length() < 80 else None,
                "value": float(value)}
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    return value


def everything(quick: bool = False) -> dict:
    out = {
        "table": table(),
        "mixed": {
            # Leaf polarized, spine not (and the reverse): 8 groups of each.
            "16 flows, S=4, m=2, uplinks polarized only":
                expected_max(16, [(4, 8), (8, 8)]),
            "16 flows, S=4, m=2, both polarized, 8 leaves":
                expected_max(16, [(4, 16)]),
            "16 flows, S=4, m=2, neither, 8 leaves":
                expected_max(16, [(8, 16)]),
            "16 flows, S=3 alive, m=2, 8 leaves":
                expected_max(16, [(6, 16)]),
            "16 flows, S=4, no LAG, 8 leaves":
                expected_max(16, [(4, 16)]),
        },
        "lemma1": [r for r in lemma1() if r["gcd"] > 1],
        "lemma1Bias": lemma1_bias(),
        "lemma2": lemma2(),
        "lemma2Xor": lemma2_xor_enumeration(),
        "lemma3": lemma3(),
        "lemma4": [r for r in lemma4() if r["fractionUsed"] != 1][:6],
    }
    if not quick:
        out["monteCarlo"] = monte_carlo()
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--quick", action="store_true", help="skip the Monte Carlo")
    args = ap.parse_args()
    data = everything(args.quick)
    if args.json:
        print(json.dumps(_plain(data), indent=1))
        return

    print("Expected fullest wire, 16 groups (exact, rational arithmetic)")
    print(" F  S  m  d   independent   polarized   ratio   fair")
    for r in data["table"]:
        print(f"{r['flows']:>2} {r['spines']:>2} {r['members']:>2} {r['gcd']:>2}"
              f"   {float(r['independent']):>10.6f}  {float(r['polarized']):>10.6f}"
              f"  {float(r['ratio']):.4f}  {float(r['fair']):.4f}")
    print("\nOther group mixes (exact)")
    for name, v in data["mixed"].items():
        print(f"  {name}: {float(v):.6f}")
    print("\nLemma 1: fraction of a leaf's S x m wires one hash reaches (gcd > 1 only)")
    print("  " + "  ".join(f"{r['spines']}x{r['members']}:1/{r['gcd']}" for r in data["lemma1"]))
    print("\nLemma 1 bias, total variation from uniform (16-bit counted, 32-bit closed form)")
    for r in data["lemma1Bias"]:
        print(f"  S={r['spines']} m={r['members']} period {r['period']:>2}: "
              f"{float(r['bias16']):.3e}  {float(r['bias32']):.3e}")
    print(f"\nLemma 2: seeded CRC-32 xor plain CRC-32 over {data['lemma2']['keys']} keys")
    for s in data["lemma2"]["schemes"]:
        print(f"  {s['scheme']:<34} {s['distinctDifferences']:>6} distinct"
              f"  {s['constant'] or '':<11} (spine, member) pairs seen: {s['pairsSeenOf8']} of 8")
    print("\nLemma 2, XOR constant with any modulus: fraction of wires reached, min to max over constants")
    for key in ("4,2", "4,4", "6,4", "6,6", "3,3", "6,3", "5,5", "8,6"):
        r = data["lemma2Xor"][key]
        print(f"  S,m = {key}: gcd {r['gcd']}, power-of-two part {r['powerOfTwoPart']}, "
              f"{float(r['fractionMin']):.3f} to {float(r['fractionMax']):.3f}")
    l3 = data["lemma3"]
    print(f"\nLemma 3: rank over GF(2) of (CRC-32, CRC-32C) on a {l3['keyBits']}-bit key: "
          f"{l3['rankTwoPolynomials']} of 64; of CRC-32 alone: {l3['rankOnePolynomial']} of 32")
    print("\nLemma 4: fraction of tier-2 next hops a tier-1 choice leaves")
    print("  " + "  ".join(f"{r['tier1']}->{r['tier2']}:{r['fractionUsed']}" for r in data["lemma4"]))
    if "monteCarlo" in data:
        mc = data["monteCarlo"]
        print(f"\nMonte Carlo, seed {mc['seed']}, {mc['trials']} trials x {mc['leaves']} leaves, "
              f"real CRCs on random {KEY_BYTES}-byte keys")
        for name, s in mc["schemes"].items():
            print(f"  {name:<18} worst wire {s['meanWorstWire']:.3f} "
                  f"(standard error {s['standardError']:.3f}), "
                  f"wires used per leaf {s['meanWiresUsedPerLeaf']:.2f} of 8")


if __name__ == "__main__":
    main()
