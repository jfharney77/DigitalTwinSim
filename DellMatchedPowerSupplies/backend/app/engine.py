"""900 watts, two slots, and a rule: only two alike share the work.

The ledger splits what the server draws into what comes from the left supply, from
the right one and from nowhere. A supply that was refused never adds a watt.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DRAW, FITTED, SPARE
from .leveling import L

ACT_PHASE = "pair"
ACT_TITLE = "One of two supplies dies, and the spare is stronger"
INTRO = L(
    novice="A server has two power supplies, the boxes that turn the current from the wall into what the server needs. They share the work, and if one dies the other carries on alone. Now one has died, and in the cupboard lies a new one that "
           "is even stronger. Putting it in seems safe. See what the server does with it, and why the next idea is worse.",
    standard="A server with two supplies wants them alike. A stronger spare is refused: it blinks five times and turns off, and the server goes on with one supply and no safety. Pulling out the old one to make room for a second strong one can "
             "leave the server dark.",
    expert="PSU mismatch on PowerEdge: hot-added unlike unit is shut off, redundancy stays lost, and swapping the survivor drops the host.")


def shares(left: int | None, right: int | None, draw: int = DRAW, running_on: str = "left") -> tuple[int, int, int]:
    """Watts from the left supply, from the right one and from nowhere. None is an empty slot or a dead supply.

    Two alike share. Of two unlike ones only the one the server was running on gives anything.
    """
    if left is not None and left == right:
        return draw // 2, draw - draw // 2, 0
    if left is not None and (right is None or running_on == "left"):
        return draw, 0, 0
    if right is not None and running_on == "right":
        return 0, draw, 0
    return 0, 0, draw


def pull_the_left(left: int, right: int, draw: int = DRAW) -> tuple[int, int, int]:
    """The same after somebody takes out the left supply while the server runs. A refused right one stays off."""
    return shares(None, right, draw, running_on="right" if left == right else "left")


def survives(left: int | None, right: int | None, draw: int = DRAW) -> bool:
    """Whether the server runs on if one more supply dies: only with two alike, each of which can carry it alone."""
    return left is not None and left == right and left >= draw


def book(left: int, right: int, nowhere: int):
    return ledger("Where the server's power comes from", "W", [("From the left supply", left), ("From the right supply", right), ("From nowhere", nowhere)], "What the server needs", "arithmetic")


def _slot(side: str, rating: int | None, watts: int, empty: str) -> list:
    if rating is None:
        return [look(f"{side}-supply", empty, tone="off", fill=0), look(f"{side}-light", "none", tone="off")]
    if watts == 0:
        return [look(f"{side}-supply", f"{rating:,} W, off", tone="warn", fill=0), look(f"{side}-light", "5 blinks", tone="warn")]
    return [look(f"{side}-supply", f"{watts} of {rating:,} W", tone="good", fill=watts / rating), look(f"{side}-light", "green", tone="good")]


def _step(label: str, when: str, left: int | None, right: int | None, watts: tuple[int, int, int], prose: dict[str, str], *, empty: str = "empty", lit: list[str], cupboard: list, lines=(), hold: int = 3) -> dict:
    from_left, from_right, nowhere = watts
    alike = "only one there" if left is None or right is None else "yes" if left == right else "no"
    safe = survives(left, right) and not nowhere
    next_one = "it is dark already" if nowhere else "the server runs on" if safe else "the server goes dark"
    runs = []
    for side, w, there in (("left", from_left, left), ("right", from_right, right)):
        if w:
            runs += [line(f"{side}-cord", f"{side}-supply", tone="good", weight=w / DRAW), line(f"{side}-supply", "server", tone="good", weight=w / DRAW)]
        elif there is not None:
            runs.append(line(f"{side}-cord", f"{side}-supply", tone="warn", weight=0.3, moving=False))
    installed = (left or 0) + (right or 0)
    return step(L, ACT_PHASE, label, prose, when=when, lit=["server", "left-supply", "right-supply", "left-light", "right-light", *lit], hold=hold, book=book(*watts), lines=[*runs, *lines],
                looks=[look("server", "dark" if nowhere else f"gets {DRAW} W", tone="warn" if nowhere else "good"), *_slot("left", left, from_left, empty), *_slot("right", right, from_right, empty),
                       look("left-cord", "plugged in", tone="good" if from_left else "off"), look("right-cord", "plugged in", tone="good" if from_right else "off"),
                       look("alike", alike, tone="good" if alike == "yes" else "warn"), look("next", next_one, tone="good" if safe else "warn"), *cupboard],
                readouts=[readout("watts plugged into the server", f"{installed:,}"), readout("if one more dies", next_one)])


def simulate() -> list[IdeaState]:
    strong, second, right_kind = "spare-strong", "spare-strong-2", "spare-same"
    here = [look(strong, "here", tone="second"), look(second, "here", tone="second"), look(right_kind, "not here", tone="off")]
    in_slot = look(strong, "in the slot", tone="second")
    return number([
        step(L, SETUP, "Two boxes that feed one server", dict(
            novice="This is the back of a server. Two power supplies sit in two slots side by side, each with a cord of its own. They turn the current from the wall into what the server needs. The bar in each shows how hard it is working.",
            standard="The back of a server with two power supplies, each on its own cord. They share the load between them, and each has to be able to carry it alone.",
            expert="1+1 redundant PSUs, load-sharing."),
             when="on an ordinary day", lit=["server", "left-supply", "right-supply", "left-cord", "right-cord"],
             looks=[look("server", f"needs {DRAW} W"), look("left-supply", f"{FITTED:,} W", fill=0), look("right-supply", f"{FITTED:,} W", fill=0)],
             lines=[line(a, b) for s in ("left", "right") for a, b in ((f"{s}-cord", f"{s}-supply"), (f"{s}-supply", "server"))]),
        step(L, SETUP, "The rule, and the cupboard", dict(
            novice="There is a rule: the two must be alike, the same kind with the same number of watts. Next to the server stands a cupboard with spares. Two new supplies of 1,400 watts lie in it. They fit the slot, they come from Dell, and they "
                   "are stronger than what is in the server.",
            standard="Dell wants the two supplies to be of the same type and the same output. In the cupboard lie two spares of 1,400 W. They fit the slot, and they aren't the same as the two of 1,100 W in the server.",
            expert="Matched type and rating required. Stock on hand: 2 × 1,400 W, none at 1,100 W."),
             when="on the same day", lit=["alike", "cupboard", strong, second, right_kind], looks=[look("alike", "yes", tone="good"), *here]),
        _step("Two alike share the work", "Friday, 17:00", FITTED, FITTED, shares(FITTED, FITTED), dict(
            novice="Both supplies carry 450 watts, less than half of what each could give. That isn't waste. It is what makes it possible for one to take over the work of both.",
            standard="Each supply gives 450 W, 41% of its 1,100. If one dies, the other can carry all 900.", expert="450 W each, 41% load. N+1 intact."), lit=["alike", "next"], cupboard=here),
        _step("The right one dies", "Friday, 17:40", FITTED, None, shares(FITTED, None), dict(
            novice="The right supply dies. The left one takes over at once and gives all 900 watts. The server hasn't noticed anything. But there is nobody left now to catch it if the left one goes too. Somebody walks to the cupboard.",
            standard="The right supply dies, and the left one carries 900 W, 82% of what it can give. The server runs on. It has no second supply any more, so somebody goes to the cupboard.",
            expert="PSU 2 failed. PSU 1 at 82%, no redundancy."), empty="dead", lit=["next", "cupboard", strong], cupboard=here),
        _step("The stronger spare goes in, and turns off", "Friday, 18:05", FITTED, SPARE, shares(FITTED, SPARE), dict(
            novice="The new supply of 1,400 watts goes into the right slot, with its cord in. It blinks green five times and turns itself off. It isn't broken. It isn't like the other one, and so the server won't have it. There are supplies for "
                   "2,500 watts in the server now, and it is no safer than with one.",
            standard="The spare of 1,400 W is plugged in, blinks green five times and turns off. It doesn't match the one beside it. The server now holds 2,500 W of supplies and still runs on the left one alone.",
            expert="Mismatch: hot-added 1,400 W unit blinks 5 times and shuts off. 2,500 W installed, 1,100 W active, no redundancy."),
              lit=["alike", "next", "right-cord", strong], cupboard=[in_slot, look(second, "here", tone="second"), look(right_kind, "not here", tone="off")], lines=[line(strong, "right-supply", tone="second")], hold=5),
        _step("The old one comes out, to make a pair", "Friday, 18:20", None, SPARE, pull_the_left(FITTED, SPARE), dict(
            novice="Then somebody has an idea. If the new one doesn't match the old one, take the old one out and put in the second new one. The hand pulls the left supply, and the server is dark. The strong one beside it had its cord in all the "
                   "time, and it was turned off. Dell warns of exactly this.",
            standard="Somebody pulls the left supply to put in the second one of 1,400 W. That was the only one that gave anything, and the server goes dark. Dell's manual warns that swapping to make a pair can end in an unexpected shutdown.",
            expert="Survivor pulled while the mismatched unit is off: host down. Dell documents the risk of an unexpected shutdown."),
              lit=["next", second, "alike"], cupboard=[in_slot, look(second, "in the hand", tone="second"), look(right_kind, "not here", tone="off")], hold=4),
        _step("The right spare arrives", "Monday, 09:00, if nobody pulled anything", FITTED, FITTED, shares(FITTED, FITTED), dict(
            novice="The better story: on Friday they took the blinking one out again and ordered the right one. It comes on Monday, has the same 1,100 watts, and shares the work at once. The price was a weekend on one supply. And the two strong ones "
                   "can go in some day too, but only both together and with the server switched off.",
            standard="Had they left the old one alone, this would be Monday. A spare of 1,100 W goes in on the right and shares the load, and the server is safe again after a weekend on one supply. Moving to two of 1,400 W is possible as well, with the "
                     "server switched off first.",
            expert="Matched 1,100 W unit restores 1+1. Uprating to 1,400 W needs both units and a powered-off host."),
              lit=["alike", "next", right_kind], cupboard=[look(strong, "back here", tone="second"), look(second, "here", tone="second"), look(right_kind, "in the slot", tone="good")], lines=[line(right_kind, "right-supply", tone="good")]),
    ])


def _answer(spare: int, draw: int, what: str):
    if what == "off-first":
        watts, safe = shares(spare, spare, draw), survives(spare, spare, draw)
        said = f"After a planned stop two supplies of {spare:,} W share the work. " + ("If one dies, the other carries it." if safe else f"But one alone can't carry {draw:,} W, so the pair gives no safety.")
        return book(*watts), said, "good" if safe else "warn"
    if what == "pull-left":
        watts = pull_the_left(FITTED, spare, draw)
        if watts[2]:
            return book(*watts), f"The server is dark. The supply of {spare:,} W was plugged in and turned off.", "off"
        return book(*watts), "The server runs on the new supply alone. It is the same kind, so it was giving power already. There is no second one now.", "warn"
    watts = shares(FITTED, spare, draw)
    if watts[1]:
        return book(*watts), f"The two are alike and share the work. If one dies, the other carries {draw:,} W.", "good"
    return book(*watts), f"The supply of {spare:,} W blinks five times and turns off. The server runs on the old one alone, as before.", "warn"


WHAT_IF = what_if(
    "Reach into another cupboard",
    L(novice="The left supply has 1,100 watts and the right one has died. Choose the spare, how much the server needs, and what you do. Look for a spare that is so strong that the server takes it after all.",
      standard="One supply of 1,100 W is left. Choose the spare, the server's load and what is done with the old supply. The size of a spare that doesn't match never changes the result.",
      expert="Surviving unit 1,100 W; spare rating, load and procedure."),
    [("spare", "The spare from the cupboard", [("800 W", 800), ("1,100 W, the same kind", 1100), ("1,400 W", 1400), ("2,400 W", 2400)], 2),
     ("draw", "What the server needs", [("500 W", 500), ("900 W", 900), ("1,100 W", 1100)], 1),
     ("what", "What you do", [("Put it in and leave the old one", "leave"), ("Put it in and pull the old one", "pull-left"), ("Switch the server off, change both", "off-first")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Fitted, before the work begins",
    second="A spare from the cupboard",
    good="Gives power, or the server is safe",
    warn="Turned off, dark, or no second one",
    off="Gives nothing, or not there",
    ledger={"From the left supply": "good", "From the right supply": "good", "From nowhere": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
