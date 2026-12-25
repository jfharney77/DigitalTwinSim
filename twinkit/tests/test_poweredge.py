"""The shared PowerEdge chassis parts, and each of their checks broken on purpose.

``twinkit/poweredge_checks.py`` is what ten twins trust. A check nobody has seen
fail is a guess, so every rule in it has a case here that must be refused.
"""

from __future__ import annotations

import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from twinkit import poweredge as pe
from twinkit import poweredge_checks as checks
from twinkit.leveling import L

ROOT = Path(__file__).resolve().parents[2]

ROLES = {r: (r,) for r in ("psu", "idrac", "backplane", "bay", "raid", "boot", "board", "fans", "shroud", "cpus", "dimms", "risers", "network")}
C = pe.Chassis(
    short="R0", units=1, sockets=2, cpu="Test", cpu_limit="none", memory="DDR9", dimms=4, channels=2, dimm_limit="none", fans=2, fan_note="two fans",
    bay="two drives", psu="1 W", idrac="iDRAC0", boot="a card", raid="a card", network="a port", roles=ROLES,
    watts=(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), seconds=(0, 3, 4, 5, 6, 7, 8, 60, 9, 10, 11, 12))


def anatomy(**over):
    kinds = {"psu": "power", "idrac": "management", "fans": "cooling", "cpus": "cpu", "dimms": "memory", "board": "board", "bay": "storage"}
    regions = [pe.ChassisRegion(id=r, kind=kinds.get(r, "expansion"), label=r, x=i * 7, y=1, w=6, h=6, description="d") for i, r in enumerate(ROLES)]
    spots = [pe.LiveSpot(region_id=r, points=[(0, 0), (0.1, 0), (0.1, 0.1)]) for r in list(ROLES)[:9]]
    picture = dict(id="p", label="P", image_url="https://dl.dell.com/a.jpg", page_url="https://www.dell.com/a", page_label="A", width=10, height=10,
                   front="left", caption="c", credit="Dell Technologies", hotspots=spots)
    picture.update(over.pop("picture", {}))
    base = dict(id="r0", name="R0", form_factor="1U", generation="0G", year=2000, width=100, height=50, regions=regions, overview="o",
                stats=[pe.Stat(label="a", value="b")], sources=[pe.SourceLink(label="a", url="https://www.dell.com/a")], live_pictures=[pe.LivePicture(**picture)])
    return pe.ChassisAnatomy(**{**base, **over})


def moved(region_id: str, **to):
    a = anatomy()
    return anatomy(regions=[r.model_copy(update=to) if r.id == region_id else r for r in a.regions])


def test_a_sound_map_and_picture_pass():
    checks.assert_map(anatomy())
    checks.assert_live_pictures(anatomy())


@pytest.mark.parametrize("broken, says", [
    (lambda: moved("bay", id="psu"), "repeat"), (lambda: moved("bay", w=0), "no area"), (lambda: moved("bay", x=98), "off the map"),
    (lambda: moved("bay", x=1), "overlaps"), (lambda: moved("bay", description=" "), "bay"), (lambda: anatomy(overview=" "), ""), (lambda: anatomy(stats=[]), "")])
def test_the_map_check_refuses(broken, says):
    with pytest.raises(AssertionError, match=says):
        checks.assert_map(broken())


SPOT = pe.LiveSpot(region_id="psu", points=[(0, 0), (0.1, 0), (0.1, 0.1)])


@pytest.mark.parametrize("picture, says", [
    (dict(image_url="https://example.com/a.jpg"), "allowed host"), (dict(image_url="http://dl.dell.com/a.jpg"), "allowed host"),
    (dict(image_url="https://dl.dell.com.example.com/a.jpg"), "allowed host"), (dict(page_url="ftp://x"), "no page"), (dict(credit="somebody"), "credit"),
    (dict(hotspots=[SPOT, SPOT]), "twice"), (dict(hotspots=[SPOT.model_copy(update={"region_id": "ghost"})]), "ghost"),
    (dict(hotspots=[SPOT.model_copy(update={"points": [(0, 0), (1.2, 0), (0, 1)]})]), "runs off"), (dict(hotspots=[SPOT]), "only 1 parts"),
    (dict(hotspots=[SPOT.model_copy(update={"points": [(0, 0), (1, 1)]})]), "psu"), (dict(width=0), "")])
def test_the_picture_check_refuses(picture, says):
    with pytest.raises(AssertionError, match=says):
        checks.assert_live_pictures(anatomy(picture=picture))


def test_the_picture_check_wants_a_picture():
    with pytest.raises(AssertionError, match="no live picture"):
        checks.assert_live_pictures(anatomy(live_pictures=[]))


def act(book=None):
    prose = dict(novice="n longer", standard="s", expert="e")
    return pe.act_step(L, "act", "The act", 5, ["cpus"], 12, 30, prose, book)


def trace(c=C, book=None):
    return pe.stamp([*pe.poweron(L, c), act(book)])


def test_a_sound_trace_passes_and_the_seconds_are_the_machines():
    t = trace()
    checks.assert_poweron_then_act(t, C, "act")
    assert t[-1].elapsed_seconds == sum(C.seconds) + 5
    assert pe.poweron_seconds(C) == sum(C.seconds[4:])


def test_the_trace_check_refuses_a_missing_act():
    with pytest.raises(AssertionError):
        checks.assert_poweron_then_act(trace()[:-1], C, "act")


def test_the_trace_check_refuses_training_that_is_not_the_longest_step():
    quick = replace(C, seconds=(*C.seconds[:7], 5, *C.seconds[8:]))
    with pytest.raises(AssertionError):
        checks.assert_poweron_then_act(trace(quick), quick, "act")


def test_the_trace_check_refuses_power_before_the_cord():
    live = replace(C, watts=(5, *C.watts[1:]))
    with pytest.raises(AssertionError):
        checks.assert_poweron_then_act(trace(live), live, "act")


def test_a_machine_with_too_few_numbers_is_refused():
    with pytest.raises(ValueError, match="as many watts and seconds"):
        pe.poweron(L, replace(C, watts=C.watts[:-1]))


def test_a_ledgers_total_is_computed_and_checked():
    book = pe.ledger("T", "W", [("a", 1), ("b", 2)], "sum", "arithmetic")
    assert book.total == 3
    checks.assert_ledgers_close(trace(book=book))
    for broken in (book.model_copy(update={"total": 4}), pe.ledger("T", "W", [("a", -1)], "sum", "arithmetic"), book.model_copy(update={"unit": " "})):
        with pytest.raises(AssertionError):
            checks.assert_ledgers_close(trace(book=broken))
    with pytest.raises(AssertionError, match="no ledger"):
        checks.assert_ledgers_close(trace())


def catalog(**over):
    base = dict(id="cpu", name="CPU", blurb="b", limits="l", region_ids=["cpus"], options=[pe.CatalogOption(id="o", name="n", summary="s", details="d")])
    return [pe.CatalogCategory(**{**base, **over})]


def cases(**over):
    item = pe.UseCaseItem(category_id="cpu", option_id="o", qty=1, rationale="r")
    base = dict(title="t", summary="s", narrative=["a", "b"], config=[item], outcomes=[pe.Stat(label="a", value="b")])
    return [pe.UseCase(id=i, **{**base, **over}) for i in ("one", "two")]


def test_a_sound_catalog_passes():
    checks.assert_catalog(catalog(), cases(), anatomy())


@pytest.mark.parametrize("cat, use", [
    (catalog(region_ids=["ghost"]), cases()), (catalog(options=[]), cases()), (catalog(blurb=" "), cases()), (catalog() * 2, cases()),
    (catalog(), cases()[:1]), (catalog(), cases(narrative=["a"])), (catalog(), cases(outcomes=[])),
    (catalog(), cases(config=[pe.UseCaseItem(category_id="cpu", option_id="ghost", qty=1, rationale="r")])),
    (catalog(), cases(config=[pe.UseCaseItem(category_id="cpu", option_id="o", qty=0, rationale="r")]))])
def test_the_catalog_check_refuses(cat, use):
    with pytest.raises(AssertionError):
        checks.assert_catalog(cat, use, anatomy())


def test_one_outline_places_both_the_hotspot_and_the_block():
    """Front at the bottom: the picture's bottom edge becomes the drawing's left edge."""
    t = pe.Trace(frame=(0, 0, 100, 200), chassis=(0, 0, 100, 200), front="bottom", map_width=100, map_height=50, inset=0)
    part = pe.Part("bay", "storage", "Bay", (0, 180, 50, 200))
    (region,), (spot,) = pe.build_regions([part], t, lambda p: "d"), pe.build_spots([part], t)
    assert (region.x, region.y, region.w, region.h) == (0, 0, 10, 25)
    assert min(y for _, y in spot.points) == 0.9 and max(x for x, _ in spot.points) == 0.5


def test_the_r750_and_the_r740_keep_the_same_book_and_only_one_goes_dark():
    """The pair is one lesson told twice, so the two ledgers must stay comparable."""
    probe = ("from app.engine import simulate\nimport json\n"
             "print(json.dumps([[r.label for r in s.ledger.rows] + [s.ledger.total] for s in simulate() if s.ledger][-1]))")
    last = {}
    for twin in ("DellPowerEdgeR740", "DellPowerEdgeR750"):
        run = subprocess.run([sys.executable, "-c", probe], cwd=ROOT / twin / "backend", capture_output=True, text=True, env={"PYTHONPATH": str(ROOT), "PATH": ""})
        assert run.returncode == 0, run.stderr[-800:]
        last[twin] = __import__("json").loads(run.stdout)
    r740, r750 = last["DellPowerEdgeR740"], last["DellPowerEdgeR750"]
    assert r740[:-1] == r750[:-1]
    assert r740[-1] > 0 and r750[-1] == 0
