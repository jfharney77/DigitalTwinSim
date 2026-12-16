"""DCI-315: price_watch.json and scripts/price_watch.py.

The due and orphan rules run on a fixture with a fixed date; only the last
tests read this repository, so that no test starts failing as time passes.
"""

from __future__ import annotations

import datetime
import importlib.util
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("price_watch", ROOT / "scripts" / "price_watch.py")
pw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pw)

RECHECK = datetime.date(2027, 3, 14)


@pytest.fixture
def repo(tmp_path):
    app = tmp_path / "Twin" / "backend" / "app"
    app.mkdir(parents=True)
    (tmp_path / "Twin" / "README.md").write_text("On sale at US$1,099.99.")
    (app / "anatomy.py").write_text('PRICE = "$1,099.99"')
    entry = {"twin": "Twin", "product": "Monitor", "kind": "retail", "stated": "$1,099.99",
             "statedIn": ["README.md", "backend/app/anatomy.py"], "seenAt": "a shop",
             "checked": "2026-12-14", "recheckBy": str(RECHECK), "history": []}
    (tmp_path / "price_watch.json").write_text(json.dumps({"entries": [entry]}))
    return tmp_path


def test_nothing_is_due_the_day_before_and_the_entry_is_on_the_day(repo, capsys):
    assert pw.main([], repo, RECHECK - datetime.timedelta(days=1)) == 0
    assert "nothing due" in capsys.readouterr().out
    assert pw.main([], repo, RECHECK) == 0
    assert "Monitor: $1,099.99" in capsys.readouterr().out


def test_all_lists_an_entry_that_is_not_due(repo, capsys):
    pw.main(["--all"], repo, datetime.date(2026, 12, 15))
    assert "Monitor" in capsys.readouterr().out


def test_strict_fails_only_past_the_limit(repo):
    limit = RECHECK + datetime.timedelta(days=pw.MAX_OVERDUE_DAYS)
    assert pw.main(["--strict"], repo, limit) == 0
    assert pw.main(["--strict"], repo, limit + datetime.timedelta(days=1)) == 1
    assert pw.main([], repo, limit + datetime.timedelta(days=1)) == 0


@pytest.mark.parametrize("text", ["On sale at $1,049.99.", "On sale at $1,099.", "On sale at $11,099.99."])
def test_check_fails_when_one_file_stops_stating_the_price(repo, capsys, text):
    assert pw.main(["--check"], repo) == 0
    (repo / "Twin" / "README.md").write_text(text)
    assert pw.main(["--check"], repo) == 1
    err = capsys.readouterr().err
    assert "Twin/README.md" in err and "anatomy.py" not in err


def test_check_fails_when_a_file_is_gone(repo):
    (repo / "Twin" / "README.md").unlink()
    assert pw.main(["--check"], repo) == 1


def test_an_unregistered_amount_is_reported_and_does_not_fail(repo, capsys):
    (repo / "Twin" / "README.md").write_text("$1,099.99, or $49.50 more; a $20 billion market.")
    assert pw.main(["--check"], repo) == 0
    out = capsys.readouterr().out
    assert "Twin: $49.50" in out and "$20" not in out


def test_known_drift_is_listed_before_the_recheck_date(repo, capsys):
    path = repo / "price_watch.json"
    data = json.loads(path.read_text())
    data["entries"][0]["drift"] = {"seen": "$1,049.99", "where": "the vendor", "date": "2026-12-14"}
    path.write_text(json.dumps(data))
    pw.main([], repo, datetime.date(2026, 12, 15))
    assert "states $1,099.99; $1,049.99 seen 2026-12-14" in capsys.readouterr().out


def test_every_registered_price_is_still_in_the_copy():
    assert pw.orphans(pw.load()) == []


def test_entries_are_complete_unique_and_dated():
    components = {c["name"] for c in json.loads((ROOT / "components.json").read_text())["components"]}
    entries = pw.load()
    keys = [(e["twin"], e["product"]) for e in entries]
    assert len(keys) == len(set(keys))
    for e in entries:
        assert e["twin"] in components
        assert e["kind"] in pw.KINDS
        assert pw.amounts(e["stated"]) == {e["stated"]}
        assert e["statedIn"] and e["seenAt"].strip()
        gap = datetime.date.fromisoformat(e["recheckBy"]) - datetime.date.fromisoformat(e["checked"])
        assert gap.days == (90 if e["kind"] in ("retail", "subscription") else 180)
        assert isinstance(e["history"], list)


def test_nothing_was_due_the_day_the_list_was_written():
    written = datetime.date(2026, 12, 15)
    # Holds for later entries too: none can be due before it was checked.
    assert pw.due(pw.load(), written) == []
