"""A server's card slots from the side: fans, cards, and what the controller knows about each."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, KNOWN_NEEDS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _row(i: int, x: float, w: float) -> tuple[float, float, float, float]:
    """The box of row ``i``: the same height for a card and for what the server knows about it."""
    return (x, 5.6 + 10.3 * i, w, 8.4)


_CARDS = ["Slot 1: disk controller", "Slot 2: network card", "Slot 3: network card"]

REGIONS = [
    _r("fans", "airflow", "Fans, 100 squares of speed", (2, 2, 30, 54.5), dict(
        novice="The fans that blow over the cards. The hundred squares stand for their full speed. Yellow squares are blown because somebody asked for them, blue ones because the server isn't sure.",
        standard="The fans at the card slots, drawn as 100 percent of speed. Yellow was asked for, blue is blown on suspicion, dark isn't blown. The customer's server had six of them.",
        expert="PCIe-zone fans, 1% a cell: demand, open-loop guess, headroom."), grid=[10, 10]),
    _r("cards", "bay", "Cards in the server", (38, 2, 26, 54.5), dict(
        novice="The place behind the fans where cards are plugged in. There are four slots here, one under the other.",
        standard="Four slots for plug-in cards, in the path of the fans.",
        expert="PCIe slots 1 to 4.")),
    *[_r(f"slot-{i + 1}", "card", name, _row(i, 39.5, 23), dict(
        novice=f"A card that came with the server, in slot {i + 1}. Dell sells it, so the server knows it.",
        standard=f"A card from Dell's list in slot {i + 1}. Its need for air is known.",
        expert=f"Qualified card, slot {i + 1}."), parent="cards") for i, name in enumerate(_CARDS)],
    _r("slot-4", "card", "Slot 4", _row(3, 39.5, 23), dict(
        novice="The slot this story is about. First it is empty, then it holds a card from Dell, and then one bought somewhere else.",
        standard="The slot that changes: empty, a card from Dell's list, then a foreign one, idle and at work.",
        expert="Slot under test."), parent="cards"),
    _r("need-4", "hidden", "What card 4 really needs", _row(4, 39.5, 23), dict(
        novice="The truth about card 4, drawn here for you. With a foreign card the server can't see this bar, and that is the whole story.",
        standard="Drawn here for the reader and not a part. For a foreign card no wire brings this figure to the server.",
        expert="Actual demand. Not visible to iDRAC for a third-party card."), gauge="right", parent="cards"),
    _r("controller", "bay", "What the server knows", (70, 2, 28, 54.5), dict(
        novice="A small computer inside the server looks after it and sets the fans. Dell calls it iDRAC. This is its notebook: one line for each slot.",
        standard="iDRAC, the server's own controller, sets the fans from what it knows of each slot.",
        expert="iDRAC thermal control, per-slot inputs.")),
    *[_r(f"tag-{i + 1}", "note", f"Slot {i + 1} asks for", _row(i, 71.5, 25), dict(
        novice=f"The server's note on slot {i + 1}: this card is happy with {n} percent of the fans' speed.",
        standard=f"Known need of slot {i + 1}: {n} percent. An example figure.",
        expert=f"Slot {i + 1} demand, {n}%, illustrative."), parent="controller") for i, n in enumerate(KNOWN_NEEDS)],
    _r("tag-4", "note", "Slot 4 asks for", _row(3, 71.5, 25), dict(
        novice="The server's note on slot 4. For a card it doesn't know there is only a question mark, and the question mark stays, whatever anybody sets.",
        standard="What the server knows of slot 4. For a foreign card that is nothing, before and after the setting is changed.",
        expert="Slot 4 demand; unknown for third-party cards."), parent="controller"),
    _r("switch-4", "setting", "If slot 4 is a stranger", _row(4, 71.5, 25), dict(
        novice="A setting that a person can change, one for each slot. The server may guess, it may leave the slot alone, or it gets a number typed in.",
        standard="The setting for foreign cards, slot by slot: guess, off, or an amount by hand. Guessing is the default.",
        expert="LFM mode for the slot: automatic, disabled, custom."), parent="controller"),
]

ANATOMY = IdeaAnatomy(
    id="foreign-card-cooling", name="PowerEdge cooling for third-party cards", tagline="How a server sets its fans for a plug-in card that it doesn't know",
    height=58.5, left_caption="Front: air comes in", right_caption="The server's own controller",
    kind_labels={"airflow": "fans", "bay": "outer frames", "card": "cards", "hidden": "what the server can't see", "note": "what the server knows", "setting": "a setting for people"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A server cools the cards that are plugged into it. For a card that Dell sells it knows how much air is needed. For a card from another maker it knows nothing. So it makes a guess from the electricity that the slot "
               "can hand out, and that guess can mean full speed and a great deal of noise, though nothing is warm. You can switch the guess off. Then it is quiet, and nobody is watching that card. What is told here "
               "was read about servers of the 13th and 14th generation, and about one newer model.",
        plain="A server gives a card from another maker a lot of air, because it doesn't know what the card needs. The noise can be switched off for one slot. The server then knows no more than before, and won't notice if the card gets hot.",
        standard="A PowerEdge server knows what Dell's own cards need and often reads their temperature. For a third-party card it guesses from the power of the slot, and the fans may go to full speed over a card that is cool. The guess "
                 "can be switched off for each slot or replaced by a number. Neither tells the server how warm the card is. Dell's pages describe this for the 13th and 14th generation, and a card maker saw it on a newer XE7745.",
        technical="Qualified cards get closed-loop or tabled airflow. Third-party cards get an open-loop airflow derived from expected slot power with a 55 °C inlet target. Per slot: automatic, disabled or custom airflow. Read for 13G and 14G (iDRAC9), seen on an XE7745.",
        expert="Third-party PCIe response: open-loop LFM by slot power, 55 °C inlet. lfmmode auto, disabled, custom. No card telemetry unless MaxTherm."),
    stats=[Stat(label="Default for a foreign card", value="the server guesses"), Stat(label="Air at the card, by default", value="55 °C at most"), Stat(label="Can be lowered to", value="45 °C"),
           Stat(label="One customer, before and after", value="full speed, then 12%"), Stat(label="Set for", value="each slot on its own"), Stat(label="Described by Dell for", value="13th and 14th generation")],
)
