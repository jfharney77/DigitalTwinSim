"""One token's time as segments (DCI-266): the strip and the counter agree."""

import pytest
from app import engine
from app.engine import (
    BIG_READ_GB,
    CROSSINGS_PER_TOKEN,
    PAIR_TPS,
    SINGLE_TPS,
    SMALL_READ_GB,
    seconds_per_token,
    simulate,
    token_segments,
    token_turns,
)
from app.main import get_pair


def test_the_pair_takes_turns_and_the_segments_are_the_token():
    segments = token_segments(BIG_READ_GB, CROSSINGS_PER_TOKEN)
    assert [s.who for s in segments] == ["a", "cable", "b", "cable"]
    assert [round(s.ms, 2) for s in segments] == [36.63, 0.50, 36.63, 0.50]
    total = sum(s.ms for s in segments)
    assert total == pytest.approx(74.26, abs=0.005)
    assert total / 1e3 == pytest.approx(seconds_per_token(BIG_READ_GB, CROSSINGS_PER_TOKEN))
    assert 1 - segments[0].ms / total == pytest.approx(0.507, abs=0.0005)


def test_the_strip_reads_the_rate_the_counter_reads():
    turns = token_turns()
    by_phase = {s.phase: s.tokens_per_second for s in simulate()}
    assert turns.pair.tokens_per_second == by_phase["decode"] == by_phase["steady"] == PAIR_TPS == 13.5
    assert turns.single.tokens_per_second == by_phase["single"] == SINGLE_TPS == 54.6
    assert turns.pair.token_ms / turns.single.token_ms == pytest.approx(
        sum(BIG_READ_GB) / sum(SMALL_READ_GB), rel=0.02
    ), "four times the token time because it reads four times the bytes"


@pytest.mark.parametrize("name,value", [("CROSSING_OVERHEAD_S", 0.005), ("ACHIEVED_FRACTION", 0.3)])
def test_changing_a_constant_moves_the_strip_and_the_rate_together(monkeypatch, name, value):
    before = token_turns().pair
    monkeypatch.setattr(engine, name, value)
    after = token_turns().pair
    assert after.token_ms > before.token_ms
    assert after.tokens_per_second < before.tokens_per_second
    assert after.tokens_per_second == round(1e3 / sum(s.ms for s in after.segments), 1)


def test_shapes_the_segments_cannot_describe_are_refused():
    for reads, crossings in (([1.0] * 3, 0), ([1.0, 1.0], 1), ([], 0)):
        with pytest.raises(ValueError):
            token_segments(reads, crossings)


def test_the_segments_travel_beside_the_trace_only():
    body = get_pair(level=3, scenario="").model_dump(by_alias=True)
    assert set(body["tokenSegments"]) == {"single", "pair", "unitMemoryGb", "reserveGbPerUnit"}
    assert "readGbPerUnit" in body["tokenSegments"]["pair"]
    assert not any("tokenSegments" in step for step in body["trace"])
