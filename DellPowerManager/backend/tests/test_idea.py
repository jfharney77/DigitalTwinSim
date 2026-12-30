"""Power Manager's one idea: promise each server less, and more of them fit behind the same fuse."""

from app.engine import ACT_PHASE, RACKS, WHAT_IF, promise, refused, simulate, split
from app.facts import BY_LABEL, BY_LIMIT, FIRST_W, FUSE_W, LABEL_W


def _rows():
    return {s.label: [r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE}


def test_the_fuse_is_the_total_on_every_step():
    assert list(_rows().values()) == [[6500, 5200, 300], [10000, 2000, 0], [11000, 1000, 0], [10500, 0, 1500], [12000, 0, 0]]
    assert all(s.ledger.total == FUSE_W for s in simulate() if s.ledger)


def test_thirteen_by_the_label_and_twenty_by_the_limit():
    assert (BY_LABEL, BY_LIMIT) == (13, 20)
    assert (BY_LABEL + 1) * LABEL_W > FUSE_W and (BY_LIMIT + 1) * FIRST_W > FUSE_W


def test_no_server_draws_more_than_it_was_promised_and_no_rack_promises_more_than_the_fuse():
    for rack in RACKS.values():
        assert all(s.draws <= s.promised <= LABEL_W for s in rack)
        assert sum(s.promised for s in rack) <= FUSE_W


def test_adding_a_rule_never_gives_a_server_more():
    limits = (None, 450, 500, 600, 750, 900)
    for a in limits:
        for b in limits:
            assert promise(a, b) <= min(promise(a), promise(b))
    assert promise(600, 750) == 600


def test_the_kinder_rule_gives_the_busy_ten_nothing_until_the_old_one_goes():
    before, both, after = (RACKS[k][0].draws for k in ("The last day of the month", "A kinder rule that changes nothing", "The old rule goes"))
    assert before == both == 600 and after == 750


def test_the_last_day_of_the_month_goes_short_by_3000_watts():
    assert refused(RACKS["The last day of the month"]) == 3000
    assert split(RACKS["Held to 600 W, and seven more fit"])[0] == 10_000


def test_the_reader_is_warned_whenever_more_is_promised_than_the_fuse_carries():
    for cell in WHAT_IF.cells:
        count, first, second = (k.options[int(i)] for k, i in zip(WHAT_IF.knobs, cell.key.split("-")))
        limit = promise(*(None if r == "none" else int(r.split()[0]) for r in (first, second)))
        assert (int(count) * limit <= FUSE_W) == (cell.tone == "good"), cell.key
