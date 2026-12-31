"""The list of announced-product claims: well formed, and it says when one is due."""

import datetime

from scripts import status_watch as sw


def test_every_entry_has_real_dates():
    for e in sw.load():
        due = datetime.date.fromisoformat(e["recheckBy"])
        if e["checked"]:
            assert datetime.date.fromisoformat(e["checked"]) < due, e["twin"]


def test_a_claim_past_its_date_raises_the_alert(capsys):
    first = min(e["recheckBy"] for e in sw.load())
    before = (datetime.date.fromisoformat(first) - datetime.timedelta(days=1)).isoformat()
    assert sw.main(["--due", "--today", before]) == 0
    assert "nothing due" in capsys.readouterr().out
    assert sw.main(["--due", "--today", first]) == 1
    assert first in capsys.readouterr().out
