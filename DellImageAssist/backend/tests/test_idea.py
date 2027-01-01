"""Image Assist's one idea: an image without drivers fits every model, once somebody adds them."""

from app.engine import ACT_PHASE, WHAT_IF, deliver, rebuilds, simulate
from app.facts import CHANGES_A_YEAR, MODELS, PCS, PCS_PER_MODEL


def _rows(label):
    return [r.value for s in simulate() if s.label == label for r in s.ledger.rows]


def test_every_pc_of_the_year_is_counted_on_every_step():
    assert all(s.ledger.total == PCS == 1000 for s in simulate() if s.phase == ACT_PHASE)


def test_a_fixed_image_never_makes_another_model_ready():
    for n in range(MODELS + 1):
        assert deliver(MODELS, n, False, 0) == (n * PCS_PER_MODEL, 0, (MODELS - n) * PCS_PER_MODEL)
    assert _rows("One model is replaced") == [950, 0, 50]


def test_an_image_without_drivers_makes_a_pc_ready_only_if_somebody_adds_them():
    assert deliver(MODELS, 0, True, PCS) == (0, PCS, 0)
    assert _rows("One image with the drivers left out") == [1000, 0, 0]
    assert _rows("An order without the option") == [900, 100, 0]
    assert _rows("IT adds the drivers itself") == [1000, 0, 0]


def test_rebuilds_are_images_times_changes():
    assert rebuilds(MODELS) == 240 and rebuilds(1) == CHANGES_A_YEAR == 12
    assert [s.readouts[1].value for s in simulate() if s.phase == ACT_PHASE] == ["240", "240", "12", "12", "12"]


def test_with_one_model_the_old_way_is_no_more_work():
    assert all("just as many" in c.headline for c in WHAT_IF.cells if c.key.startswith("0-0-"))
