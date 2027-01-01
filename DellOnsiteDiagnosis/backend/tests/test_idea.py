"""Onsite Diagnosis' one idea: the same figures everywhere, and the place decides whether they are good."""

from app.engine import ACT_PHASE, by_phone, own_hours, simulate, with_service
from app.facts import FAULTS, HOURS, NEED_A_PART


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_ten_faults_on_every_step():
    assert all(s.ledger.total == FAULTS == 10 for s in _act().values())
    assert all(sum(by_phone(w, p)) == sum(with_service(p)) == FAULTS and min(by_phone(w, p)) >= 0 for w in HOURS for p in range(FAULTS + 1))


def test_with_the_service_every_fault_that_needs_a_part_takes_two_visits():
    assert all(with_service(p) == (FAULTS - p, p, 0) for p in range(FAULTS + 1))
    assert _rows("The branch buys the service")[1] == NEED_A_PART


def test_the_service_gives_both_places_the_same_and_the_telephone_does_not():
    assert _rows("Head office buys the service") == _rows("The branch buys the service") == [3, 7, 0]
    assert _rows("Head office, with an expert on the telephone") == [9, 1, 0]
    assert _rows("A branch, with a shop assistant on the telephone") == [5, 3, 2]


def test_own_hours_with_the_service_do_not_depend_on_who_is_there():
    assert own_hours("expert", "service") == own_hours("assistant", "service") == 2.5
    assert (own_hours("expert", "phone"), own_hours("assistant", "phone")) == (20, 40)


def test_the_first_visit_never_has_a_part_and_the_catalog_says_when_parts_cost_money():
    from app.catalog import CATALOG
    for s in _act().values():
        assert next((k.text for k in s.looks if k.region_id == "first-visit"), "no part yet") in ("no part yet", "4 refused")
    without = next(o for c in CATALOG for o in c.options if o.id == "without-onsite")
    assert "isn't free" in without.details


def test_calling_for_everything_leaves_faults_open():
    assert _rows("The branch calls for every trifle") == [3, 3, 4]
