"""A month of broken laptops and two ways to get the parts: a call that asks, and a form that does not.

The ledger splits the 100 faults into those cured by the first part, those that
need a second one and those that cannot go by form. Hours come from 27 and 3
minutes and from how many faults take each road.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CALL_MIN, CAUGHT_BY_QUESTIONS, FAMILIAR, FAULTS, FORM_MIN, NOT_COVERED, ODD_GUESSED_RIGHT, RULE_RIGHT
from .leveling import L

ACT_PHASE = "dispatch"
ACT_TITLE = "Send the same 100 faults down different roads"
INTRO = L(
    novice="When a laptop at work breaks, the company's help desk asks Dell for a new part. It can ring up and answer questions, or fill in a short form on a website called TechDirect. The form is much quicker, "
           "because it asks for no proof. Watch what that saves in a month, and what it costs.",
    standard="A call to Dell takes 27 minutes on average, by Dell's own count, and a form in TechDirect takes up to three. The form is quick because it takes your word for what is broken. The questions on the telephone "
             "are slow, and they catch wrong guesses.",
    expert="Self-dispatch: 3 min against 27, minus the diagnostic filter. Route by familiarity.")


def wrong_parts(familiar: int, by_form: str, faults: int = FAULTS) -> int:
    """Faults whose first part is the wrong one. ``by_form`` is "all", "none" or "familiar"."""
    guessed_wrong = (faults - familiar) * (1 - ODD_GUESSED_RIGHT)
    return round(guessed_wrong if by_form == "all" else guessed_wrong * (1 - CAUGHT_BY_QUESTIONS))


def forms(familiar: int, by_form: str, faults: int = FAULTS) -> int:
    return {"all": faults, "none": 0, "familiar": familiar}[by_form]


def hours(by_form: int, by_call: int, call_min: int = CALL_MIN) -> float:
    return round((by_form * FORM_MIN + by_call * call_min) / 60, 6)


def book(first: int, second: int, other: int = 0):
    return ledger("What becomes of the faults", "faults", [("Cured by the first part", first), ("Back for a second part", second), ("Not allowed by form", other)], "In a month", "arithmetic")


def _step(label: str, when: str, form: int, call: int, second: int, prose: dict[str, str], *, other: int = 0, program: int = 0, course: str = "passed", questions: str = "asked", said: str = "", hold: int = 3) -> dict:
    first = FAULTS - second - other
    spent = hours(form, call)
    looks = [
        look("faults", said or f"{first} cured at once", tone="warn" if second >= 10 else "good", cells=[("good", first), ("warn", second), ("second", other)]),
        look("ring-up", f"{call} calls" if call else "no calls", tone="second" if call else "off"),
        look("questions", questions if call else "not asked", tone="second" if call else "off"),
        look("try-this", "tried" if call else "skipped", tone="second" if call else "off"),
        look("course", course if form else "not used", tone="on" if form else "off"),
        look("form", f"{form} forms" if form else "no forms", tone="on" if form else "off"),
        look("program", f"{program} orders" if program else "not used", tone="on" if program else "off"),
        look("van", f"{second} wrong" if second else "all right", tone="warn" if second >= 10 else "good"),
        look("second-part", f"{second} wait at least a day longer", tone="warn"),
        look("hours", f"{spent:g} hours" if spent else "no hours", tone="warn" if spent > 40 else "good", fill=spent / hours(0, FAULTS)),
    ]
    lines = []
    if call:
        w = call / FAULTS
        lines += [line(a, b, tone="second", weight=w) for a, b in (("faults", "ring-up"), ("ring-up", "questions"), ("questions", "try-this"), ("try-this", "van"))]
    if form:
        w = form / FAULTS
        lines += [line(a, b, tone="on", weight=w) for a, b in (("faults", "course"), ("course", "form"), ("form", "van"))]
    if program:
        lines += [line(a, b, tone="on", weight=program / FAULTS) for a, b in (("faults", "program"), ("program", "van"))]
    lines += [line(a, b, tone="warn", weight=second / FAULTS) for a, b in (("van", "second-part"), ("second-part", "faults"))]
    return step(L, ACT_PHASE, label, prose, when=when, lit=[k.region_id for k in looks if k.tone != "off"], looks=looks, lines=lines, hold=hold, book=book(first, second, other),
                readouts=[readout("hours of the help desk", f"{spent:g}"), readout("faults that wait for a second part", str(second))])


def simulate() -> list[IdeaState]:
    odd = FAULTS - FAMILIAR
    return number([
        step(L, SETUP, "A hundred faults in a month", dict(
            novice="A large company has thousands of laptops, and every month about a hundred break. Each square is one of them. The company's help desk has to find out what is wrong and get the right part from Dell.",
            standard="Each cell is a broken laptop. The company's own help desk looks at it and asks Dell for a part. The laptops are in warranty, so the part itself costs nothing.", expert="100 in-warranty incidents a month, handled by an internal desk."),
             when="every month", lit=["faults"], looks=[look("faults", "100 broken", tone="on", cells=[("on", FAULTS)])]),
        step(L, SETUP, "The road over the telephone", dict(
            novice="The first way is to ring Dell. Somebody there asks for the number on the laptop, asks what it does, and has you try a few things. If they agree that a part is broken, they send it.",
            standard="On a call Dell asks for the laptop's number, goes through its questions and has you try a few things. Then it decides whether a part is sent. By its own count that takes 27 minutes on average.",
            expert="Phone support: entitlement, scripted diagnosis, dispatch. 27 min mean."),
             when="27 minutes", lit=["ring-up", "questions", "try-this", "van"], looks=[look("ring-up", "the number", tone="second"), look("questions", "what's wrong?", tone="second"), look("try-this", "restart it", tone="second"), look("van", "brings it", tone="good")],
             lines=[line(a, b, tone="second") for a, b in (("ring-up", "questions"), ("questions", "try-this"), ("try-this", "van"))]),
        step(L, SETUP, "The road with the form", dict(
            novice="The second way is TechDirect, a website. Whoever uses it takes a free course and passes it, once. After that they write down which part they need, and it is sent. Nobody asks whether they are right.",
            standard="In TechDirect a technician who has passed Dell's free course fills in a form and names the part. That takes up to three minutes. Dell takes the technician's word for it.",
            expert="Self-dispatch: certification once, then parts on request. Up to 3 min, no diagnosis by Dell."),
             when="3 minutes", lit=["course", "form", "van"], looks=[look("course", "once, free", tone="on"), look("form", "which part?", tone="on"), look("van", "brings it", tone="good")],
             lines=[line("course", "form", tone="on"), line("form", "van", tone="on")]),
        _step("Everything by telephone", "January", 0, FAULTS, wrong_parts(FAMILIAR, "none"), dict(
            novice="In January the help desk rings up for all hundred. That is 45 hours on the telephone, more than a working week for one person. But the questions do their work: only three laptops get the wrong part.",
            standard="100 calls of 27 minutes are 45 hours. The questions catch most wrong guesses, so 97 laptops are cured by the first part and three need a second.", expert="100 calls: 45 h, 3 repeat dispatches."),),
        _step("Everything by form", "February", FAULTS, 0, wrong_parts(FAMILIAR, "all"), dict(
            novice="In February they use only the form. The whole month takes five hours, and forty are saved. But now ten laptops get the wrong part. Each of those goes back to the start, waits for a second part, and somebody "
                   "goes without a laptop for at least a day longer.",
            standard="100 forms of three minutes are five hours. But nobody asks any more, and the help desk's guess is wrong in ten cases. Ten laptops get a part they did not need, and wait for the right one.",
            expert="100 forms: 5 h, 10 repeat dispatches."), said="10 come back", hold=4),
        _step("What you know by form, the rest by telephone", "March", FAMILIAR, odd, wrong_parts(FAMILIAR, "familiar"), dict(
            novice="In March the help desk keeps a list. Eighty faults are old friends, like the fan that rattles in one model. Those go by form. The twenty that nobody has seen before go by telephone. It takes thirteen hours, and "
                   "only three parts are wrong, as few as in January.",
            standard="The help desk keeps a list of faults it has seen before. Those 80 go by form, and the 20 odd ones by telephone. That is 13 hours, with three wrong parts: nearly the speed of the form with the care of the call.",
            expert="80 familiar by form, 20 by phone: 13 h, 3 repeats."), hold=5),
        _step("Five that the form refuses", "April", FAMILIAR, odd, wrong_parts(FAMILIAR, "familiar"), dict(
            novice="In April five of the faults are in a storage box, and TechDirect does not send parts for those. They are the blue squares, and they always go by telephone. So however good the help desk gets, it has to keep the "
                   "telephone.",
            standard="Five of April's faults are on storage, which Dell mostly leaves out of the form. They go by telephone whatever the help desk knows. Laptops, desktops and most servers are covered while their warranty lasts.",
            expert="5 on storage: not self-dispatch eligible, phone only."), other=NOT_COVERED, said="5 only by phone"),
        _step("A program orders the parts", "August", 0, 0, FAULTS - RULE_RIGHT, dict(
            novice="In August a program orders the parts by itself, and nobody spends a minute on it. Somebody has told it that a loud fan is a broken fan. Then comes a hot week, and every fan is loud. Forty laptops get a new fan "
                   "that they did not need. The last person who would have wondered has been taken out.",
            standard="TechDirect also takes orders from a program. Here a monitoring rule orders a fan whenever one runs fast. In a hot week that is 40 needless fans. It costs the help desk no time, and the time comes back as "
                     "second orders.",
            expert="API-driven dispatch with a poor rule: 0 h, 40 false orders."), program=FAULTS, said="40 come back", hold=4),
    ])


def _answer(familiar: int, by_form: str, call_min: int):
    second = wrong_parts(familiar, by_form)
    sent = forms(familiar, by_form)
    spent = hours(sent, FAULTS - sent, call_min)
    wait = "nobody waits for a second part" if not second else f"{second} laptops wait for a second part"
    tone = "warn" if second >= 10 else "second" if spent > 20 else "good"
    return book(FAULTS - second, second), f"The help desk spends {spent:.0f} hours, and {wait}.", tone


WHAT_IF = what_if(
    "Your own help desk",
    L(novice="Choose how many of the hundred faults your help desk has seen before, and which road they take. Try to get few hours and few wrong parts at the same time.",
      standard="Choose how many faults are familiar, which of them go by form, and how long a call takes. Half of the unfamiliar ones are guessed wrong here, and a call catches seven of ten of those.",
      expert="Familiarity, routing rule and call length against hours and repeat dispatches."),
    [("familiar", "Faults you have seen before", [(f"{n} of 100", n) for n in (0, 20, 40, 60, 80, 100)], 4),
     ("road", "What goes by form", [("everything", "all"), ("nothing", "none"), ("only what you know", "familiar")], 0),
     ("call", "How long a call takes", [("10 minutes", 10), ("27 minutes, Dell's average", 27), ("45 minutes", 45)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Broken laptops, and orders without a call",
    second="By telephone",
    good="Cured by the first part, or quick",
    warn="The wrong part, or hours lost",
    ledger={"Cured by the first part": "good", "Back for a second part": "warn", "Not allowed by form": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
