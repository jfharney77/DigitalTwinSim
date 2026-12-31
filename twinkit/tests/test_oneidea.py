"""Each rule in ``twinkit/oneidea_checks.py``, broken on purpose.

The toy twin below passes every check. Each test then spoils one thing about it
and expects the check to say so.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from twinkit.oneidea import (SETUP, IdeaAnatomy, IdeaRegion, LivePicture, Stat, beat, build_tour, case, category, colour_key, from_dell, illustrative, item,
                             ledger, line, look, number, option, outline, question, sources_of, step, what_if, worked_out)
from twinkit.oneidea_checks import (assert_catalog, assert_colours, assert_story_in_what_if, assert_facts, assert_live_pictures, assert_map, assert_prose, assert_tour, assert_trace,
                                    assert_what_if, fit, wrap)

REGISTRY: dict[str, dict[int, str]] = {}


def L(standard: str, novice: str = "", plain: str = "", technical: str = "", expert: str = "") -> str:
    REGISTRY[standard] = {k: v for k, v in enumerate((novice, plain, standard, technical, expert), 1) if v}
    return standard


def prose(text: str) -> dict[str, str]:
    return dict(novice=f"{text}, said at length for someone new", standard=text, expert=text[:4])


def region(id: str, x: float, y: float, w: float = 14, h: float = 10, **kw) -> IdeaRegion:
    return IdeaRegion(id=id, kind="tank", label=kw.pop("label", id.title()), x=x, y=y, w=w, h=h, description=L(**prose(f"What {id} is")), **kw)


FACTS = [from_dell("Ten litres.", "Guide", "https://www.dell.com/guide", "2026-12-29"), from_dell("Two tanks.", "Guide", "https://www.dell.com/guide", "2026-12-29"),
         worked_out("Five each."), illustrative("The litres poured.")]
PICTURE = dict(id="front", label="Front", image_url="https://dl.dell.com/a.png", page_url="https://www.dell.com/guide", page_label="Guide", width=100, height=50,
               front="left", credit="Dell Technologies, shown from dell.com", caption="The front.",
               hotspots=[outline(r, (10, 10, 20, 20), (0, 0, 100, 50)) for r in ("left", "right", "pump")])


def anatomy(**kw) -> IdeaAnatomy:
    base = dict(id="toy", name="Toy", tagline="Two tanks", kind_labels={"tank": "tanks"}, facts=FACTS, sources=sources_of(FACTS),
                regions=[region("left", 2, 2, gauge="up"), region("right", 40, 2, gauge="up"), region("pump", 21, 2), region("racks", 2, 20, 30, 20, grid=[4, 2]),
                         region("box", 40, 20, 30, 20), region("inner", 42, 26, 12, 8, parent="box")],
                overview=L("Two tanks and a pump.", "Two tanks and a pump, and water going from one to the other.", "Two tanks and one pump.",
                           "Two tanks, a pump.", "2 tanks, 1 pump."),
                stats=[Stat(label="Tanks", value="2")], live_pictures=[LivePicture(**PICTURE)])
    return IdeaAnatomy(**{**base, **kw})


def book(left: float, total: float = 10):
    return ledger("Where the water is", "litres", [("Left", left), ("Right", total - left)], "All the water", "arithmetic")


def steps(**spoil) -> list[dict]:
    made = [step(L, SETUP, "Fill it", prose("Water in"), when="first", lit=["left"]), step(L, SETUP, "Close it", prose("Lid on"), when="next", lit=["left"])]
    made += [step(L, "pour", f"Pour {n}", prose(f"Pouring {n}"), when=f"minute {n}", lit=["left", "right"], looks=[look("left", f"{10 - n} l", fill=(10 - n) / 10)],
                  lines=[line("pump", "right")], book=book(10 - n)) for n in (1, 2, 5, 8)]
    made[3].update(spoil)
    return made


def trace(**spoil):
    return number(steps(**spoil))


def tour(**spoil):
    q = question(L, prose("Where does it go?"), [(prose("Right"), True), (prose("Left"), False)], prose("It goes right"))
    beats = [beat(f"b{i}", f"Beat {i}", at, ["left", "right"], prose(f"Beat {i} is told"), whole=True, question=q if i == 3 else None, ms=30_000 if i == 4 else 20_000)
             for i, at in enumerate(["Fill it", "Close it", "Pour 1", "Pour 2", "Pour 5", "Pour 8"])]
    beats[spoil.pop("at", 0)].update(spoil)
    return build_tour(L, anatomy(), trace(), intro=L(**prose("A tour")), beats=beats)


def answer(split: int, size: int):
    return book(split, size), f"{split} of {size} litres stay left.", "good"


WHAT_IF = [("split", "Litres left", [("one", 1), ("two", 2)], 0), ("size", "Litres in all", [("ten", 10), ("twenty", 20)], 0)]
CATALOG = [category(f"c{i}", f"Choice {i}", "A choice.", "A limit", ["left"], option(f"o{i}a", "A", "a", "a"), option(f"o{i}b", "B", "b", "b")) for i in range(5)]
CASES = [case(f"u{i}", "A buyer", "Buys.", ["One.", "Two."], [item("c0", "o0a", 1, "why")], [("Result", "fine")]) for i in range(2)]


def test_the_toy_passes_every_check():
    a = anatomy()
    assert_map(a), assert_facts(a), assert_live_pictures(a), assert_trace(trace(), a, "pour"), assert_what_if(what_if("Try", "Pick.", WHAT_IF, answer))
    assert_catalog(CATALOG, CASES, a), assert_tour(tour(), trace(), a, "pour", "b4", REGISTRY), assert_prose(trace(), a, REGISTRY)


def swap(**kw):
    """The toy's blocks with one of them changed: ``swap(left={"x": 41})``."""
    (rid, change), = kw.items()
    return [r.model_copy(update=change) if r.id == rid else r for r in anatomy().regions]


@pytest.mark.parametrize("regions, says", [
    (swap(left={"x": 41}), "overlaps"),
    (swap(left={"x": 95}), "off the map"),
    (swap(left={"label": "A very long name that has no room at all in here, however small it is set"}), "does not fit"),
    (swap(left={"kind": "pipe"}), "no name in kind_labels"),
    (swap(inner={"y": 21}), "covers the label"),
    (swap(inner={"x": 65}), "not inside"),
    (swap(racks={"grid": [20, 20]}), "too small to see"),
    (swap(racks={"gauge": "up"}), "leaves no room"),
    (anatomy().regions[:3], "a map has 5 to 40"),
])
def test_a_spoiled_map_is_refused(regions, says):
    with pytest.raises(AssertionError, match=says):
        assert_map(anatomy(regions=regions))


@pytest.mark.parametrize("facts, says", [
    ([*FACTS[:3], from_dell("x", "Blog", "https://example.com/x", "2026-12-29")], "is not Dell"),
    ([*FACTS[:3], from_dell("x", "Guide", "https://www.dell.com/guide", "")], "no date"),
    (FACTS[:3], "too few"),
])
def test_a_fact_without_its_page_is_refused(facts, says):
    with pytest.raises(AssertionError, match=says):
        assert_facts(anatomy(facts=facts, sources=sources_of(facts)))


@pytest.mark.parametrize("change, says", [
    ({"image_url": "https://example.com/a.png"}, "not an allowed host"),
    ({"hotspots": PICTURE["hotspots"][:2]}, "only 2 blocks"),
    ({"hotspots": [*PICTURE["hotspots"], outline("ghost", (1, 1, 2, 2), (0, 0, 9, 9))]}, "outlines"),
])
def test_a_picture_that_cannot_be_compared_is_refused(change, says):
    with pytest.raises(AssertionError, match=says):
        assert_live_pictures(anatomy(live_pictures=[LivePicture(**{**PICTURE, **change})]))


@pytest.mark.parametrize("spoil, says", [
    ({"ledger": book(4, 12)}, "the total moved"),
    ({"ledger": None}, "keeps the ledger"),
    ({"looks": [look("left", "far too many words to read on so small a block as this one")]}, "does not fit"),
    ({"looks": [look("box", "5 l")]}, "holds other blocks"),
    ({"looks": [look("pump", fill=0.5)]}, "no gauge"),
    ({"looks": [look("racks", cells=[("on", 9)])]}, "more cells"),
    ({"lines": [line("box", "inner")]}, "no gap"),
    ({"active_regions": []}, "lights nothing"),
    ({"label": "Fill it"}, "labels repeat"),
])
def test_a_spoiled_step_is_refused(spoil, says):
    with pytest.raises(AssertionError, match=says):
        assert_trace(trace(**spoil), anatomy(), "pour")


def test_a_total_may_move_only_with_a_written_reason():
    assert_trace(trace(ledger=book(4, 12)), anatomy(), "pour", moving_total="somebody adds water")


def test_a_ledger_that_never_changes_is_refused():
    still = [{**s, "ledger": book(5)} if s["ledger"] else s for s in steps()]
    with pytest.raises(AssertionError, match="never changes"):
        assert_trace(number(still), anatomy(), "pour")


def test_a_knob_that_changes_nothing_is_refused():
    with pytest.raises(AssertionError, match="split changes nothing"):
        assert_what_if(what_if("Try", "Pick.", WHAT_IF, lambda split, size: answer(1, size)))


@pytest.mark.parametrize("spoil, says", [
    ({"at": 3, "question": None}, "just before its answer"),
    ({"at": 0, "ms": 60_000}, "longest"),
    ({"at": 2, "script": dict(standard="Told once")}, "levels 1, 3 and 5"),
])
def test_a_spoiled_tour_is_refused(spoil, says):
    with pytest.raises(AssertionError, match=says):
        assert_tour(tour(**spoil), trace(), anatomy(), "pour", "b4", REGISTRY)


def test_a_build_sheet_must_pick_from_the_options():
    with pytest.raises(AssertionError, match="c0/ghost"):
        assert_catalog(CATALOG, [CASES[0], case("u9", "A", "B", ["1", "2"], [item("c0", "ghost", 1, "why")], [("a", "b")])], anatomy())


FIT_CASES = [("Servers plugged in", 12.8, 10.12, 1.9, 1.25), ("320 at 100G", 12.8, 11.0, 2.6, 1.3), ("Supply 1", 6.8, 23.0, 1.9, 1.25),
             ("Ports counted by the switch", 34.8, 5.06, 1.9, 1.25), ("Unbreakable", 4.0, 9.0, 1.9, 1.25), ("a b c d e f", 6.0, 3.0, 2.6, 1.3)]


def test_the_text_fit_is_the_one_the_page_uses():
    """packages/twin-ui/test/ideatwin.test.ts reads the same file and runs layout.ts on it."""
    made = []
    for text, w, h, big, small in FIT_CASES:
        got = fit(text, w, h, big, small)
        made.append(dict(text=text, w=w, h=h, biggest=big, smallest=small, size=None if got is None else round(got[0], 6), rows=None if got is None else got[1]))
    path = Path(__file__).with_name("idea_text_fit.json")
    assert json.loads(path.read_text()) == made, "regenerate idea_text_fit.json, then make layout.ts agree"
    assert wrap("one two three", 1) == ["one two three"]


# --- the colour key, and the story against the what-if ---

def key(**kw):
    return colour_key(**{**dict(on="Moving", warn="Low", ledger={"Left": "on", "Right": "rest"}), **kw})


def toned():
    made = steps()
    made[3]["looks"] = [look("left", "8 l", "warn", fill=0.8)]
    return number(made)


def test_a_colour_key_that_explains_the_map_passes():
    assert_colours(key(), toned())


@pytest.mark.parametrize("bad, says", [
    (dict(warn="Low", good="Fine"), "never uses"),
    (dict(ledger={"Left": "on"}), "without a colour"),
    (dict(ledger={"Left": "good", "Right": "rest"}), "never on the map"),
])
def test_a_colour_key_that_does_not_is_caught(bad, says):
    with pytest.raises(AssertionError, match=says):
        assert_colours(key(**bad), toned())


def test_a_colour_with_no_words_is_caught():
    with pytest.raises(AssertionError, match="does not say what for"):
        assert_colours(colour_key(on="Moving", ledger={"Left": "on", "Right": "rest"}), toned())


def pours():
    return what_if("Pour it yourself", "Choose.", [("poured", "Litres poured", [("1", 1), ("2", 2)], 0)],
                   lambda litres: (book(10 - litres), f"{10 - litres} left", "good"))


def test_the_story_and_the_what_if_are_compared():
    assert_story_in_what_if(trace(), pours(), {"Pour 1": "0", "Pour 2": "1"})
    with pytest.raises(AssertionError, match="and the what-if"):
        assert_story_in_what_if(trace(), pours(), {"Pour 2": "0"})
    with pytest.raises(AssertionError, match="at least one"):
        assert_story_in_what_if(trace(), pours(), {})


def test_no_fact_can_be_published_from_memory():
    """IMP-253: a fact is read, worked out or marked as the twin's own example."""
    import pytest
    from twinkit import oneidea

    assert not hasattr(oneidea, "from_memory")
    with pytest.raises(ValueError):
        oneidea.Fact(text="It is about so.", known="memory")
