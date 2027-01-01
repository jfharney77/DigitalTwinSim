"""Dell Enterprise Hub's one idea: an answer that comes too late doesn't count."""

from app.engine import ACT_PHASE, LIMITS, WHAT_IF, answer_seconds, serve, simulate, tried
from app.facts import MACHINE, PEOPLE, TRIED


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_step_accounts_for_the_whole_crowd():
    assert [_rows(label) for label in _act()] == [[0, 512, 0], [256, 0, 256], [512, 0, 0], [128, 0, 384], [512, 0, 0]]
    assert PEOPLE == 512 and PEOPLE % 4 == 0


def test_the_numbers_are_the_ones_in_the_table():
    assert MACHINE == "H100" and LIMITS == {"balanced": 256, "many": 1024, "long": 128}


def test_a_late_answer_never_raises_the_second_counter():
    for s in _act().values():
        reads = {k.region_id: k.text for k in s.looks}
        in_time, late, _ = (int(r.value) for r in s.ledger.rows)
        assert reads["in-time"] == str(in_time) and reads["all-answers"] == str(in_time + late)
    assert answer_seconds(0) == 10 and answer_seconds(1) == 40


def test_letting_in_more_than_the_setting_is_good_for_never_helps():
    for limit in LIMITS.values():
        best = serve(PEOPLE, limit, limit)[0]
        for gate in range(1, PEOPLE + 1):
            in_time = serve(PEOPLE, gate, limit)[0]
            assert in_time == (gate if gate <= limit else 0) <= best


def test_a_pair_that_nobody_has_tried_has_no_number():
    assert tried("MI300X", "balanced") is None and tried("GB10", "many") is None and tried("H100", "own") is None
    assert tried("L40s", "long") == TRIED["L40s"]["long"] == 64


def test_long_texts_take_four_servers_where_short_questions_take_one():
    assert serve(PEOPLE, LIMITS["many"], LIMITS["many"], 1)[0] == PEOPLE
    assert serve(PEOPLE, LIMITS["long"], LIMITS["long"], 3)[2] == 128 and serve(PEOPLE, LIMITS["long"], LIMITS["long"], 4)[0] == PEOPLE


def test_the_reader_can_find_the_notch_at_which_the_counter_falls():
    cells = {c.key: c.ledger.rows[0].value for c in WHAT_IF.cells}
    assert [cells[f"0-0-{g}"] for g in range(5)] == [64, 128, 256, 0, 0]
