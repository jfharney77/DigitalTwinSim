"""The engine's invariants on fleets nobody chose: 200 fleets from a seeded
generator, each packed on every processor and supply. No ``random`` state is
shared with the engine, which has none."""

from __future__ import annotations

import random

from app.anatomy import ANATOMY
from app.engine import simulate
from app.models import Fleet, WorkloadGroup
from app.presets import DEFAULT_SCENARIO, POWER, PROCESSORS
from twinkit.testing import TraceProfile, assert_trace_invariants

PROFILE = TraceProfile(
    phases=["fleet", "pack", "packed", "fault", "outcome"], anatomy=ANATOMY
)


def _fleet(rng: random.Random) -> Fleet:
    groups = [
        WorkloadGroup(
            kind=f"g{i}", label=f"g{i}", count=rng.randint(1, 6),
            vcpus=rng.choice([1, 2, 4, 8, 16, 32, 64, 96, 160]),
            memory_gb=rng.choice([4, 16, 64, 128, 256, 512, 1024, 2048, 8192]),
            accelerators=rng.choice([0, 0, 0, 1, 2, 3, 4]),
            watts=rng.choice([0, 15, 40, 90, 380, 760, 1400, 2000]),
        )
        for i in range(rng.randint(1, 4))
    ]
    return Fleet(id="random", name="random", summary="random", groups=groups)


def test_two_hundred_random_fleets_keep_every_invariant():
    rng = random.Random(570)
    runs = unplaceable = opened = 0
    for _ in range(200):
        fleet = _fleet(rng)
        processor = rng.choice(list(PROCESSORS.values()))
        power = rng.choice(list(POWER.values()))
        scenario = DEFAULT_SCENARIO.model_copy(update={
            "id": "random", "fleet": fleet, "processor": processor, "power": power,
            "overcommit_percent": rng.choice([100, 100, 150, 400]),
        })
        trace = simulate(scenario)
        assert_trace_invariants(trace, PROFILE)
        assert [s.model_dump() for s in trace] == [s.model_dump() for s in simulate(scenario)]
        count = 0
        for state in trace:
            assert state.servers_over_limit == 0
            for s in state.servers:
                assert s.used_cores <= s.core_limit
                assert s.used_memory_gb <= s.memory_limit_gb
                assert s.used_accelerators <= s.accelerator_limit
                assert s.used_watts <= s.watt_limit
            assert state.used_cores + state.stranded_cores + state.open_cores == state.bought_cores
            assert (
                state.used_memory_gb + state.stranded_memory_gb + state.open_memory_gb
                == state.bought_memory_gb
            )
            assert state.server_count >= count
            assert (state.server_count > count) == (state.opened_by is not None)
            count = state.server_count
            assert (
                state.workloads_placed + state.workloads_unplaceable + state.workloads_remaining
                == state.workloads_total
            )
        last = trace[-1]
        assert sum(s.workloads for s in last.servers) == last.workloads_placed
        assert all(s.workloads > 0 for s in last.servers), "a server was opened and left empty"
        if power.redundant:
            assert last.workloads_offline == 0
        else:
            assert last.workloads_offline == last.workloads_placed
        runs += 1
        unplaceable += last.workloads_unplaceable > 0
        opened += last.server_count > 1
    # The generator reaches the cases worth reaching.
    assert runs == 200 and unplaceable >= 20 and opened >= 50
