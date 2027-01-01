"""Ten pallets at the door: which are known to be in order, which are a question, and which nobody can speak for.

The ledger never counts seals. It counts what somebody knows, and that takes a
seal and a person who looks at it.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BOXES_ON_A_PALLET, PALLETS, PCS, UNPACKED_UNSEEN
from .leveling import L

ACT_PHASE = "arrive"
ACT_TITLE = "Ten pallets at the door, and what anybody can say about them"
INTRO = L(
    novice="A new PC spends days on the road before it reaches a desk. For a fee Dell puts a special tape on the box and a seal around the pallet. They can't be taken off without a trace. "
           "They don't lock anything. They only remember that somebody was there. Follow one delivery to the door and see what that is worth.",
    standard="Dell SafeSupply Chain puts tamper-evident tape on each PC's box and a tamper-evident seal on each pallet. Neither stops anybody. They show that something was opened, to whoever "
             "looks, and to nobody else.",
    expert="Tamper-evident, not tamper-proof: value = seal × inspection. Nested seals localize the question.")


def split(outer: bool, inner: bool, opened: int, looked: int) -> tuple[int, int, int]:
    """Pallets known to be in order, pallets that are an open question, and pallets nobody can speak for.

    Nobody touched a box in this story, so whole box tape settles an opened pallet.
    The opened pallets are counted among those that are looked at.
    """
    if not (outer or inner):
        return 0, 0, PALLETS
    question = min(opened, looked) if outer and not inner else 0
    return looked - question, question, PALLETS - looked


def looks_needed(outer: bool, inner: bool, opened: int, looked: int) -> int:
    """How many seals somebody has to look at to know as much as :func:`split` says."""
    if outer:
        return looked + (BOXES_ON_A_PALLET * min(opened, looked) if inner else 0)
    return BOXES_ON_A_PALLET * looked if inner else 0


def book(fine: int, question: int, unknown: int):
    return ledger("What is known about the pallets", "pallets", [("Looked at, and in order", fine), ("Looked at, and an open question", question), ("Nobody can say", unknown)],
                  "Pallets at the door", "illustrative")


_ROAD = ("factory", "sealing", "port", "customs", "door")


def _road(tone: str = "second", weight: float = 0.4) -> list:
    return [line(a, b, tone=tone, weight=weight) for a, b in zip(_ROAD, _ROAD[1:])]


def _step(label: str, when: str, prose: dict[str, str], *, state: tuple[int, int, int], seals: tuple[int, int, int], pallet_text: str, checker: str, looks: list = (), lit: list = (),
          boxes: bool = False, hold: int = 3) -> dict:
    fine, question, unknown = state
    whole, broken, none = seals
    told = [k for n, k in ((fine, f"{fine} in order"), (question, f"{question} open question"), (unknown, f"{unknown} unknown")) if n]
    all_looks = [
        look("pallets", pallet_text, tone="warn" if broken else "on" if whole >= none else "off", cells=[("on", whole), ("warn", broken), ("off", none)]),
        look("known", ", ".join(told), tone="off" if unknown > fine else "warn" if question else "good", cells=[("good", fine), ("warn", question), ("off", unknown)]),
        look("checker", checker, tone="off" if unknown else "on"),
        look("phone", "silent", tone="off"),
        *looks,
    ]
    lines = [line("door", "pallets", tone="second", weight=0.5)]
    if fine or question:
        lines += [line("pallets", "checker", weight=(fine + question) / PALLETS), line("checker", "known", weight=(fine + question) / PALLETS)]
    if boxes:
        lines += [line("pallets", "boxes", weight=0.5), line("boxes", "known", tone="good", weight=0.5)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["pallets", "known", "checker", "door", *lit], looks=all_looks, lines=lines, hold=hold, book=book(fine, question, unknown),
                readouts=[readout("pallets somebody can speak for", f"{fine} of {PALLETS}")])


def simulate() -> list[IdeaState]:
    n = PALLETS
    late = n - UNPACKED_UNSEEN
    return number([
        step(L, SETUP, "500 PCs on a long road", dict(
            novice="A company has ordered five hundred PCs. They leave the factory in boxes, fifty boxes to a pallet, a wooden platform that a forklift can carry. Then they spend days in trucks and "
                   "halls. Anybody who wants to put something into a PC has the best chance here, because nobody who will use it is watching.",
            standard="500 PCs leave the factory on ten pallets. Between the factory and the door lie trucks, halls and perhaps a border. This is the stretch on which somebody could "
                     "open a box unseen.",
            expert="500 units, 10 pallets. Threat: in-transit interdiction."),
             when="two weeks before", lit=["factory", "sealing", "port", "customs", "door"], looks=[look("factory", "500 PCs"), look("door", "not here yet", tone="second")], lines=_road()),
        step(L, SETUP, "Two seals, and what they can do", dict(
            novice="Before the last part of the road Dell puts a strip around each pallet. Each box on it has its own strip of tape over the lid. A knife goes through them like through any other tape. "
                   "But a strip that was cut can't be made whole again. That is all they do: they keep a trace.",
            standard="One seal goes around the pallet and one strip of tape over the lid of each box. They are no lock. Whoever opens them leaves a mark that can't be undone. The seals call "
                     "nobody, so your phone stays silent whatever happens.",
            expert="Pallet seal plus carton tape. Evidence only: no lock, no telemetry."),
             when="ten days before", lit=["sealing", "pallets", "boxes", "phone"],
             looks=[look("sealing", "by Dell"), look("pallets", "10 sealed", cells=[("on", n)]), look("boxes", "50 taped", cells=[("on", BOXES_ON_A_PALLET)]), look("phone", "silent", tone="off")]),
        _step("Ordered without seals", "first delivery", dict(
            novice="First, a delivery that was ordered without them. Ten pallets stand at the door. Somebody looks at them, and there is nothing to see. The boxes may have been opened and closed "
                  "again with ordinary tape. Nobody can say, for any of the ten.",
            standard="No seals were ordered. The person at the door looks at ordinary tape and ordinary wrapping, and can speak for none of the ten pallets.",
            expert="No seals: inspection yields nothing, 0 of 10."), state=split(False, False, 0, n), seals=(0, 0, n), pallet_text="no seals", checker="nothing to see"),
        _step("With seals, and somebody looks", "second delivery", dict(
            novice="The next delivery has both seals. Somebody takes the list and walks along the ten pallets. All ten strips are whole. For the first time it is possible to say that nobody opened "
                   "them on the way.",
            standard="Both seals were ordered, and the person at the door looks at every pallet. Ten looks, ten whole strips, ten pallets in order.",
            expert="10 pallet seals inspected, 10 intact."), state=split(True, True, 0, n), seals=(n, 0, 0), pallet_text="10 whole", checker="looks at all"),
        _step("One pallet was opened on the way", "third delivery, 9:00", dict(
            novice="On one pallet of the third delivery the strip is cut. Somebody was here. It could have been a thief, or an officer at the border who was doing a job. It could have been anywhere "
                   "on the road. The strip knows none of that.",
            standard="One pallet seal is broken. That says that the pallet was opened, and it says neither who, nor where, nor whether a box was touched. Nine are in order, and one is a question.",
            expert="1 broken pallet seal: opened, cause and actor unknown."), state=split(True, False, 1, n), seals=(n - 1, 1, 0), pallet_text="1 is broken", checker="finds one",
              looks=[look("port", "here?", tone="warn"), look("customs", "or here?", tone="warn")], lit=["port", "customs"]),
        _step("The seal inside the seal", "third delivery, 9:20", dict(
            novice="Now the second strip helps. On that pallet stand fifty boxes, each with its own tape. Somebody looks at all fifty, and every one is whole. So a hand was under the "
                   "wrapping and in none of the boxes. Perhaps it was the border. The pallet can go in. The other nine pallets did not have to be unpacked for that.",
            standard="The 50 boxes on that pallet have their own tape, and all 50 strips are whole. Somebody went under the wrapping and into no box. The question is answered with 60 looks, ten at "
                     "pallets and 50 at boxes. With box tape alone it would have taken 500. The outer strip stays broken, and who cut it stays unknown.",
            expert="Nested evidence: 10 + 50 checks localize and clear the event. Carton tape alone: 500."),
              state=split(True, True, 1, n), seals=(n - 1, 1, 0), pallet_text="1 is broken", checker="60 looks", boxes=True, lit=["boxes"],
              looks=[look("boxes", "all 50 whole", cells=[("on", BOXES_ON_A_PALLET)])], hold=5),
        _step("Friday afternoon", "fourth delivery", dict(
            novice="The fourth delivery comes late on a Friday, and everybody wants to go home. Seven pallets are unpacked before anybody remembers the list. Their strips are in the bin. Were they whole? "
                   "Nobody can say. The company paid for the seals as before, and for those seven it knows as much as if it had not.",
            standard="Seven of the ten pallets are unpacked before anybody thinks of the seals, and the strips are in the bin. For those seven the company is where it was with the first delivery, and "
                     "it has paid. Dell's sheet doesn't tell a customer how to look, or whom to call.",
            expert="7 of 10 uninspected: full cost, baseline assurance."), state=split(True, True, 0, late), seals=(late, 0, UNPACKED_UNSEEN),
              pallet_text=f"{UNPACKED_UNSEEN} seals in the bin", checker="too late for 7", hold=4),
    ])


def _answer(seals: tuple[bool, bool], opened: int, looked: int):
    outer, inner = seals
    fine, question, unknown = split(outer, inner, opened, looked)
    count = looks_needed(outer, inner, opened, looked)
    page = book(fine, question, unknown)
    if not (outer or inner):
        return page, "Without seals there is nothing to look at, so nobody can speak for any of the 10 pallets, opened or not.", "off"
    if not looked:
        return page, "Nobody looks, so the seals were paid for and have told nobody anything.", "off"
    said = f"{count} {'look' if count == 1 else 'looks'} at seals"
    said += f" settle {fine} of the 10 pallets" if fine else " settle none of the 10 pallets"
    if question:
        said += f", and {question} {'stays' if question == 1 else 'stay'} an open question, because the boxes have no tape of their own"
    if unknown:
        said += f"; for {unknown} nobody can say"
    return page, said + ".", "warn" if question else "good" if fine == PALLETS else "second"


WHAT_IF = what_if(
    "Seal it your way",
    L(novice="Choose which seals are ordered, how many pallets somebody opened on the road, and how many pallets are looked at on arrival. In this game nobody ever opened a box. Compare how many "
             "seals have to be looked at with one kind and with both.",
      standard="Choose the seals, the pallets opened on the road and the pallets looked at. No box was opened in any case. Watch the number of looks: two seals, one inside the other, need far fewer than "
               "box tape alone.",
      expert="Inspection cost and residual uncertainty by seal scheme. No carton is ever breached here."),
    [("seals", "Seals ordered", [("none", (False, False)), ("pallets only", (True, False)), ("boxes only", (False, True)), ("both", (True, True))], 3),
     ("opened", "Pallets opened on the road", [(str(k), k) for k in (0, 1, 2, 3)], 1),
     ("looked", "Pallets somebody looks at", [(str(k), k) for k in (0, 3, 7, 10)], 3)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Seals that are whole, and somebody who looks",
    second="The road to your door",
    good="Looked at, and in order",
    warn="A broken seal, or an open question",
    off="Nobody can say, or no seal to look at",
    ledger={"Looked at, and in order": "good", "Looked at, and an open question": "warn", "Nobody can say": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert PCS == 500
