"""Hash polarization: ECMP over LAGs (DCI-393). Pure module, no randomness.

A leaf that reaches each of S spines over a port-channel of m wires hashes a
flow twice in one switch: ECMP picks the spine, the LAG picks the wire. With a
w-bit hash h, uniform over flows,

    spine  a = h mod S          member  b = g(h) mod m

What g is decides how many of the S x m wires can ever carry a flow.

* ``same``: g is the identity. By the Chinese remainder theorem the pair
  (a, b) is fixed by h mod lcm(S, m) and b = a (mod d), d = gcd(S, m): each
  spine reaches m / d of its m members, the leaf S m / d of its wires, the
  fraction 1 / d.
* ``affine-seed``: g(h) = h xor c. That is what a seed does when it is a
  CRC's initial register value, a constant XORed into the key or constant
  bytes placed before it. XOR by a constant relabels residues modulo a power
  of two and nothing else, so the power of two in d survives every constant.
  The odd part of d depends on the constant; the twin counts only the part
  that holds for all of them and flags the rest (``is_approximate``).
* ``other-polynomial``: g is a different CRC of the same key. Two coprime
  generator polynomials of degree 32 make a uniform key of 64 bits or more a
  uniform pair, so b is independent of a.
* ``bit-slice``: ECMP reads the low 16 bits of h and the LAG the high 16.
  Disjoint bits of a uniform value are independent for every S and m.

The same argument one hop on: a spine sees only flows with h = a (mod S), so
its own LAG down to a leaf reaches m / d members if it hashes the same way.

Pricing reuses the DCI-048 multinomial exactly: a group of F flows lands on
the wires it can reach, n_up = S m / d_up for the L uplink groups and
n_down = S m / d_down for the L downlink groups,

    E[fullest wire] = sum_k (1 - P_up(max <= k)^L * P_down(max <= k)^L)

and the imbalance is taken against the fair share over all S m wires, so a
wire that was bought and carries nothing counts.

The CRCs at the bottom are a reference for the test suite's seeded Monte
Carlo; the engine never calls them. Derivation, proofs and the tables:
``spec_polarization.md``. The independent second implementation is
``tools/fabric_polarization_tables.py``.
"""

from __future__ import annotations

import math

from . import ecmp

LAG_HASHES = ("same", "affine-seed", "other-polynomial", "bit-slice")

#: What was read on 2026-12-18 about how real switches seed and choose these
#: hashes. None of them says how a seed enters the hash function.
SOURCES = (
    "https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-515/Layer-3/Routing/Equal-Cost-Multipath-Load-Sharing/",
    "https://www.cisco.com/c/en/us/support/docs/ip/express-forwarding-cef/116376-technote-cef-00.html",
    "https://raw.githubusercontent.com/sonic-net/SONiC/master/doc/hash/hash-design.md",
)

#: The low bits of the affine constant the drawing uses to relabel members.
#: Any value gives the same count of dark wires; this one moves them.
AFFINE_RELABEL = 1

SLICE_BITS = 16


def power_of_two_part(n: int) -> int:
    """The largest power of two dividing n (n >= 1)."""
    return n & -n


def gcd_stage(ways: int, members: int, lag_hash: str) -> int:
    """d: one hash stage reaches 1 / d of the wires behind an earlier choice
    among ``ways``. 1 when the two choices are independent."""
    if ways < 1 or members < 1:
        return 1
    d = math.gcd(ways, members)
    if lag_hash == "same":
        return d
    if lag_hash == "affine-seed":
        return power_of_two_part(d)
    return 1


def is_approximate(ways: int, members: int, lag_hash: str) -> bool:
    """True when the count is a bound, not an identity: an XOR seed with an
    odd factor in gcd(S, m). That factor polarizes for some constants and
    not for others."""
    if lag_hash != "affine-seed" or ways < 1 or members < 1:
        return False
    d = math.gcd(ways, members)
    return d != power_of_two_part(d)


def n_eff(ways: int, members: int, lag_hash: str) -> int:
    """Wires one group's flows can reach: S m / d."""
    return ways * members // gcd_stage(ways, members, lag_hash)


def lit_members(ways: int, members: int, lag_hash: str) -> tuple[tuple[int, ...], ...]:
    """For each of the ``ways`` (live spines, in order), the LAG members a
    flow sent that way can land on."""
    d = gcd_stage(ways, members, lag_hash)
    relabel = AFFINE_RELABEL if lag_hash == "affine-seed" else 0
    return tuple(
        tuple(b for b in range(members) if (b ^ relabel) % d == a % d)
        for a in range(ways)
    )


def three_tier_fraction(tier1_ways: int, tier2_ways: int) -> float:
    """Leaf to spine among S1, spine to super-spine among S2, one hash value
    with modulo selection at both: each spine uses 1 / gcd(S1, S2) of its
    super-spine links. Not wired into the engine, which has two tiers."""
    return 1.0 / math.gcd(tier1_ways, tier2_ways)


def modulo_bias(period: int, bits: int = 32) -> float:
    """Total-variation distance of (h mod period) from uniform for h uniform
    on [0, 2^bits): r (period - r) / (period 2^bits), r = 2^bits mod period.
    At most period / 2^(bits + 2), and zero when period is a power of two."""
    r = (1 << bits) % period
    return r * (period - r) / (period * (1 << bits))


def expected_max(flows: int, wires_up: int, wires_down: int, leaves: int) -> float:
    """Expected flow count on the fullest wire of a fabric with ``leaves``
    uplink groups of ``wires_up`` reachable wires and as many downlink groups
    of ``wires_down``, ``flows`` equal flows in each."""
    if flows <= 0:
        return 0.0
    if wires_up == wires_down:
        return ecmp.expected_fabric_max(flows, wires_up, 2 * leaves)
    if flows > ecmp.EXACT_MAX_FLOWS:
        # The groups with fewer wires hold the maximum: their mean is at
        # least twice the others'. A lower bound, tight at this size.
        return ecmp.expected_fabric_max(flows, min(wires_up, wires_down), leaves)
    k_up, cdf_up = ecmp.group_max_cdf(flows, wires_up)
    k_down, cdf_down = ecmp.group_max_cdf(flows, wires_down)

    def p(k0: int, cdf: tuple[float, ...], k: int) -> float:
        if k < k0:
            return 0.0
        i = k - k0
        return cdf[i] if i < len(cdf) else 1.0

    top = max(k_up + len(cdf_up), k_down + len(cdf_down))
    return math.fsum(
        1.0 - (p(k_up, cdf_up, k) * p(k_down, cdf_down, k)) ** leaves
        for k in range(top)
    )


def p_even(flows: int, wires: int, wires_up: int, wires_down: int, leaves: int) -> float:
    """Chance that no wire anywhere is above ceil(F / wires), the most even
    the flows could sit on all ``wires``. Zero when a group cannot reach
    enough wires to be that even."""
    if flows <= 0 or wires <= 1:
        return 1.0
    if flows > ecmp.EXACT_MAX_FLOWS:
        return 0.0
    k = -(-flows // wires)
    return (ecmp.p_max_le(flows, wires_up, k) * ecmp.p_max_le(flows, wires_down, k)) ** leaves


# --- Reference CRCs (for the tests' Monte Carlo; never called by the engine) ---

_CRC32_REFLECTED = 0xEDB88320       # CRC-32, IEEE 802.3
_CRC32C_REFLECTED = 0x82F63B78      # CRC-32C, Castagnoli


def _table(poly: int) -> tuple[int, ...]:
    out = []
    for n in range(256):
        c = n
        for _ in range(8):
            c = (c >> 1) ^ poly if c & 1 else c >> 1
        out.append(c)
    return tuple(out)


_T32 = _table(_CRC32_REFLECTED)
_T32C = _table(_CRC32C_REFLECTED)


def _crc(data: bytes, table: tuple[int, ...], init: int) -> int:
    reg = init
    for byte in data:
        reg = table[(reg ^ byte) & 0xFF] ^ (reg >> 8)
    return reg ^ 0xFFFFFFFF


def crc32(data: bytes, init: int = 0xFFFFFFFF) -> int:
    """CRC-32 (IEEE 802.3). ``init`` is the register's starting value."""
    return _crc(data, _T32, init)


def crc32c(data: bytes, init: int = 0xFFFFFFFF) -> int:
    """CRC-32C (Castagnoli)."""
    return _crc(data, _T32C, init)


def choose(key: bytes, ways: int, members: int, lag_hash: str,
           seed: int = 0x12345678) -> tuple[int, int]:
    """(spine, member) for one flow key under a LAG hash, on real CRCs."""
    h = crc32(key)
    if lag_hash == "same":
        return h % ways, h % members
    if lag_hash == "affine-seed":
        return h % ways, crc32(key, seed) % members
    if lag_hash == "other-polynomial":
        return h % ways, crc32c(key) % members
    if lag_hash == "bit-slice":
        mask = (1 << SLICE_BITS) - 1
        return (h & mask) % ways, (h >> SLICE_BITS) % members
    raise ValueError(f"unknown LAG hash {lag_hash!r}")
