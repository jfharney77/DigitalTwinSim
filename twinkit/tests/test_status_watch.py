"""status_watch.json: every claim of "announced, not shipping" has a row.

The copy of many twins says a product was announced or not confirmed shipping
on some date. Nothing made anyone look again. The watch list does, and these
tests keep it honest: its rows name real components, and a twin whose copy or
price entry makes such a claim cannot be missing from it.
"""

from __future__ import annotations

import datetime
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
WATCH = json.loads((ROOT / "status_watch.json").read_text())["entries"]
COMPONENTS = {c["name"]: c for c in json.loads((ROOT / "components.json").read_text())["components"]}

#: Wording that states a product's status is open. Kept narrow on purpose:
#: "announced at CES" about a shipping product is not a claim to recheck.
PHRASES = re.compile(
    r"not shipping|not yet shipping|not confirmed shipping|shipping not confirmed|"
    r"coming soon|early access|early availability|not in volume service|announced, not",
    re.I,
)

#: Twins whose copy matches PHRASES for a reason that is not a product status.
NOT_A_STATUS_CLAIM = {
    "PhysicsDataDomain": "says its own alarm rule is \"not shipping Data Domain features\"",
}


def test_every_row_names_a_live_component_once():
    names = [e["twin"] for e in WATCH]
    assert len(names) == len(set(names)), "one row per twin; put several claims in one row"
    for name in names:
        assert name in COMPONENTS, f"{name} is not in components.json"
        assert COMPONENTS[name]["status"] != "archived", f"{name} is archived"


def test_rows_are_complete_and_dated():
    for e in WATCH:
        assert e["claim"].strip() and e["basis"].strip(), e["twin"]
        recheck = datetime.date.fromisoformat(e["recheckBy"])
        if e["checked"] is not None:
            assert datetime.date.fromisoformat(e["checked"]) < recheck, e["twin"]
        assert isinstance(e["history"], list), e["twin"]


def test_a_twin_whose_copy_says_so_is_on_the_list():
    watched = {e["twin"] for e in WATCH}
    missing = []
    for name, c in COMPONENTS.items():
        app = ROOT / c["directory"] / "backend" / "app"
        if not app.is_dir() or name in NOT_A_STATUS_CLAIM:
            continue
        if any(PHRASES.search(p.read_text()) for p in app.glob("*.py")) and name not in watched:
            missing.append(name)
    assert not missing, f"copy states an open product status, no watch row: {sorted(missing)}"


def test_a_priced_product_with_a_status_is_on_the_list():
    prices = json.loads((ROOT / "scenarios" / "prices.json").read_text())["products"]
    watched = {e["twin"] for e in WATCH}
    missing = sorted(t for t, p in prices.items() if p.get("status") and t not in watched)
    assert not missing, f"prices.json gives a status, no watch row: {missing}"


def test_the_exemptions_still_apply():
    for name in NOT_A_STATUS_CLAIM:
        app = ROOT / COMPONENTS[name]["directory"] / "backend" / "app"
        assert any(PHRASES.search(p.read_text()) for p in app.glob("*.py")), (
            f"{name} no longer matches; drop it from NOT_A_STATUS_CLAIM"
        )
