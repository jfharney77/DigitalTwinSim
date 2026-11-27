"""Full-trace invariants for the Pro Max with GB10 pair engine: assert over
the whole simulate() trace, no HTTP layer."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    ACTIVATION_KB,
    ADAPTER_WATTS,
    BIG_GB,
    BIG_READ_GB,
    CROSSINGS_PER_TOKEN,
    MEMORY_BW_GBPS,
    NVME_GBYTES_PER_S,
    PORT_GBPS,
    RESERVE_GB_PER_UNIT,
    SMALL_GB,
    SMALL_READ_GB,
    UNIT_MEMORY_GB,
    fits,
    seconds_per_token,
    simulate,
    token_rate,
    weights_gb,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "power", "boot", "fits", "single", "refused",
    "cable", "linktrain", "split", "prefill", "decode", "steady",
]
PAIR_GENERATION = {"prefill", "decode", "steady"}
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}


def _first(phase: str) -> int:
    return next(i for i, s in enumerate(simulate()) if s.phase == phase)


def _kinds(state) -> set[str]:
    return {KIND[r] for r in state.active_regions}


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle — and deterministic."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the one idea -----------------------------------------------------------


def test_there_is_never_a_switch_between_the_units():
    """The hero counter, on every step."""
    for s in simulate():
        assert s.switches_between_units == 0, f"step {s.step} ({s.phase})"


def test_the_switch_count_is_what_the_drawing_says():
    """Computed, not asserted in a vacuum: walk the drawn path from one
    unit's adapter to the other's. Everything strictly between the two NICs
    is the cable, so the number of non-cable devices on the path — which is
    what a switch would be — equals the counter on every linked step."""
    nics = sorted((r for r in ANATOMY.regions if r.kind == "nic"), key=lambda r: r.x)
    left, right = nics
    between = [
        r for r in ANATOMY.regions
        if r.x >= left.x + left.w and r.x + r.w <= right.x
    ]
    devices_on_path = [r for r in between if r.kind != "cable"]
    assert [r.kind for r in between] == ["cable"]
    for s in simulate():
        if s.link_up:
            assert s.switches_between_units == len(devices_on_path) == 0


def test_the_pool_doubles_exactly_when_the_link_comes_up():
    """128 GB per booted unit, but the second unit's 128 counts only with
    the link up: the pool is 0, then 128, then 256, and the 128 → 256 step
    is the linktrain step and no other."""
    trace = simulate()
    for s in trace:
        booted = s.address_spaces
        expected = UNIT_MEMORY_GB * (2 if (s.link_up and booted == 2) else min(booted, 1))
        assert s.memory_pool_gb == expected, s.step
    jumps = [
        b.phase for a, b in zip(trace, trace[1:])
        if (a.memory_pool_gb, b.memory_pool_gb) == (UNIT_MEMORY_GB, 2 * UNIT_MEMORY_GB)
    ]
    assert jumps == ["linktrain"]
    cabled = trace[_first("cable")]
    assert cabled.units_powered == 2 and not cabled.link_up
    assert cabled.memory_pool_gb == UNIT_MEMORY_GB, "an untrained cable pools nothing"
    assert not trace[_first("linktrain") - 1].link_up and trace[_first("linktrain")].link_up


def test_two_boxes_are_two_address_spaces_and_stay_two():
    """The honest half, and the contrast with the GB300 twin: the pool
    doubles, the address spaces do not merge. One per booted unit, never
    fewer after the second unit boots — including while the pool reads 256."""
    trace = simulate()
    spaces = [s.address_spaces for s in trace]
    assert spaces == sorted(spaces), "address spaces never merge"
    assert max(spaces) == 2
    for s in trace:
        if s.memory_pool_gb == 2 * UNIT_MEMORY_GB:
            assert s.address_spaces == 2, s.step
        assert s.memory_pool_gb <= UNIT_MEMORY_GB * max(s.address_spaces, 0)


# --- fit: computed against 128 GB -------------------------------------------


def test_the_small_model_fits_one_unit_and_the_large_one_does_not():
    assert fits(SMALL_GB, 1)
    assert not fits(BIG_GB, 1), "the refusal must be real"
    assert fits(BIG_GB, 2), "and the pair must actually hold it"
    assert BIG_GB > UNIT_MEMORY_GB, "too big even with no reserve at all"


def test_the_refusal_step_is_the_fit_check_failing():
    """The refused step asks for the large model, flags the refusal, and has
    loaded nothing and read nothing new; the flag is the fit function's
    answer, and it appears on that step only."""
    trace = simulate()
    i = _first("refused")
    s = trace[i]
    assert s.requested_model_gb == BIG_GB
    assert s.load_refused is (not fits(s.requested_model_gb, 1)) is True
    assert s.weights_first_gb + s.weights_second_gb == 0
    assert s.storage_read_gb == trace[i - 1].storage_read_gb
    assert s.tokens_per_second == 0
    assert [t.phase for t in trace if t.load_refused] == ["refused"]


def test_resident_weights_always_fit_the_unit_they_are_in():
    for s in simulate():
        for share in (s.weights_first_gb, s.weights_second_gb):
            assert share + RESERVE_GB_PER_UNIT <= UNIT_MEMORY_GB or share == 0, s.step
        if s.weights_second_gb:
            assert s.link_up, "nothing lives in the second unit without the link"


def test_the_large_model_is_resident_across_both_units_from_the_split():
    trace = simulate()
    split = _first("split")
    for i, s in enumerate(trace):
        total = s.weights_first_gb + s.weights_second_gb
        if i >= split:
            assert total == BIG_GB > UNIT_MEMORY_GB, s.step
            assert s.weights_first_gb > 0 and s.weights_second_gb > 0
            assert (s.weights_first_gb, s.weights_second_gb) == (
                trace[split].weights_first_gb, trace[split].weights_second_gb,
            ), "the split never changes"
        else:
            assert s.weights_second_gb == 0, s.step


def test_dells_parameter_claims_depend_on_the_precision():
    """200B on one unit and 400B on two are Dell's claims. The arithmetic
    shows what they assume: they fit at 4 bits per weight and not at 8."""
    assert fits(weights_gb(200, 4), 1) and not fits(weights_gb(200, 8), 1)
    assert fits(weights_gb(400, 4), 2) and not fits(weights_gb(400, 8), 2)
    assert not fits(weights_gb(400, 4), 1), "400B needs the second unit"


# --- the honest cost, computed ----------------------------------------------


def test_token_rates_are_the_arithmetic_for_their_placement():
    trace = simulate()
    assert trace[_first("single")].tokens_per_second == token_rate(SMALL_READ_GB, 0)
    assert trace[_first("decode")].tokens_per_second == token_rate(
        BIG_READ_GB, CROSSINGS_PER_TOKEN
    )


def test_the_pair_is_slower_per_token_than_the_model_that_fits():
    """The pair runs a model one box cannot — and slower per token than the
    model that fitted in one box."""
    trace = simulate()
    single = trace[_first("single")].tokens_per_second
    pair = trace[_first("decode")].tokens_per_second
    assert 0 < pair < single
    assert trace[_first("refused")].tokens_per_second == 0, "one box: not at all"


def test_a_second_box_does_not_speed_up_one_stream():
    """The halves run in turn. The same model in one hypothetical pool
    (no crossings) is at least as fast as the pair, and splitting the model
    that already fits makes it slower: pairing buys capacity, not speed."""
    paired = seconds_per_token(BIG_READ_GB, CROSSINGS_PER_TOKEN)
    one_pool = seconds_per_token([sum(BIG_READ_GB)], 0)
    assert paired > one_pool
    assert paired > max(seconds_per_token([gb], 0) for gb in BIG_READ_GB) * 1.9, (
        "sequential: the token waits for both halves, not the slower one"
    )
    half = [SMALL_READ_GB[0] / 2] * 2
    assert seconds_per_token(half, CROSSINGS_PER_TOKEN) > seconds_per_token(SMALL_READ_GB, 0)


def test_every_token_crosses_the_cable_but_the_cable_is_not_the_bottleneck():
    """Computed from bytes crossing and the link rate. Per token the cable
    carries kilobytes; at the trace's token rate that is a vanishing share
    of 200 Gb/s, and the crossings are a small share of each token's time.
    Memory bandwidth sets the pace."""
    trace = simulate()
    d = trace[_first("decode")]
    assert d.cable_kb_per_token == ACTIVATION_KB * CROSSINGS_PER_TOKEN > 0
    per_token = seconds_per_token(BIG_READ_GB, CROSSINGS_PER_TOKEN)
    wire_gbps = d.cable_kb_per_token * 1e3 * 8 / per_token / 1e9
    assert abs(d.cable_gbps - wire_gbps) < 1e-4
    assert wire_gbps / PORT_GBPS < 1e-4, "the link is nearly idle in decode"
    memory_time = sum(BIG_READ_GB) / (MEMORY_BW_GBPS * 0.6)
    crossing_time = per_token - memory_time
    assert 0 < crossing_time < 0.05 * per_token
    # Bytes read from memory per token dwarf the bytes sent across.
    assert sum(BIG_READ_GB) * 1e6 > 1e4 * d.cable_kb_per_token


def test_the_cable_carries_per_token_traffic_only_when_the_model_is_split():
    for s in simulate():
        split_and_running = s.phase in PAIR_GENERATION
        assert (s.cable_kb_per_token > 0) == split_and_running, s.step
        if s.cable_gbps > 0:
            assert s.link_up and s.cable_gbps <= PORT_GBPS, s.step
        if s.phase == "single":
            assert s.cable_gbps == 0 and "cable" not in s.active_regions


def test_half_the_model_crosses_the_cable_exactly_once():
    """The second unit's share is carried at the split and never again."""
    trace = simulate()
    split = _first("split")
    for i, s in enumerate(trace):
        expected = trace[split].weights_second_gb if i >= split else 0
        assert s.cable_transferred_gb == expected, s.step
    assert trace[split].cable_gbps == min(NVME_GBYTES_PER_S * 8, PORT_GBPS), (
        "the split is bound by the drive, not the port"
    )
    assert trace[split].cable_gbps < PORT_GBPS


def test_splitting_the_model_is_the_longest_stage():
    """The honest cost of becoming one node: before a token flows, half the
    model has to move to the other box. Unique maximum cycle cost."""
    trace = simulate()
    top = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == top]
    assert len(longest) == 1 and longest[0].phase == "split"
    assert {"cable", "storage", "nic"} <= _kinds(longest[0])


def test_storage_is_read_once_per_model():
    trace = simulate()
    reads = [s.storage_read_gb for s in trace]
    assert reads == sorted(reads)
    assert trace[_first("fits")].storage_read_gb == SMALL_GB
    assert trace[-1].storage_read_gb == SMALL_GB + BIG_GB
    assert trace[_first("split")].storage_read_gb == trace[-1].storage_read_gb


def test_tokens_flow_exactly_when_a_model_is_resident_and_decoding():
    for s in simulate():
        assert (s.tokens_per_second > 0) == (s.phase in {"single", "decode", "steady"}), s.step
    trace = simulate()
    assert trace[-1].tokens_per_second == trace[_first("decode")].tokens_per_second


# --- what lights ------------------------------------------------------------


def test_the_second_unit_is_dark_until_it_is_cabled():
    trace = simulate()
    for s in trace[: _first("cable")]:
        assert not any(r.endswith("-b") for r in s.active_regions), s.step
        assert "cable" not in s.active_regions and s.units_powered <= 1


def test_the_cable_lights_only_with_the_link_up():
    for s in simulate():
        if "cable" in s.active_regions:
            assert s.link_up, s.step
            assert {"nic-a", "nic-b"} <= set(s.active_regions), s.step
        if s.link_up:
            assert "cable" in s.active_regions, s.step


def test_both_units_work_as_twins_while_the_pair_generates():
    """Every lit region of the first unit lights its twin in the second."""
    for s in simulate():
        if s.phase in PAIR_GENERATION:
            lit = set(s.active_regions)
            for r in lit:
                if r.endswith("-a"):
                    assert r[:-2] + "-b" in lit, (s.step, r)
            assert {"gpu", "memory", "nic", "cable"} <= _kinds(s)
            assert "storage" not in _kinds(s), "the drives are quiet once loaded"


def test_power_stays_under_the_adapters():
    trace = simulate()
    assert trace[0].power_watts == 0
    for s in trace:
        assert s.power_watts <= ADAPTER_WATTS * s.units_powered, s.step
    watts = [s.power_watts for s in trace]
    assert trace[watts.index(max(watts))].phase == "prefill"


def test_camel_case_wire_keys():
    """The names frontend/src/types.ts declares, checked by hand once."""
    data = simulate()[10].model_dump(by_alias=True)
    for key in (
        "switchesBetweenUnits", "memoryPoolGb", "addressSpaces", "unitsPowered",
        "linkUp", "requestedModelGb", "loadRefused", "weightsFirstGb",
        "weightsSecondGb", "storageReadGb", "cableTransferredGb",
        "cableKbPerToken", "cableGbps", "tokensPerSecond", "powerWatts",
    ):
        assert key in data, key
