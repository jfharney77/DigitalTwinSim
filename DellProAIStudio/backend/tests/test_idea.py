"""The Studio's one idea: one name brings a different file to each maker's chips, where there is one."""

from itertools import combinations

from app.engine import ACT_PHASE, BOARDS, WHAT_IF, count, fits, simulate
from app.facts import AMD, FLEET, INTEL, LAPTOPS, MAKERS, QUALCOMM, SHELF


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_three_figures_add_to_1000_on_every_step():
    assert [[r.value for r in s.ledger.rows] for s in _act().values()] == [
        [500, 400, 100], [900, 0, 100], [700, 200, 100], [900, 0, 100], [700, 200, 100]]
    assert LAPTOPS == 1000


def test_a_program_never_reaches_more_laptops_than_its_rarest_model():
    for n in (1, 2, 3):
        for models in combinations(SHELF, n):
            assert count(fits(models), FLEET)[0] <= min(count(fits([m]), FLEET)[0] for m in models)


def test_a_file_for_one_maker_never_counts_on_anothers_chip():
    one = _act()["One file for everybody"]
    tones = {k.region_id: k.tone for k in one.looks}
    assert tones["intel-laptops"] == "good" and tones["amd-laptops"] == tones["qualcomm-laptops"] == "warn"
    assert count({INTEL}, FLEET)[0] == FLEET[INTEL]


def test_the_shelf_is_dells_list_for_version_1_1():
    assert SHELF["Phi-3.5"] == SHELF["Nomic"] == set(MAKERS)
    assert SHELF["Whisper"] == SHELF["Clip"] == {INTEL, QUALCOMM} and SHELF["Phi-4-mini"] == {INTEL, AMD}


def test_the_empty_place_is_drawn_empty_whenever_the_shelf_is_shown():
    for s in simulate():
        said = {k.region_id: k.text for k in s.looks}
        assert said["amd-dictation"] == "empty"
        for m in MAKERS:
            for b, model in BOARDS.items():
                assert (said.get(f"{m}-{b}") == "empty") == (m not in SHELF[model])


def test_with_equal_laptops_one_file_reaches_as_many_as_the_name():
    said = {c.key: c.ledger.rows[0].value for c in WHAT_IF.cells}
    assert said["0-3-0"] == said["0-3-1"] == 1000 and said["0-0-0"] < said["0-0-1"]
