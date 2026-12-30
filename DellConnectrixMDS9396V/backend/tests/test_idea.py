"""The MDS-9396V's one idea: the border between two networks is a number on each port."""

from app.engine import ACT_PHASE, FRONT, WHAT_IF, find, one_network, retype, simulate
from app.facts import GROWTH, PORTS, PRODUCTION, TEST


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _feel(label):
    return next(int(r.value) for r in _act()[label].readouts if r.label == "ports that can feel it")


def test_every_port_is_in_exactly_one_network_on_every_step():
    assert all(s.ledger.total == PORTS for s in _act().values())
    assert (FRONT.count("P"), FRONT.count("T"), FRONT.count("K")) == (PRODUCTION, TEST, 16)


def test_the_specs_numbers():
    want = {"One network for all, and a bad night": ([80, 0, 16], 80), "The box is divided, and the night repeats": ([60, 20, 16], 20),
            "Production grows by typing": ([68, 20, 8], 0), "One wrong number": ([69, 19, 8], 1), "The whole box stops": ([68, 20, 8], 88)}
    assert {k: (_rows(k), _feel(k)) for k in _act()} == want


def test_a_move_changes_numbers_and_no_cable():
    moved = retype(FRONT, find(FRONT, "K", GROWTH), "P")
    changed = [i for i in range(PORTS) if moved[i] != FRONT[i]]
    assert len(changed) == GROWTH and all(FRONT[i] == "K" for i in changed)
    assert all(next(r.value for r in s.readouts if r.label == "cables moved") == "0" for s in _act().values())


def test_trouble_stays_in_its_network_unless_the_box_itself_fails():
    night = _act()["The box is divided, and the night repeats"]
    said = {k.region_id: k.text for k in night.looks}
    assert said["production-trouble"] == "none" and said["test-trouble"] == "20 ports"
    box = {k.region_id: k.text for k in _act()["The whole box stops"].looks}
    assert box["production-trouble"] == "68 ports" and box["test-trouble"] == "20 ports"


def test_the_departments_do_not_follow_the_rows():
    rows = [FRONT[i:i + 24] for i in range(0, PORTS, 24)]
    assert all("P" in r and "T" in r for r in rows)
    assert one_network(FRONT).count("P") == 80


def test_two_boxes_of_48_run_short_past_48():
    boxes = {c.key: c for c in WHAT_IF.cells if c.key.endswith("-2")}
    assert "12 ports short" in boxes["2-2-2"].headline and "28 stand free" in boxes["2-2-2"].headline
    assert all(("short" in c.headline) == (int(k[0]) >= 2) for k, c in boxes.items())
