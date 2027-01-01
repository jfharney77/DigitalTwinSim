"""One night of 1,700 messages, folded twice by a rule that somebody wrote.

The night is a fixed list of alerts, each with a region, a service, a minute and
the number of messages behind it. ``fold`` is the rule of the makers' example:
alike enough in every chosen field, and close enough in time. It never looks at
which trouble an alert really belongs to; only the counting afterwards does.
"""

from __future__ import annotations

from collections import Counter
from typing import NamedTuple

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ALERTS, MESSAGES, REGION_LIKENESS, SHOWN_ALERTS, SHOWN_EVENTS, WINDOW_MAX_MIN, WINDOW_MIN
from .leveling import L

ACT_PHASE = "fold"
ACT_TITLE = "Fold the night's messages, and change the rule"
INTRO = L(
    novice="When something important breaks in a computer hall, everything that depends on it complains, again and again. The person on duty gets 1,700 messages about three troubles. This service folds the messages "
           "together until few are left. Watch what happens when the rule for folding is made stricter, and when it is made looser.",
    standard="The service folds messages twice. The same message about the same part becomes one alert with a counter, and alerts that are alike and close in time become one incident, a ticket. Here a night of 1,700 messages is "
             "folded by three versions of the rule.",
    expert="Deduplication on source, class and check, then correlation on field similarity within a time window. 1,700 to 29 to 3, and what a bad definition does.")


class Alert(NamedTuple):
    trouble: str      # the truth, which the rule cannot read
    source: str
    check: str
    region: str
    service: str
    minute: int
    messages: int


SOURCES = ("cloudwatch", "own-scripts", "sensu")
#: name, regions as its teams spell them, service, first minute, minutes between alerts, alerts, messages
_TROUBLES = [("sign-in", ("us-east-2", "us-east2"), "sign-in", 0, 6, SHOWN_ALERTS, SHOWN_EVENTS),
             ("shop", ("us-west-1",), "web-shop", 5, 5, 11, 900),
             ("mail", ("us-west-1",), "mail", 20, 5, 8, 631)]
TROUBLES = len(_TROUBLES)


def _share(total: int, parts: int) -> list[int]:
    """``total`` messages over ``parts`` alerts, the first ones the noisiest."""
    weights = range(parts, 0, -1)
    whole = [total * w // sum(weights) for w in weights]
    return [n + (i < total - sum(whole)) for i, n in enumerate(whole)]


#: The sign-in goes quiet for a while in the middle, so a short window loses it.
PAUSE_MIN = 8
NIGHT = [Alert(name, SOURCES[i % 3], f"{name}-check-{i + 1}", regions[(i % 5 > 2) * (len(regions) - 1)], service, start + gap * i + PAUSE_MIN * (name == "sign-in" and i > 4), n)
         for name, regions, service, start, gap, alerts, total in _TROUBLES for i, n in enumerate(_share(total, alerts))]


def messages() -> list[tuple[str, str, str]]:
    """Every message of the night, as the three fields that decide whether two are the same."""
    return [(a.source, a.service, a.check) for a in NIGHT for _ in range(a.messages)]


def deduplicate(found: list[tuple[str, str, str]]) -> Counter:
    """The first fold: one alert for each different message, with its counter."""
    return Counter(found)


def likeness(a: str, b: str) -> int:
    """Percent of letters that need no change to turn one name into the other."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        last, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + (x != y))
    return round(100 * (1 - row[-1] / max(len(a), len(b))))


def fold(region: int = REGION_LIKENESS, service: bool = True, window: int = WINDOW_MIN) -> list[list[Alert]]:
    """The second fold. ``region`` is the likeness asked for, 0 to leave regions out; ``service`` asks for the same service."""
    tickets: list[dict] = []
    for a in sorted(NIGHT, key=lambda x: x.minute):
        for t in tickets:
            first = t["alerts"][0]
            if a.minute <= t["until"] and likeness(first.region, a.region) >= region and (not service or first.service == a.service):
                t["alerts"].append(a)
                if a.minute > t["until"] - window / 2:
                    t["until"] = min(a.minute + window / 2, first.minute + WINDOW_MAX_MIN) if a.minute + window / 2 > t["until"] else t["until"]
                break
        else:
            tickets.append(dict(alerts=[a], until=a.minute + window))
    return [t["alerts"] for t in tickets]


def mixed(tickets: list[list[Alert]]) -> int:
    """Tickets that hold more than one trouble."""
    return sum(len({a.trouble for a in t}) > 1 for t in tickets)


def book(to_open: int):
    return ledger("The night's messages", "messages", [("Things to open", to_open), ("Folded away inside them", MESSAGES - to_open)], "Messages that night", "arithmetic")


#: One small square stands for this many messages.
SQUARE = 5
#: Which colour a trouble has everywhere on the map.
_TONE = {"sign-in": "on", "shop": "second", "mail": "good"}
_DOTS = [(_TONE[name], round(total / SQUARE)) for name, *_, total in _TROUBLES]


def _rule(region: int, service: bool, window: int = WINDOW_MIN):
    return [look("rule-region", f"{region}% alike", tone="on" if region == REGION_LIKENESS else "warn", fill=region / 100),
            look("rule-service", "the same" if service else "left out", tone="on" if service else "warn"),
            look("rule-window", f"{window} min", tone="on")]


def _tickets(tickets: list[list[Alert]], closed: int | None = None):
    looks = []
    for i in range(4):
        if i >= len(tickets):
            looks.append(look(f"ticket-{i + 1}", "none", tone="off"))
            continue
        inside = [name for name, *_ in _TROUBLES if any(a.trouble == name for a in tickets[i])]
        if i == closed:
            looks.append(look(f"ticket-{i + 1}", "closed", tone="off"))
        elif len(inside) > 1:
            looks.append(look(f"ticket-{i + 1}", f"{len(inside)} troubles", tone="warn"))
        else:
            looks.append(look(f"ticket-{i + 1}", f"{len(tickets[i])} alerts", tone=_TONE[inside[0]]))
    return looks


def _duty(to_open: int):
    return look("on-duty", f"{to_open:,}", tone="warn")


_FLOW = [*(line(s, "messages", tone="on", weight=0.3) for s in ("source-1", "source-2", "source-3"))]
_FIRST = [line("messages", "gate-1", weight=0.8), line("gate-1", "alerts", weight=0.4)]
_ALERTS_LOOK = look("alerts", f"{ALERTS} alerts", tone="on", cells=[(_TONE[name], n) for name, *_, n, _ in _TROUBLES])
_MESSAGES_LOOK = look("messages", f"{MESSAGES:,}", tone="on", cells=_DOTS)
_REAL = look("troubles", f"{TROUBLES} real troubles", tone="on", cells=[(t, 1) for t in _TONE.values()])


def _folded(label: str, when: str, prose: dict[str, str], region: int = REGION_LIKENESS, service: bool = True, closed: int | None = None, hold: int = 3,
            real=_REAL) -> dict:
    tickets = fold(region, service)
    n = len(tickets)
    lines = [*_FIRST, line("alerts", "gate-2", weight=0.4), line("rule", "gate-2", tone="warn" if (region, service) != (REGION_LIKENESS, True) else "on", weight=0.2)]
    for i, t in enumerate(tickets):
        if i != closed:
            tone = _TONE[t[0].trouble] if len({a.trouble for a in t}) == 1 else "warn"
            lines.append(line("gate-2", f"ticket-{i + 1}", tone=tone, weight=len(t) / ALERTS))
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, lines=lines, book=book(n),
                lit=["messages", "gate-1", "alerts", "gate-2", "rule", "on-duty", "troubles", *[f"ticket-{i + 1}" for i in range(n)]],
                looks=[_MESSAGES_LOOK, _ALERTS_LOOK, look("gate-1", "1,700 to 29"), look("gate-2", f"29 to {n}", tone="warn" if n != TROUBLES else "on"), *_rule(region, service), *_tickets(tickets, closed), real, _duty(n)],
                readouts=[readout("tickets", str(n)), readout("real troubles", str(TROUBLES)), readout("tickets with two troubles in them", str(mixed(tickets)))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Three troubles, and three tools that watch", dict(
            novice="It is night, and in a company's computers three things have gone wrong: people can't sign in, the web shop is slow, and mail is stuck. Three watching programs notice it. Each has its own way of saying so. In the "
                   "drawing yellow stands for the first trouble, blue for the second and green for the third, all the way through. A frame around a block "
                   "only shows what the step is about.",
            standard="Three troubles in one night: the sign-in fails, the web shop is slow, the mail service is stuck. Three monitoring tools report what they see. Yellow, blue and green stand for the three troubles in every square on the map. Frames only show what a step is about.",
            expert="Three root causes, three monitoring sources. Colour is ground truth: yellow sign-in, blue shop, green mail."),
             when="01:00", lit=["source-1", "source-2", "source-3", "troubles"], looks=[_REAL, *(look(f"source-{i}", "reports", tone="on") for i in (1, 2, 3))]),
        step(L, SETUP, "A rule that somebody wrote", dict(
            novice="At the bottom is the rule by which the service will put things together. A person wrote it. Two alerts belong together when the names of their places look three quarters alike, when they are about the same service, and when "
                   "they come within 65 minutes. The rule can't see the colours. It only compares words and times.",
            standard="The rule is the one from the makers' example. The region has to be 75% alike, the service has to be the same, and alerts join within 65 minutes. The rule compares words and times. It doesn't know the real troubles.",
            expert="Correlation definition: region ≥ 75%, service 100%, 65-minute window. No access to ground truth."),
             when="written last spring", lit=["rule", "rule-region", "rule-service", "rule-window", "gate-2"], looks=_rule(REGION_LIKENESS, True)),
        step(L, ACT_PHASE, "Nothing is folded", dict(
            novice="Without the service, every message lands with the person on duty. There are 1,700 of them, and each small square stands for five. Somebody would have to read them all to find out that there are three troubles.",
            standard="1,700 messages, and nothing is put together. One square stands for five. The person on duty has 1,700 things to open and three things to mend.",
            expert="1,700 raw events, 1,700 notifications."),
             when="by 02:00", lit=["source-1", "source-2", "source-3", "messages", "on-duty", "troubles"], lines=_FLOW, book=book(MESSAGES),
             looks=[_MESSAGES_LOOK, _REAL, _duty(MESSAGES), *(look(f"source-{i}", "reports", tone="on") for i in (1, 2, 3))],
             readouts=[readout("tickets", "none"), readout("real troubles", str(TROUBLES)), readout("tickets with two troubles in them", "0")]),
        step(L, ACT_PHASE, "The same message counts once", dict(
            novice="The first fold is easy. If the same tool says the same thing about the same part again, it is no news. It becomes one alert with a counter beside it. That leaves 29 alerts of the 1,700 messages, and nothing has been guessed.",
            standard="Messages with the same source, class and check become one alert that counts them. 29 are left. This fold needs no judgment, because the match has to be complete.",
            expert="Deduplication on source, class, check: 29 alerts. Exact match, no judgment."),
             when="first fold", lit=["messages", "gate-1", "alerts", "on-duty", "troubles"], lines=_FIRST, book=book(ALERTS),
             looks=[_MESSAGES_LOOK, _ALERTS_LOOK, look("gate-1", "1,700 to 29"), _REAL, _duty(ALERTS)],
             readouts=[readout("tickets", "none"), readout("real troubles", str(TROUBLES)), readout("tickets with two troubles in them", "0")]),
        _folded("Alike and close in time", "second fold", dict(
            novice="The second fold follows the rule. Alerts about the same service, in places with nearly the same name, within the same hour, go into one ticket. Three tickets are left, one for each trouble. The person on duty opens three things and mends three "
                   "things.",
            standard="Alerts that fit the rule go into one incident. Three are left, and each holds one trouble. One team writes \"us-east2\" and another \"us-east-2\", and at 75% that is alike enough.",
            expert="Correlation at 75% region and exact service: 3 incidents, one per root cause."), hold=4),
        _folded("A stricter rule", "after a change to the rule", dict(
            novice="Somebody wants to be exact and asks for places that are spelled the same. One team leaves out a hyphen, and now its alerts get a ticket of their own. There are four tickets for three troubles. Two people may work on the "
                   "same thing for a while, until they talk to each other.",
            standard="The region now has to match completely. \"us-east2\" and \"us-east-2\" part ways, and the sign-in trouble gets two tickets. Four for three: some work is done twice, and nothing is overlooked.",
            expert="Region at 100%: \"us-east2\" splits off. 4 incidents, duplicate effort, no miss."), region=100),
        _folded("A looser rule", "after another change", dict(
            novice="Now the rule goes the other way and no longer asks about the service. The slow shop and the stuck mail are in the same place in the same hour, so they land in one ticket. There are only two tickets left. The number has never looked better, and it is wrong.",
            standard="The service is left out of the rule. The shop and the mail share a region and an hour, and they go into one ticket. Two tickets for three troubles. By the ledger this is the best result of the night.",
            expert="Service dropped from the definition: shop and mail collapse on region. 2 incidents, one of them mixed."), service=False, hold=5),
        _folded("The ticket is closed", "04:30", dict(
            novice="The shop is mended first. The ticket says shop, so it is closed. The mail is still stuck, and nobody has a ticket for it. It will be found in the morning, by the people who miss their mail. A ticket too many only costs some work. This "
                   "missing one costs the rest of the night.",
            standard="The shop is mended and the shared ticket is closed. The mail trouble was in it too, and now it has no ticket. The number of things to open has not changed. The person on duty is no longer told that one trouble is left.",
            expert="Incident resolved on the first fix; the mail fault is still live and untracked."), service=False, closed=1, hold=4,
            real=look("troubles", "1 goes on unseen", tone="warn", cells=[("on", 1), ("off", 1), ("warn", 1)])),
    ])


def _answer(region: int, service: bool, window: int):
    tickets = fold(region, service, window)
    n, bad = len(tickets), mixed(tickets)
    named = f"{n} ticket{'' if n == 1 else 's'} for {TROUBLES} troubles"
    if bad:
        most = max(len({a.trouble for a in t}) for t in tickets)
        said, tone = f"{named}, and {'it' if n == 1 else 'one of them'} holds {most} different troubles.", "warn"
    elif n == TROUBLES:
        said, tone = f"{named}, one for each.", "good"
    else:
        said, tone = f"{named}. No trouble is hidden, and {n - TROUBLES} ticket{' is' if n - TROUBLES == 1 else 's are'} double work.", "second"
    return book(n), said, tone


WHAT_IF = what_if(
    "Write the rule yourself",
    L(novice="Choose how alike the places must be, whether the service has to be the same, and how long alerts can join. There are three real troubles. Look for a rule that gives three tickets, and then for one that gives fewer.",
      standard="Choose the likeness, the service and the time. The night has three real troubles, which the rule cannot see. Making any of the three looser never gives more tickets, and below three every result hides something. A count of three can be wrong, too.",
      expert="Tune the correlation definition against a labelled night. Under-correlation duplicates work; over-correlation hides a fault."),
    [("region", "How alike the regions must be", [("100%", 100), ("75%", 75), ("50%", 50), ("Not compared", 0)], 1), ("service", "The service", [("Has to be the same", True), ("Not compared", False)], 0),
     ("window", "Alerts can join for", [("15 minutes", 15), ("30 minutes", 30), ("65 minutes", WINDOW_MIN)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The sign-in trouble, or a part at work",
    second="The trouble in the web shop",
    good="The trouble with the mail",
    warn="For a person to open, or a rule gone wrong",
    off="Folded into something else, or not there",
    ledger={"Things to open": "warn", "Folded away inside them": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
