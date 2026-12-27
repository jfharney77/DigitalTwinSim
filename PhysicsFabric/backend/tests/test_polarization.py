"""DCI-393: hash polarization when ECMP runs over LAGs.

Two implementations are compared here. ``app/polarization.py`` (with
``app/ecmp.py``'s floating roots-of-unity filter) is what the engine runs.
``tools/fabric_polarization_tables.py`` imports nothing from this app: whole
number counting and ``Fraction`` for the multinomial, bit-at-a-time CRCs,
brute enumeration for the lemmas. The randomness (seed 391) lives in this
file and in the tool, never in the engine.
"""

from __future__ import annotations

import importlib.util
import math
import random
import zlib
from fractions import Fraction
from pathlib import Path

import pytest

from app import ecmp, polarization
from app.engine import simulate
from app.models import FabricConfig, Scenario, SimEvent, Workload
from app.presets import (
    CONFIG_PRESETS,
    ELEPHANTS,
    EXPLAINS,
    GUIDED_SCENARIOS,
    LAG_FIXED,
    LAG_POLARIZED,
    SN6000_STATIC,
)
from app.validation import validate
from twinkit.testing import assert_engine_is_pure

SCRIPT = Path(__file__).resolve().parents[3] / "tools" / "fabric_polarization_tables.py"
_spec = importlib.util.spec_from_file_location("fabric_polarization_tables", SCRIPT)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

# The spec's table: uplink groups only, 16 of them, to three decimals.
SPEC_TABLE = {
    (16, 4, 2): (5.997, 8.344, 1.391, 2.0),
    (64, 4, 2): (15.522, 24.479, 1.577, 8.0),
    (16, 4, 4): (4.514, 8.344, 1.848, 1.0),
    (16, 6, 4): (3.911, 5.053, 1.292, 0.667),
    (16, 3, 2): (6.841, 6.841, 1.000, 2.667),
}


def test_the_module_is_pure_and_the_tool_shares_nothing_with_it():
    assert_engine_is_pure(polarization, also_ban=("random",))
    source = SCRIPT.read_text(encoding="utf-8")
    assert "import app" not in source and "from app" not in source
    assert "PhysicsFabric.backend" not in source and "sys.path" not in source


# --- The exact table ---------------------------------------------------------

def test_the_exact_tool_reproduces_the_spec_table_to_three_decimals():
    rows = {(r["flows"], r["spines"], r["members"]): r for r in tool.table()}
    assert set(rows) == set(SPEC_TABLE)
    for key, (ideal, polar, ratio, fair) in SPEC_TABLE.items():
        r = rows[key]
        assert isinstance(r["polarized"], Fraction)
        assert round(float(r["independent"]), 3) == ideal, key
        assert round(float(r["polarized"]), 3) == polar, key
        assert round(float(r["ratio"]), 3) == ratio, key
        assert round(float(r["fair"]), 3) == fair, key
        assert r["gcd"] == math.gcd(key[1], key[2])


def test_the_backend_agrees_with_the_exact_tool_on_the_table():
    """Floating roots-of-unity against rational counting: the same numbers."""
    for flows, s, m in SPEC_TABLE:
        for lag_hash in ("same", "other-polynomial"):
            n = polarization.n_eff(s, m, lag_hash)
            assert n == tool.wires_reachable(s, m, lag_hash == "same")
            exact = tool.expected_max(flows, [(n, 16)])
            assert ecmp.expected_fabric_max(flows, n, 16) == pytest.approx(float(exact), abs=1e-9)
            # 8 uplink groups and 8 downlink groups of the same reach.
            assert polarization.expected_max(flows, n, n, 8) == pytest.approx(float(exact), abs=1e-9)


@pytest.mark.parametrize("flows", [1, 2, 5, 16, 33])
def test_the_cdf_agrees_with_exact_counting_on_every_wire_count_the_engine_can_ask(flows):
    """S <= 8 and m <= 8 give up to 64 wires, many more than DCI-048's eight,
    and often more wires than flows. Every k, every wire count."""
    for wires in sorted({s * m // d for s in range(1, 9) for m in range(1, 9)
                         for d in (1, math.gcd(s, m))}):
        for k in range(0, flows + 1):
            exact = tool.p_max_le(flows, wires, k)
            assert ecmp.p_max_le(flows, wires, k) == pytest.approx(float(exact), abs=2e-10), (
                flows, wires, k)


def test_mixed_groups_match_exact_counting():
    """Leaf polarized, spine not (and the reverse): L groups of each reach."""
    for flows, n_up, n_down, leaves in ((16, 4, 8, 8), (16, 8, 4, 8), (16, 6, 12, 4),
                                        (64, 4, 8, 16), (7, 2, 4, 3), (3, 8, 64, 2)):
        exact = tool.expected_max(flows, [(n_up, leaves), (n_down, leaves)])
        got = polarization.expected_max(flows, n_up, n_down, leaves)
        assert got == pytest.approx(float(exact), abs=1e-9), (flows, n_up, n_down, leaves)
    assert round(polarization.expected_max(16, 4, 8, 8), 3) == 7.845


def test_p_even_matches_exact_counting():
    for flows, s, m, leaves in ((16, 4, 2, 8), (8, 4, 2, 2), (6, 3, 2, 4), (16, 4, 4, 2)):
        wires = s * m
        k = -(-flows // wires)
        for lag_hash in ("same", "other-polynomial"):
            n = polarization.n_eff(s, m, lag_hash)
            exact = float(tool.p_max_le(flows, n, k) ** (2 * leaves))
            assert polarization.p_even(flows, wires, n, n, leaves) == pytest.approx(exact, rel=1e-8, abs=1e-300)
    # A polarized group cannot be as even as the wires bought would allow.
    assert polarization.p_even(16, 8, 4, 4, 8) == 0.0


def test_the_ratio_tends_to_d_as_flows_grow():
    """More flows do not average polarization away: the dark wires carry
    nothing whatever F is, so polarized over ideal climbs toward d."""
    ratios = [
        ecmp.expected_fabric_max(f, 4, 16) / ecmp.expected_fabric_max(f, 8, 16)
        for f in (16, 64, 256, 1024, 2048)
    ]
    assert ratios == sorted(ratios)
    assert round(ratios[0], 3) == 1.391 and round(ratios[1], 3) == 1.577
    assert 1.8 < ratios[-1] < 2.0


# --- Lemma 1 -----------------------------------------------------------------

def test_lemma_1_by_enumeration_and_in_the_backend():
    rows = tool.lemma1()              # asserts the CRT structure for S, m <= 8
    assert len(rows) == 64
    for r in rows:
        s, m, d = r["spines"], r["members"], r["gcd"]
        assert polarization.gcd_stage(s, m, "same") == d
        assert polarization.n_eff(s, m, "same") == r["wiresUsed"] == s * m // d
        lit = polarization.lit_members(s, m, "same")
        # The backend's lit members are the pairs enumeration found.
        pairs = set(tool.joint_counts(s, m, s * m // d))
        assert {(a, b) for a, row in enumerate(lit) for b in row} == pairs
    cases = {(4, 2): 2, (4, 4): 4, (6, 4): 2, (3, 2): 1}
    for (s, m), d in cases.items():
        assert polarization.gcd_stage(s, m, "same") == d


def test_lemma_1_bias_bound():
    rows = tool.lemma1_bias()         # counts every 16-bit hash against the closed form
    for r in rows:
        period = r["period"]
        assert polarization.modulo_bias(period, 16) == pytest.approx(float(r["bias16"]), rel=1e-12)
        assert polarization.modulo_bias(period, 32) == pytest.approx(float(r["bias32"]), rel=1e-12)
        assert polarization.modulo_bias(period, 32) <= period / 2 ** 34
    assert polarization.modulo_bias(4) == 0.0       # the preset: a power of two, no bias
    assert polarization.modulo_bias(56) < 4e-9      # the worst period with S, m <= 8


# --- Lemma 2 -----------------------------------------------------------------

def test_reference_crcs_are_the_standard_ones():
    assert polarization.crc32(b"123456789") == 0xCBF43926 == zlib.crc32(b"123456789")
    assert polarization.crc32c(b"123456789") == 0xE3069283
    rng = random.Random(393)
    for _ in range(300):
        key = rng.randbytes(rng.randrange(0, 40))
        assert polarization.crc32(key) == zlib.crc32(key) == tool.crc(key)
        assert polarization.crc32c(key) == tool.crc(key, tool.CRC32C_REFLECTED)
        seed = rng.getrandbits(32)
        assert polarization.crc32(key, seed) == tool.crc(key, init=seed)


def test_lemma_2_a_seeded_crc_is_the_plain_crc_xor_a_constant():
    """Ten thousand 13-byte keys, three seeds: one constant each."""
    rng = random.Random(tool.MC_SEED)
    keys = [rng.randbytes(13) for _ in range(10_000)]
    plain = [polarization.crc32(k) for k in keys]
    constants = set()
    for seed in (0x00000000, 0x12345678, 0xDEADBEEF):
        diffs = {polarization.crc32(k, seed) ^ p for k, p in zip(keys, plain)}
        assert len(diffs) == 1, f"seed {seed:#x} is not an XOR by a constant"
        constants |= diffs
    assert len(constants) == 3
    # The constant depends on the key length: it is not a property of the seed alone.
    assert (polarization.crc32(b"\0" * 13, 0x12345678) ^ polarization.crc32(b"\0" * 13)) != (
        polarization.crc32(b"\0" * 14, 0x12345678) ^ polarization.crc32(b"\0" * 14))


def test_lemma_2_which_seeds_are_constants_and_which_are_not():
    """A deviation from the catalog spec, which listed appended bytes with
    the affine seeds. Bytes after the key multiply the register by a power
    of x: not an XOR, and the polarization goes."""
    found = {s["scheme"]: s for s in tool.lemma2(keys=4000)["schemes"]}
    for name in ("initial register 0x12345678", "constant XORed into the key",
                 "constant bytes before the key"):
        assert found[name]["distinctDifferences"] == 1, name
        assert found[name]["pairsSeenOf8"] == 4, name
    for name in ("constant bytes after the key", "other polynomial (CRC-32C)"):
        assert found[name]["distinctDifferences"] > 3900, name
        assert found[name]["pairsSeenOf8"] == 8, name


def test_lemma_2_an_xor_seed_keeps_the_power_of_two_part_for_every_constant():
    """Also a deviation: the spec treated an XOR seed with a LAG that is not a
    power of two as no polarization. The power of two in gcd(S, m) survives
    every constant; only the odd part depends on it."""
    table = tool.lemma2_xor_enumeration(bits=10)     # asserts it for every c < 64
    for key, r in table.items():
        s, m = (int(x) for x in key.split(","))
        d2 = polarization.gcd_stage(s, m, "affine-seed")
        assert d2 == r["powerOfTwoPart"] == polarization.power_of_two_part(math.gcd(s, m))
        # The backend's count is the most any constant leaves reachable.
        assert Fraction(1, d2) == r["fractionMax"], key
        assert r["fractionMin"] == Fraction(1, r["gcd"]), key       # c = 0 is "same"
        assert polarization.is_approximate(s, m, "affine-seed") == (r["gcd"] != d2)
    assert polarization.gcd_stage(6, 6, "affine-seed") == 2
    assert polarization.gcd_stage(3, 3, "affine-seed") == 1
    assert polarization.is_approximate(3, 3, "affine-seed")
    assert not polarization.is_approximate(4, 2, "affine-seed")
    assert not polarization.is_approximate(3, 3, "same")


def test_the_affine_relabelling_moves_the_dark_wires_and_keeps_their_number():
    for s in range(1, 9):
        for m in range(1, 9):
            same = polarization.lit_members(s, m, "same")
            affine = polarization.lit_members(s, m, "affine-seed")
            d2 = polarization.gcd_stage(s, m, "affine-seed")
            assert sum(map(len, affine)) == s * m // d2
            if d2 > 1:
                assert same != affine
            if d2 == math.gcd(s, m):
                assert sum(map(len, same)) == sum(map(len, affine))
    assert polarization.lit_members(4, 2, "same") == ((0,), (1,), (0,), (1,))
    assert polarization.lit_members(4, 2, "affine-seed") == ((1,), (0,), (1,), (0,))
    assert polarization.lit_members(3, 2, "same") == ((0, 1),) * 3


# --- Lemma 3 -----------------------------------------------------------------

def test_lemma_3_two_polynomials_are_exactly_independent_on_a_uniform_key():
    out = tool.lemma3()
    assert out["rankTwoPolynomials"] == 64 and out["rankOnePolynomial"] == 32
    for s in range(1, 9):
        for m in range(1, 9):
            for h in ("other-polynomial", "bit-slice"):
                assert polarization.gcd_stage(s, m, h) == 1
                assert polarization.n_eff(s, m, h) == s * m
                assert not polarization.is_approximate(s, m, h)


def test_bit_slices_are_independent_for_any_s_and_m():
    """Low 16 bits for ECMP, high 16 for the LAG: every (spine, member) pair
    is hit equally often by construction, powers of two or not."""
    for s, m in ((4, 2), (6, 4), (3, 3), (5, 7)):
        lows = [0] * s
        highs = [0] * m
        for x in range(1 << 16):
            lows[x % s] += 1
            highs[x % m] += 1
        # The joint count of (a, b) is lows[a] * highs[b]: a product law.
        assert max(lows) - min(lows) <= 1 and max(highs) - min(highs) <= 1
    rng = random.Random(tool.MC_SEED)
    seen = {polarization.choose(rng.randbytes(13), 6, 4, "bit-slice") for _ in range(4000)}
    assert len(seen) == 24


# --- Lemma 4 -----------------------------------------------------------------

def test_lemma_4_the_next_tier():
    for r in tool.lemma4():           # asserts the enumeration for S1, S2 <= 8
        assert polarization.three_tier_fraction(r["tier1"], r["tier2"]) == float(r["fractionUsed"])
    assert polarization.three_tier_fraction(4, 4) == 0.25
    assert polarization.three_tier_fraction(4, 3) == 1.0


# --- Monte Carlo on real CRCs ------------------------------------------------

def _monte_carlo(lag_hash: str, trials: int = 500, leaves: int = 16,
                 flows: int = 16, spines: int = 4, members: int = 2) -> tuple[float, float]:
    rng = random.Random(tool.MC_SEED)
    total = 0
    used = 0
    for _ in range(trials):
        worst = 0
        for _leaf in range(leaves):
            load: dict[tuple[int, int], int] = {}
            for _flow in range(flows):
                wire = polarization.choose(rng.randbytes(13), spines, members, lag_hash)
                load[wire] = load.get(wire, 0) + 1
            worst = max(worst, max(load.values()))
            used += len(load)
        total += worst
    return total / trials, used / (trials * leaves)


@pytest.mark.parametrize("lag_hash,exact,wires", [
    ("same", 8.344, 4), ("affine-seed", 8.344, 4),
    ("other-polynomial", 5.997, 8), ("bit-slice", 5.997, 8),
])
def test_monte_carlo_on_real_crcs_is_within_a_tenth_of_exact(lag_hash, exact, wires):
    """Seed 391, 500 trials of 16 leaves, CRC-32 and CRC-32C on random
    13-byte keys. Uplink groups only, as the exact figure is."""
    mean, used = _monte_carlo(lag_hash)
    assert abs(mean - exact) < 0.1, f"{lag_hash}: Monte Carlo {mean:.3f} vs exact {exact}"
    # Sixteen flows do not always touch every reachable wire: n (1 - (1 - 1/n)^16).
    assert used == pytest.approx(wires * (1 - (1 - 1 / wires) ** 16), abs=0.05)
    assert used <= wires


def test_the_tool_and_the_backend_run_the_same_monte_carlo():
    """Same seed, same draw order, two CRC implementations: identical."""
    mc = tool.monte_carlo(trials=40, leaves=4)
    for lag_hash, row in mc["schemes"].items():
        rng = random.Random(tool.MC_SEED)
        total = 0
        for _ in range(40):
            worst = 0
            for _leaf in range(4):
                load: dict[tuple[int, int], int] = {}
                for _flow in range(16):
                    wire = polarization.choose(rng.randbytes(13), 4, 2, lag_hash)
                    load[wire] = load.get(wire, 0) + 1
                worst = max(worst, max(load.values()))
            total += worst
        assert round(total / 40, 4) == row["meanWorstWire"], lag_hash


# --- The engine ----------------------------------------------------------------

DEMAND = ELEPHANTS.model_copy(update={"demand_gbps": 6000})


def _run(cfg: FabricConfig, events=(), wl: Workload = DEMAND):
    trace, log, _ = simulate(Scenario(config=cfg, workload=wl, duration_s=60, events=list(events)))
    return trace, log


def test_one_member_is_the_model_that_was_there():
    """lag_members = 1 takes the old path whatever the hash fields say, and
    nothing about a LAG goes on the wire."""
    base, _ = _run(SN6000_STATIC)
    for h in polarization.LAG_HASHES:
        cfg = SN6000_STATIC.model_copy(update={"lag_hash": h, "spine_lag_hash": h})
        trace, _ = _run(cfg)
        assert [s.model_dump() for s in trace] == [s.model_dump() for s in base]
    wire = base[10].model_dump(by_alias=True)
    assert set(wire["ecmp"]) == {
        "flowsPerGroup", "groups", "linksPerGroup", "fairFlows", "worstLinkFlows",
        "imbalanceStatic", "imbalance", "adaptive", "pNoCollision"}
    cfg_wire = SN6000_STATIC.model_dump(by_alias=True)
    assert not {"lagMembers", "lagHash", "spineLagHash"} & set(cfg_wire)
    assert LAG_POLARIZED.model_dump(by_alias=True)["lagMembers"] == 2


def test_the_polarized_preset_uses_half_its_wires_and_the_fix_all_of_them():
    polar, _ = _run(LAG_POLARIZED)
    fixed, _ = _run(LAG_FIXED)
    e = polar[10].ecmp
    assert (e.lag_members, e.polarization_gcd, e.wires_used_fraction) == (2, 2, 0.5)
    assert (e.links_per_group, e.effective_links_per_group) == (8, 4)
    assert e.downlink_effective_links_per_group == 4
    assert e.worst_link_flows == 8.344 and e.fair_flows == 2.0
    assert e.lit_members == [[0], [1], [0], [1]] == e.downlink_lit_members
    assert e.p_no_collision == 0.0 and e.approximate is False
    f = fixed[10].ecmp
    assert (f.polarization_gcd, f.wires_used_fraction, f.effective_links_per_group) == (1, 1.0, 8)
    assert f.worst_link_flows == 5.997 and f.fair_flows == 2.0
    assert (polar[10].worst_link_pct, fixed[10].worst_link_pct) == (97.8, 70.3)
    assert polar[10].mean_link_pct == fixed[10].mean_link_pct == 23.4


def test_the_second_wire_bought_nothing():
    """The polarized LAG of two 400 Gb/s wires is, to the digit, four single
    400 Gb/s links: same flows on the worst wire, same utilisation."""
    polar, _ = _run(LAG_POLARIZED)
    single, _ = _run(SN6000_STATIC.model_copy(update={"uplink_gbps": 400}))
    assert polar[10].ecmp.worst_link_flows == single[10].ecmp.worst_link_flows == 8.344
    assert polar[10].worst_link_pct == single[10].worst_link_pct == 97.8
    assert polar[10].latency_us == single[10].latency_us
    # It did cost its optics: 64 more ports at 18 W.
    assert polar[10].optics_power_w - single[10].optics_power_w == 64 * 18
    assert polar[10].asic_power_w == single[10].asic_power_w


def test_a_seed_that_is_an_xor_changes_which_wires_are_dark_and_nothing_else():
    polar, _ = _run(LAG_POLARIZED)
    seeded, _ = _run(LAG_POLARIZED.model_copy(update={
        "lag_hash": "affine-seed", "spine_lag_hash": "affine-seed"}))
    a, b = polar[10].ecmp, seeded[10].ecmp
    assert b.lit_members == [[1], [0], [1], [0]] != a.lit_members
    assert (b.worst_link_flows, b.wires_used_fraction, b.polarization_gcd) == (8.344, 0.5, 2)
    assert seeded[10].worst_link_pct == polar[10].worst_link_pct
    sliced, _ = _run(LAG_POLARIZED.model_copy(update={
        "lag_hash": "bit-slice", "spine_lag_hash": "bit-slice"}))
    assert sliced[10].ecmp.worst_link_flows == 5.997


def test_a_spine_failure_clears_the_polarization_and_cools_the_worst_wire():
    trace, log = _run(LAG_POLARIZED, [SimEvent(at_s=20, action="kill-spine"),
                                      SimEvent(at_s=40, action="restore-spine")])
    before, down, after = trace[10], trace[30], trace[50]
    e = down.ecmp
    assert down.spines_alive == 3
    assert (e.polarization_gcd, e.wires_used_fraction) == (1, 1.0)
    assert (e.links_per_group, e.effective_links_per_group) == (6, 6)
    assert e.lit_members == [[0, 1]] * 3
    assert e.worst_link_flows == 6.841 and e.fair_flows == 2.667
    # Fewer spines, more wires in use, a cooler worst wire.
    assert (before.worst_link_pct, down.worst_link_pct, after.worst_link_pct) == (97.8, 80.2, 97.8)
    assert down.latency_us < before.latency_us
    assert after.ecmp.polarization_gcd == 2
    notes = [entry.message for entry in log]
    assert "3 spines, 2 wires each: gcd(3, 2) = 1, so the LAG hash reaches all 6 of a leaf's wires" in notes
    assert "4 spines, 2 wires each: the LAG hash reaches 4 of a leaf's 8 wires, gcd(4, 2) = 2" in notes
    # The fixed build has nothing to clear: it just loses a quarter of its wires.
    fixed, _ = _run(LAG_FIXED, [SimEvent(at_s=20, action="kill-spine")])
    assert fixed[30].worst_link_pct == 80.2 > fixed[10].worst_link_pct


def test_the_leaf_and_the_spine_are_priced_separately():
    """Leaf polarized and spine not: half the groups on 4 wires, half on 8."""
    up_only, _ = _run(LAG_FIXED.model_copy(update={"lag_hash": "same"}))
    down_only, _ = _run(LAG_FIXED.model_copy(update={"spine_lag_hash": "same"}))
    e, f = up_only[10].ecmp, down_only[10].ecmp
    assert (e.polarization_gcd, e.downlink_polarization_gcd) == (2, 1)
    assert (f.polarization_gcd, f.downlink_polarization_gcd) == (1, 2)
    assert e.worst_link_flows == f.worst_link_flows == 7.845
    assert 5.997 < 7.845 < 8.344
    assert e.lit_members != e.downlink_lit_members


def test_adaptive_routing_does_not_see_the_hash():
    trace, _ = _run(LAG_POLARIZED, [SimEvent(at_s=30, action="toggle-adaptive")])
    static, adaptive = trace[10].ecmp, trace[40].ecmp
    assert adaptive.adaptive and adaptive.polarization_gcd == 2
    assert adaptive.wires_used_fraction == 1.0 and adaptive.lit_members == [[0, 1]] * 4
    # DCI-048's bound over all eight wires: S m / (F k) = 8 / (16 x 8).
    assert adaptive.imbalance == pytest.approx(8 / (16 * 8))
    assert adaptive.imbalance_static == static.imbalance_static == pytest.approx(8.344 / 2 - 1, abs=1e-3)
    assert trace[40].worst_link_pct == pytest.approx(23.4 * 1.0625, abs=0.1)
    assert trace[40].worst_link_pct < trace[10].worst_link_pct / 3


def test_lit_wires_are_drawn_at_their_own_load():
    """A polarized link's drawn load is its lit wires': at least d times the
    mean over every wire, never above the worst."""
    polar, _ = _run(LAG_POLARIZED)
    fixed, _ = _run(LAG_FIXED)
    s = polar[10]
    live = [v for v in s.link_load.values() if v > 0]
    assert min(live) >= 2 * s.mean_link_pct - 0.1
    assert max(live) == s.link_load["l0-s0"] == s.worst_link_pct
    assert min(fixed[10].link_load.values()) == fixed[10].mean_link_pct


def test_every_shape_and_hash_runs_and_orders_as_the_lemmas_say():
    wl = Workload(demand_gbps=2000, pattern="elephant")
    for s in range(1, 9):
        for m in (2, 3, 4, 6, 8):
            worst = {}
            for h in polarization.LAG_HASHES:
                cfg = SN6000_STATIC.model_copy(update={
                    "spines": s, "leaves": 2, "lag_members": m,
                    "lag_hash": h, "spine_lag_hash": h})
                trace, _, _ = simulate(Scenario(config=cfg, workload=wl, duration_s=10))
                e = trace[5].ecmp
                assert e.links_per_group == s * m
                assert e.effective_links_per_group * e.polarization_gcd == s * m
                worst[h] = e.worst_link_flows
            assert worst["other-polynomial"] == worst["bit-slice"]
            assert worst["other-polynomial"] <= worst["affine-seed"] <= worst["same"]
            if math.gcd(s, m) == 1:
                assert len(set(worst.values())) == 1
            elif s * m // math.gcd(s, m) < 16:
                assert worst["same"] > worst["other-polynomial"]


# --- Presets, validation, prose ------------------------------------------------

def test_the_presets_and_the_guided_scenario():
    by_id = {p.id: p for p in CONFIG_PRESETS}
    assert by_id["lag-polarized"].config == LAG_POLARIZED
    assert by_id["lag-polarized"].compare_preset_id == "lag-fixed"
    assert by_id["lag-fixed"].config == LAG_FIXED
    assert LAG_FIXED.lag_hash == "other-polynomial" == LAG_FIXED.spine_lag_hash
    g = next(g for g in GUIDED_SCENARIOS if g.id == "lag-polarized")
    assert g.question == (
        "You doubled each spine link into a 2-member LAG. Why did the hottest wire not cool?")
    trace, _, _ = simulate(g.scenario)
    readings = [(trace[t].worst_link_pct, trace[t].mean_link_pct,
                 trace[t].ecmp.worst_link_flows) for t in (100, 300, 500)]
    assert readings == [(97.8, 23.4, 8.344), (80.2, 31.2, 6.841), (97.8, 23.4, 8.344)]
    # The numbers the narration quotes at level 3.
    text = g.narration[0]
    for quoted in ("8.34 flows", "fair 2.00", "98%", "23%", "6.84", "80%", "6.00 flows, 70%",
                   "1 ÷ gcd(4, 2)"):
        assert quoted in text, quoted
    assert any(e.id == "polarization" for e in EXPLAINS)


def test_the_validation_rule_says_how_many_wires_the_hash_reaches():
    def rule(cfg):
        found = [v for v in validate(Scenario(config=cfg, workload=DEMAND)) if v.rule_id == "lag"]
        return found[0] if found else None

    assert rule(SN6000_STATIC) is None
    polar = rule(LAG_POLARIZED)
    assert polar.level == "warning"
    assert "4 of 8 going up and 4 of 8 coming down" in polar.message
    assert "Each spine link is 2 wires of 400 Gb/s." in polar.message
    fixed = rule(LAG_FIXED)
    assert fixed.level == "ok" and "all 8 wires" in fixed.message
    odd = rule(LAG_POLARIZED.model_copy(update={
        "spines": 6, "lag_members": 6, "lag_hash": "affine-seed", "spine_lag_hash": "affine-seed"}))
    assert "odd factor" in odd.message and "18 of 36" in odd.message
    adaptive = rule(LAG_POLARIZED.model_copy(update={"adaptive_routing": True}))
    assert adaptive.level == "ok" and "adaptive routing" in adaptive.message
    # The elephants rule quotes the worst wire against the fair share over all wires.
    msgs = {v.rule_id: v.message for v in validate(Scenario(config=LAG_POLARIZED, workload=DEMAND))}
    assert "~417% of fair share" in msgs["elephants"]
