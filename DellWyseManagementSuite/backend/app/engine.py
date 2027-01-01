"""A thousand thin clients, and which of six voices each of them obeys.

Every device hears the layers that say something about it, and the last one in
Dell's order wins. The ledger counts the devices by the layer that decided.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CALL_CENTRE, CALL_CENTRE_MIN, COMPANY_MIN, COMPANY_NEW_MIN, DEVICES, LAYERS, MANAGER_MIN, MANAGERS, RECEPTIONS
from .leveling import L

ACT_PHASE = "last-word"
ACT_TITLE = "Say it once for everyone, and count who listens"
INTRO = L(
    novice="A firm has a thousand small desk computers that keep nothing of their own. Even the time after which the screen locks is told to them from a central place. The company can say it, a "
           "department can say it, and one person can say it. Watch what happens when they disagree and the company changes its mind.",
    standard="Wyse Management Suite hands out settings in six layers, from the whole company down to one person. Where two layers differ, the nearest to the person wins. So a new rule at "
             "the top reaches only those who never got a rule of their own.",
    expert="WMS policy precedence: global, device group, device exception, user group, user exception, personalization. Lowest level wins.")


def decide(voices: dict[str, int | None]) -> str:
    """The layer that decides: the last in Dell's order that says anything."""
    return [layer for layer in LAYERS if layer in voices][-1]


def fleet(group: int, receptions: int, managers: int) -> list[tuple[str, ...]]:
    """For each device the layers that speak about it. Receptions are outside the group; managers sit in it in proportion."""
    inside = round(managers * group / DEVICES)
    rows = []
    for i in range(DEVICES):
        in_group = i >= DEVICES - group
        speak = ["company"]
        if in_group:
            speak.append("device-group")
        if i < receptions:
            speak.append("device-exception")
        if receptions <= i < receptions + managers - inside or (in_group and i >= DEVICES - inside):
            speak.append("user-exception")
        rows.append(tuple(speak))
    return rows


def count(group: int, receptions: int, managers: int) -> dict[str, int]:
    """Devices by the layer that has the last word on them."""
    out = dict.fromkeys(LAYERS, 0)
    for speak in fleet(group, receptions, managers):
        out[decide(dict.fromkeys(speak))] += 1
    return out


def book(by: dict[str, int]):
    return ledger("Who decides when a screen locks", "devices",
                  [("The company", by["company"]), ("A device's group", by["device-group"]), ("An exception", by["device-exception"] + by["user-exception"])],
                  "All devices", "arithmetic")


def _minutes(m: int | None) -> str:
    return "never locks" if m is None else f"{m} min"


_TONE = {"company": "on", "device-group": "second", "device-exception": "warn", "user-exception": "warn"}
_SHEET = {"company": "sheet-company", "device-group": "sheet-group", "device-exception": "sheet-device", "user-group": "sheet-users", "user-exception": "sheet-person", "personal": "sheet-own"}
#: One device to look at in each part of the firm, and what is said about it by nearness.
_SAMPLES = {"office": (), "call-centre": ("device-group",), "reception": ("device-exception",), "manager": ("user-exception",)}


def _step(label: str, when: str, company: int, group: int, receptions: int, managers: int, prose: dict[str, str], reached: str, hold: int = 3) -> dict:
    by = count(group, receptions, managers)
    says: dict[str, int | None] = {"company": company}
    if group:
        says["device-group"] = CALL_CENTRE_MIN
    if receptions:
        says["device-exception"] = None
    if managers:
        says["user-exception"] = MANAGER_MIN
    about = {"company": DEVICES, "device-group": group, "device-exception": receptions, "user-exception": managers}
    looks = []
    for layer, sheet in _SHEET.items():
        if layer in says:
            looks.append(look(sheet, f"{_minutes(says[layer])}, for {about[layer]:,}", tone=_TONE[layer], fill=max(0.02, about[layer] / DEVICES)))
        else:
            looks.append(look(sheet, "says nothing", tone="off", fill=0))
    lines = []
    for sample, near in _SAMPLES.items():
        winner = decide({"company": company, **{k: says[k] for k in near if k in says}})
        looks.append(look(sample, _minutes(says[winner]), tone=_TONE[winner]))
        if winner != "company" or sample == "office":
            lines.append(line(_SHEET[winner], sample, tone=_TONE[winner], weight=0.35))
    exceptions = by["device-exception"] + by["user-exception"]
    cells = [("on", round(by["company"] / 4)), ("second", DEVICES // 4 - round(by["company"] / 4) - round(exceptions / 4)), ("warn", round(exceptions / 4))]
    looks.append(look("field", reached, tone="on", cells=cells))
    lit = ["field", *[_SHEET[k] for k in says], *_SAMPLES]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(by),
                readouts=[readout("obey the company", f"{by['company']:,} of {DEVICES:,}"), readout("company's rule", _minutes(company)),
                          readout("have a rule nearer to them", str(DEVICES - by["company"]))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A thousand computers with nothing of their own", dict(
            novice="On the right are a thousand thin clients. A thin client is a small computer that only shows what a server elsewhere is doing. It has to be told everything, even how long "
                   "to wait before it locks its screen. One small square stands for four of them.",
            standard="A thousand thin clients, four to a square. A thin client holds next to nothing, so everything about it is a setting that comes from somewhere else. Take one of them: "
                     "after how many minutes the screen locks.",
            expert="1,000 thin clients, 4 per cell. Example setting: screen lock timeout."),
             when="before anything is set", lit=["field"], looks=[look("field", "1,000 devices", tone="off", cells=[("off", 250)])]),
        step(L, SETUP, "Six sheets of glass", dict(
            novice="On the left are six layers from which a setting can come. Think of six sheets of glass lying on each other, and of yourself lying under them and looking up. A sheet is clear "
                   "where it says nothing and colored where it does. You see the lowest colored one, because it is nearest to you.",
            standard="Six layers can speak about a setting, from the whole company at the top to one person at the bottom. Dell's guide puts it in one line: the lowest-level policy takes "
                     "precedence. A layer that says nothing lets the one above it through.",
            expert="Six policy levels. \"The lowest-level policy takes precedence.\" Unset inherits."),
             when="before anything is set", lit=list(_SHEET.values()), looks=[look(s, "says nothing", tone="off", fill=0) for s in _SHEET.values()]),
        _step("The company says ten minutes", "January", COMPANY_MIN, 0, 0, 0, dict(
            novice="The company says it once, on the top sheet: lock after ten minutes. All the other sheets are clear, so every one of the thousand devices sees it. That is the whole point of "
                   "the program. One sentence, and a thousand computers obey.",
            standard="One setting at the top, ten minutes, and nobody below has said anything else. All 1,000 devices take it from the company.",
            expert="Global 10 min, all 1,000 inherit."), "all hear the company"),
        _step("The call center wants two", "March", COMPANY_MIN, CALL_CENTRE, 0, 0, dict(
            novice="In the call center strangers walk past the desks, so three hundred screens there must lock after two minutes. This is said on the second sheet, for that group only. It "
                   "lies nearer to them than the company's sheet and hides it.",
            standard="The group of the 300 devices in the call center says two minutes. It lies nearer than the company's layer, so it wins there. The other 700 notice nothing.",
            expert="Device group override, 2 min, 300 devices."), "700 hear the company"),
        _step("Four screens that must never lock", "June", COMPANY_MIN, CALL_CENTRE, RECEPTIONS, 0, dict(
            novice="At the four receptions the screens show visitors the way. They must never lock. Somebody opens the page of each device and makes an exception. It takes a minute, and "
                   "by August nobody remembers it.",
            standard="Four screens at the receptions get an exception each: never lock. A dot beside the setting on those four pages shows that something above is being overridden. It has "
                     "to be looked for.",
            expert="4 device exceptions, lock disabled. Override marker on the device page."), "696 hear the company"),
        _step("The company changes its rule", "October", COMPANY_NEW_MIN, CALL_CENTRE, RECEPTIONS, 0, dict(
            novice="Security has had a fright. The new rule is five minutes, for everyone. It is typed in at the top and sent out. It changes 696 devices. The other 304 have a sheet nearer to "
                   "them and don't see it. Four of those still never lock, and somebody would have to go looking to find that out.",
            standard="Security lowers the company's figure to five and publishes it for all. It arrives at 696. For the 300 in the call center nothing changes, which does no harm. For the "
                     "four at the receptions nothing changes either, and they still never lock.",
            expert="Global to 5 min: 696 change, 304 overridden, 4 of them with no lock at all."), "the order reaches 696", hold=5),
        _step("Exceptions that walk about", "December", COMPANY_NEW_MIN, CALL_CENTRE, RECEPTIONS, MANAGERS, dict(
            novice="Ten managers don't like typing their password, and each gets an exception of thirty minutes. This one belongs to the person and not to a device. Wherever they sit down, that "
                   "screen now waits for half an hour. Today it is seven screens in the offices and three in the call center. Tomorrow it will be others.",
            standard="Ten managers get an exception of thirty minutes, tied to the person. It goes with them: today seven office devices and three in the call center, tomorrow others. Fourteen devices "
                     "now follow an exception, and the list of which ones is different every day.",
            expert="10 user exceptions, 30 min, roaming. 14 devices on exceptions, set changes daily."), "689 hear the company", hold=4),
    ])


def _answer(group: int, receptions: int, managers: int):
    by = count(group, receptions, managers)
    deaf = DEVICES - by["company"]
    if not deaf:
        return book(by), "Nobody has a rule of their own, so a new rule at the top reaches all 1,000 devices.", "good"
    loose = receptions + managers
    if not loose:
        return book(by), f"A new rule at the top reaches {by['company']}. The other {deaf} follow their group, which can be changed in one place.", "second"
    return (book(by), f"A new rule at the top reaches {by['company']} of 1,000. {loose} follow an exception, and to change those somebody has to find each of them.", "warn")


WHAT_IF = what_if(
    "Who hears the new rule?",
    L(novice="Choose how many devices are in the call center, how many have an exception of their own, and how many people have one. Then the company makes a new rule. Look for how many it "
             "reaches.",
      standard="Choose the size of the group and the number of exceptions. The answer is how far a new rule at the top gets. A group is one voice to change. An exception is one voice for "
               "each device or person.",
      expert="Reach of a global change by number of group overrides, device exceptions and user exceptions."),
    [("group", "Devices in a group with its own rule", [(str(n), n) for n in (0, 100, 300, 600)], 2),
     ("devices", "Devices with an exception", [(str(n), n) for n in (0, 4, 50, 200)], 1),
     ("people", "People with an exception", [(str(n), n) for n in (0, 10, 100)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Follows the whole company's rule",
    second="Follows the rule of its group",
    warn="Follows an exception",
    off="Says nothing, or nothing is set yet",
    ledger={"The company": "on", "A device's group": "second", "An exception": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
