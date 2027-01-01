"""Ten server faults in a year, by telephone or with a technician who comes to look first.

The ledger counts the faults that were settled with one visit at most, those that
took two, and those that were not put right. The hours of one's own people stand
beside it. The service gives the same figures everywhere; the telephone doesn't.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FAULTS, HOURS, HOURS_SERVICE, NEED_A_PART, REFUSED, STAYS_OPEN, WRONG_PART
from .leveling import L

ACT_PHASE = "look"
ACT_TITLE = "Ten faults a year, at head office and in a branch"
INTRO = L(
    novice="When a server fails, you usually ring up, and a voice asks you to look at lights, pull cables and swap parts. That takes hours, and at the end it is clear which part is broken. Some places have nobody who can do that. For them Dell sells a "
           "technician who comes and looks. Watch what this saves, and what it costs.",
    standard="Troubleshooting by telephone uses up the customer's time and finds the part. Onsite Diagnosis sends somebody to find it on the spot. That saves the hours and usually adds a visit. Whether that is a good bargain depends on who would have held the telephone.",
    expert="Remote triage plus one dispatch, versus onsite triage plus part dispatch.")


def by_phone(who: str, parts: int = NEED_A_PART) -> tuple[int, int, int]:
    """Faults settled with one visit at most, with two, and not at all, with ``who`` on the telephone."""
    small, large = STAYS_OPEN[who]
    left_small, left_large = min(small, FAULTS - parts), min(large, parts)
    two = min(WRONG_PART[who], parts - left_large)
    return FAULTS - left_small - left_large - two, two, left_small + left_large


def with_service(parts: int = NEED_A_PART, refused: int = 0) -> tuple[int, int, int]:
    """The same with Onsite Diagnosis: a fault that needs a part always takes a second visit."""
    return FAULTS - parts, parts - refused, refused


def own_hours(who: str, way: str) -> float:
    return FAULTS * (HOURS[who] if way == "phone" else HOURS_SERVICE)


def book(one: int, two: int, still: int):
    return ledger("Ten faults in a year", "faults", [("One visit at most", one), ("Two visits", two), ("Not put right", still)], "Faults", "arithmetic")


PLACES = {"expert": "head office", "assistant": "a branch"}
_MOST = max(HOURS.values()) * FAULTS


def _shared(who: str, way: str, row: tuple[int, int, int]):
    one, two, still = row
    h = own_hours(who, way)
    return [
        look("place", PLACES[who], tone="on"),
        look("faults", f"{one} once, {two} twice, {still} open", tone="warn" if still else "good", cells=[("good", one), ("second", two), ("warn", still)]),
        look("hours", f"{h:g} hours", tone="warn" if h == _MOST else "on" if way == "phone" else "good", fill=h / _MOST),
    ]


def _step(label: str, when: str, who: str, way: str, prose: dict[str, str], hold: int = 3, refused: int = 0) -> dict:
    row = by_phone(who) if way == "phone" else with_service(refused=refused)
    one, two, still = row
    if way == "phone":
        poor = who == "assistant"
        looks = [look("person", f"{HOURS[who]:g} h each", tone="warn" if poor else "on"), look("voice", "asks"), look("phone-part", "unsure" if poor else "known", tone="warn" if poor else "good"),
                 look("phone-visit", "part along"), look("phone-server", f"{still} stay down" if still else "all repaired", tone="warn" if still else "good")]
        lines = [line("voice", "person"), line("voice", "phone-part"), line("phone-part", "phone-visit"), line("phone-visit", "phone-server")]
        lit = ["phone", "person", "voice", "phone-part", "phone-visit", "phone-server"]
    else:
        looks = [look("nobody", "opens the door", tone="good"), look("first-visit", f"{refused} refused" if refused else "no part yet", tone="warn" if refused else "on"), look("service-part", "found, then sent", tone="second"),
                 look("second-visit", f"{two} times", tone="second"), look("service-server", f"{still} stay down" if still else "all repaired", tone="warn" if still else "good")]
        lines = [line("first-visit", "service-part"), line("service-part", "second-visit", tone="second"), line("second-visit", "service-server", tone="second")]
        lit = ["service", "nobody", "first-visit", "service-part", "second-visit", "service-server"]
    return step(L, ACT_PHASE, label, prose, when=when, lit=[*lit, "place", "faults", "hours"], looks=[*looks, *_shared(who, way, row)], lines=lines, hold=hold, book=book(*row),
                readouts=[readout("hours of your own people", f"{own_hours(who, way):g}"), readout("faults that took two visits", str(two))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A server fails", dict(
            novice="A server is a computer that many people depend on. When it fails, the work stops. In this story ten things go wrong in a year. Seven of them need a new part, and three can be settled without one, by a loose cable pushed back in for example.",
            standard="The story has ten faults in a year. Seven need a part, and three don't. The ten squares below will show how each one ends.",
            expert="10 incidents a year, 7 with a part dispatch."),
             when="any morning", lit=["phone-server", "service-server", "faults"], looks=[look("phone-server", "down", tone="warn"), look("service-server", "down", tone="warn"), look("faults", "ten to come", tone="off")]),
        step(L, SETUP, "Two ways to find out what is broken", dict(
            novice="On the left is the usual way. Somebody kneels in front of the server with a telephone, and a voice tells them what to try. On the right is the other way. Nobody has to know anything, for a technician comes and looks. "
                   "Both ways have to find out which part is broken. They only do it in a different order.",
            standard="Left: find the fault by telephone, then send a technician with the part. Right: send a technician to find the fault, then order the part. Onsite Diagnosis is the right-hand one, an addition to a ProSupport contract.",
            expert="Left: remote triage, dispatch with part. Right: onsite triage, part, return visit."),
             when="the same morning", lit=["phone", "person", "voice", "service", "nobody", "first-visit"], looks=[look("person", "kneels"), look("voice", "asks"), look("nobody", "opens the door", tone="good"), look("first-visit", "looks")],
             lines=[line("voice", "person")]),
        _step("Head office, with an expert on the telephone", "a year at head office", "expert", "phone", dict(
            novice="At head office somebody knows the server well. They spend two hours on the telephone each time. After that the right part is known, and the technician comes once and has it in the bag. Only once in the year was it the wrong part.",
            standard="An expert finds the fault with Dell in two hours. Nine of ten faults need one visit at most, and one takes two because the first part was the wrong one. Price: 20 hours of an expert's time.",
            expert="Skilled hands: 9 / 1 / 0, 20 staff hours.")),
        _step("Head office buys the service", "the year after", "expert", "service", dict(
            novice="Head office tries the other way. Now a technician comes, looks, and has no part along, since nobody could know which one. It is ordered, and they come again. The expert has saved 17 and a half hours. But seven faults now take two visits, and the "
                   "server is down for longer each time.",
            standard="With the service every fault that needs a part takes a second visit: seven in place of one. The expert saves 17.5 hours, and the server waits longer. For head office that is a step back.",
            expert="3 / 7 / 0, 2.5 staff hours. Six more return visits, longer outages.")),
        _step("A branch, with a shop assistant on the telephone", "a year in the branch", "assistant", "phone", dict(
            novice="In the branch the server stands under the stairs, and the only person there sells shoes. They are asked to swap two memory modules and don't know what those are. Each call takes four hours. Three times the wrong part is sent, and two faults are "
                   "never put right.",
            standard="In a branch without anybody who knows servers, the call takes four hours. In three cases the first part is the wrong one, and two faults stay open. The assistant has spent 40 hours on it, and the shop was closed or badly served for as long.",
            expert="Unskilled hands: 5 / 3 / 2, 40 staff hours."), hold=4),
        _step("The branch buys the service", "the year after", "assistant", "service", dict(
            novice="Now the assistant rings up, says that it doesn't work, and opens the door when somebody comes. That takes a quarter of an hour. The technician still has to come twice for a part. But everything is put right in the end, and nobody has to kneel "
                   "under the stairs. The figures are the same as at head office. There they were a step back, and here they are a rescue.",
            standard="The branch gets exactly the figures that head office got: three faults with one visit, seven with two, none open, 2.5 hours. There it was a step back. Here two more faults are put right, and 37.5 hours are saved. The figures don't say which it is. The place does.",
            expert="Same 3 / 7 / 0 and 2.5 h as HQ. Against 5 / 3 / 2 and 40 h it wins."), hold=5),
        _step("The branch calls for every trifle", "a third year", "assistant", "service", dict(
            novice="It is so comfortable that the branch now rings up for everything, a forgotten password included. Dell's contract allows it to say no if somebody calls too often, and that is what happens. Four real faults are turned away with the rest.",
            standard="The contract lets Dell refuse if it believes that a customer overuses the service. In this year four real faults are refused after many small calls, and they stay open. The hours count only the ten faults. Without a repair contract the parts wouldn't be free either.",
            expert="Overuse clause: 4 refused, 3 / 3 / 4. Parts need an active onsite contract."), refused=REFUSED, hold=4),
    ])


def _plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _answer(who: str, way: str, parts: int):
    phone, service = by_phone(who, parts), with_service(parts)
    hours = own_hours(who, way)
    if way == "phone":
        one, two, still = phone
        end = f"{_plural(still, 'fault is', 'faults are')} never put right" if still else "everything is put right"
        return book(*phone), f"By telephone {end}, {_plural(two, 'takes', 'take')} two visits, and your own people spend {hours:g} hours.", "warn" if still else "good"
    saved = own_hours(who, "phone") - hours
    more = service[1] - phone[1]
    rest = "no more second visits than by telephone" if more <= 0 else f"{_plural(more, 'more second visit', 'more second visits')}"
    gain = f" and puts right {_plural(phone[2], 'more fault', 'more faults')}" if phone[2] else ""
    return book(*service), f"The service saves {saved:g} hours{gain}, for {rest}.", "good" if phone[2] or more <= 0 else "second"


WHAT_IF = what_if(
    "Who holds the telephone?",
    L(novice="Choose who is on the spot, which way you take, and how many of the ten faults need a new part. With the service it makes no difference who is there. By telephone it makes all the difference.",
      standard="Choose who is on the spot, the way and the number of faults that need a part. The fewer parts are needed, the less the service costs in second visits.",
      expert="Skill, channel, share of part faults."),
    [("who", "On the spot is", [("an expert", "expert"), ("a shop assistant", "assistant")], 1),
     ("way", "The way", [("by telephone", "phone"), ("Onsite Diagnosis", "service")], 0),
     ("parts", "Faults that need a part, of 10", [(str(n), n) for n in (1, 3, 5, 7, 9)], 3)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Calls, first visits and your own hours",
    second="A second visit, and the part for it",
    good="Put right, or little work for your people",
    warn="Left broken, or too much asked of somebody",
    off="Still to come",
    ledger={"One visit at most": "good", "Two visits": "second", "Not put right": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
