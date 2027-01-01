"""480 minutes of a day, a cable, a radio, and a rule in the BIOS that looks only at the cable.

The ledger splits the day into minutes on the cable alone, on the radio alone,
on both and on neither. The rule asks whether a cable is in. It doesn't ask
where the cable leads.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DAY, DEAD, DESK
from .leveling import L

ACT_PHASE = "one-foot"
ACT_TITLE = "Follow one laptop through a day, with and without the rule"
INTRO = L(
    novice="A laptop on a desk can be in two networks at once: in the company's by its cable, and in any other by its radio. People who look after networks don't like that. Dell laptops have a setting that turns the radio off as soon as a "
           "cable is in, and on again when it is pulled out. Watch how well that works, and what it can't see.",
    standard="Wireless Radio Control is a setting in the BIOS of Dell laptops: with a network cable in, Wi-Fi and mobile radio are off. Nobody has to think of it. It goes by the cable, and it doesn't ask whether there is a network at the "
             "other end.",
    expert="BIOS-level LAN/WLAN switching: radios disabled on wired connection, including through a dock. No test of reachability.")

#: Minutes: on the cable alone, on the radio alone, on both, on neither.
Parts = tuple[int, int, int, int]


def day(rule: str, desk: int, dead: int = 0) -> Parts:
    """A day with ``desk`` minutes on a cable, the last ``dead`` of them on one that leads nowhere.

    ``rule`` is off, on, or missed: then the laptop slept halfway through with the cable in, and the radio stayed on afterward."""
    away = DAY - desk
    if rule == "off":
        return 0, away + dead, desk - dead, 0
    if rule == "on":
        return desk - dead, away, 0, dead
    later = desk // 2
    return desk - later, away + dead, later - dead, 0


def book(parts: Parts):
    return ledger("The 480 minutes of the day", "minutes", [("Cable only", parts[0]), ("Wi-Fi only", parts[1]), ("In both networks", parts[2]), ("In no network", parts[3])], "The whole day", "arithmetic")


ALWAYS_ON = day("off", DESK)
OBEYED = day("on", DESK)
MISSED = day("missed", DESK)
NOWHERE = day("on", DESK, DEAD)

CELL = 10
_HALF, _AWAY = DESK // 2, DAY - DESK


def _strip(rule: str, dead: int) -> list[tuple[str, int]]:
    """The day in order, one cell for ten minutes: desk, meetings, desk."""
    wired = {"off": ("warn", "warn"), "on": ("on", "on"), "missed": ("on", "warn")}[rule]
    return [(wired[0], _HALF // CELL), ("second", _AWAY // CELL), (wired[1], (_HALF - dead) // CELL), ("off" if rule == "on" else "second", dead // CELL)]


def _step(label: str, when: str, prose: dict[str, str], parts: Parts, *, rule: str, dead: int = 0, hold: int = 3) -> dict:
    """The blocks show the moment that ``when`` names; the strip shows the whole day."""
    radio = rule != "on"
    wired = not dead
    both = radio and wired
    minutes = parts[2] or parts[3]
    looks = [
        look("company", "reached" if wired else "not reached", tone="on" if wired else "off"),
        look("socket", "leads on" if wired else "dead end", tone="on" if wired else "off"),
        look("dock", "cable in", tone="on"),
        look("lan", "cable in", tone="on"),
        look("rule", {"off": "off", "on": "on", "missed": "missed it"}[rule], tone={"off": "off", "on": "good", "missed": "warn"}[rule]),
        look("radio", "on" if radio else "off", tone="second" if radio else "off"),
        look("mobile", "on" if radio else "off", tone="second" if radio else "off"),
        look("airwaves", "in use" if radio else "not used", tone="second" if radio else "off"),
        look("day", f"{parts[2]} minutes in both networks" if parts[2] else f"{parts[3]} minutes in no network" if parts[3] else "never in two networks",
             tone="warn" if parts[2] else "off" if parts[3] else "good", cells=_strip(rule, dead)),
    ]
    lines = [line("socket", "dock", tone="on" if wired else "off", moving=wired, weight=0.5), line("dock", "lan", tone="on" if wired else "off", moving=wired, weight=0.5)]
    if wired:
        lines.insert(0, line("company", "socket", tone="on", weight=0.5))
    if radio:
        lines.append(line("airwaves", "radio", tone="second", weight=0.4))
    if both:
        lines += [line("radio", "rule", tone="warn", weight=0.25), line("rule", "lan", tone="warn", weight=0.25)]
    else:
        lines += [line("lan", "rule", tone="good", weight=0.25), line("rule", "radio", tone="good", weight=0.25), line("rule", "mobile", tone="good", weight=0.25)]
    return step(L, ACT_PHASE, label, prose, when=when, looks=looks, lines=lines, hold=hold, book=book(parts),
                lit=["socket", "dock", "lan", "rule", "day", *(["company"] if wired else []), *(["radio", "mobile", "airwaves"] if radio else [])],
                readouts=[readout("minutes in two networks", str(parts[2])), readout("minutes in no network", str(parts[3]))] if minutes else
                [readout("minutes in two networks", "0"), readout("minutes in no network", "0")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Two ways into the network", dict(
            novice="A laptop on a desk stands on a dock. From the dock a network cable goes to a socket in the wall, and behind it is the company's network. The laptop also has a radio. It can join any Wi-Fi in reach, the company's own or "
                   "the one of the café downstairs.",
            standard="The laptop hangs on a dock, and a cable goes from there to the company's network. Its radio can join any Wi-Fi in reach as well, the company's or that of the café downstairs.",
            expert="Docked laptop: wired LAN through the dock, WLAN and optional WWAN on board."),
             when="any morning", lit=["laptop", "lan", "radio", "airwaves", "company"],
             looks=[look("company", "cable", tone="on"), look("lan", tone="on"), look("radio", tone="second"), look("airwaves", "radio", tone="second")],
             lines=[line("socket", "dock", tone="on", weight=0.4), line("dock", "lan", tone="on", weight=0.4), line("company", "socket", tone="on", weight=0.4), line("airwaves", "radio", tone="second", weight=0.4)]),
        step(L, SETUP, "A setting beneath Windows", dict(
            novice="Before Windows starts, a smaller program called the BIOS runs in the laptop. It has settings of its own, and one of them is about the radios. On Dell's Latitude laptops it is on from the factory, on the newer Dell Pro Max 16 "
                   "it is off. The strip below shows a day of 480 minutes: the morning at the desk, two hours of meetings, and the afternoon at the desk.",
            standard="The BIOS, the program beneath Windows, has a setting for the radios. On Latitudes it is on from the factory, on the Dell Pro Max 16 it is off. The strip shows a day: the desk, two hours of meetings, the desk again.",
            expert="BIOS setup, Power Management. Default on for Latitude, off on the MC16250."),
             when="the same day", lit=["rule", "day"], looks=[look("rule", "a setting", tone="off"), look("day", "desk, meetings, desk", tone="off")]),
        _step("The radio is always on", "11:00, setting off", dict(
            novice="The setting is off. At the desk the laptop uses the cable, and its radio stays on beside it. So it is in two networks at once, for 360 of the 480 minutes. It stands with one foot in the company and with the other "
                   "in the café, and a path leads through it from one to the other, in orange. It also takes up room in the Wi-Fi that others could use.",
            standard="With the setting off, the radio stays on beside the cable. The laptop is in two networks for 360 of 480 minutes, and a possible path leads through it, in orange. It also takes up room in the Wi-Fi.",
            expert="Dual-homed for 360 of 480 minutes: a potential bridge, and wasted airtime."),
              ALWAYS_ON, rule="off"),
        _step("Cable in, radio off", "11:00, setting on", dict(
            novice="Now the setting is on. The BIOS sees that a cable is in, also through the dock, and turns off the radio. For the meetings the cable comes out, and the radio is back. The laptop is always in one network and never "
                   "in two, and nobody had to think of it.",
            standard="With the setting on, the cable turns off Wi-Fi and mobile radio. When it is pulled out for the meetings, they come back. The laptop is never in two networks, and its user did nothing for it.",
            expert="Radios follow the wired state: 360 LAN, 120 WLAN, 0 both."),
              OBEYED, rule="on", hold=5),
        _step("It slept, and the radio stayed on", "15:30, with an old BIOS", dict(
            novice="Back from the meetings, the user puts the laptop on the dock, sends it to sleep for a coffee and wakes it again. On one model with an old BIOS the rule was forgotten after such a deep sleep. The cable is in, and the radio "
                   "is on all the same, for the whole afternoon. The setting still says on.",
            standard="Back at the dock the laptop goes into hibernation for a moment, with the cable in. On the Dell Pro 14 Plus with an old BIOS the radio was on afterward. The setting still says on, and for 180 minutes it isn't obeyed.",
            expert="PB14255 before BIOS 1.4.0: radios stay enabled after S4/S5 with LAN attached. 180 minutes dual-homed."),
              MISSED, rule="missed"),
        _step("A new BIOS puts it right", "the next day", dict(
            novice="Dell has corrected this in BIOS 1.4.0. With it the day looks as it should, whether the laptop has slept or not. A rule that nobody has to think of also fails without anybody noticing. So it is worth looking now and then whether "
                   "it is still obeyed.",
            standard="BIOS 1.4.0 corrects the fault, and the laptop is in one network at a time again. Since nobody sees the rule at work, nobody sees it fail either. Keep the BIOS up to date.",
            expert="Fixed in 1.4.0. Silent policy, silent failure: patch and verify."),
              OBEYED, rule="on"),
        _step("A cable that leads nowhere", "17:30, in another room", dict(
            novice="For the last hour the laptop is in another room. The cable there ends in a small box with lamps, and nobody has joined that box to the network. The rule sees a cable and turns off the radio. Good Wi-Fi is in the room, and the "
                   "laptop has no network at all. It was never asked where the cable leads. Pulling it out is the whole cure.",
            standard="For an hour the cable ends in a small switch that isn't joined to the network. The cable counts, so the radio is off, though there is good Wi-Fi in the room. The laptop is in no network for 60 minutes. Pulling out the "
                     "cable helps at once.",
            expert="Link up, no uplink: radios off, 60 minutes offline. Unplug to recover. Inferred from Dell's wording, not tested."),
              NOWHERE, rule="on", dead=DEAD, hold=4),
    ])


def _answer(rule: str, desk: int, dead: int):
    parts = day(rule, desk, dead)
    cable, wifi, both, neither = parts
    if neither:
        said, tone = f"The laptop is never in two networks, and for {neither} minutes it is in none, with good Wi-Fi around it.", "warn"
    elif both:
        why = "because nothing turns the radio off" if rule == "off" else "because the radio stayed on after the sleep"
        said, tone = f"The laptop is in two networks for {both} minutes, {why}.{' The dead cable does no harm.' if dead else ''}", "warn"
    elif rule == "on":
        said, tone = "One network at a time, all day, and nobody had to think of it.", "good"
    else:
        said, tone = "The dead cable takes up all the time after the sleep, so the Wi-Fi alone is used then.", "second"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Plan your own day",
    L(novice="Choose the setting, the hours at the desk and how long the cable leads nowhere. The rule protects from one trouble and brings another. See which of the two your day has more of.",
      standard="Choose the setting, the hours on a cable and the minutes on a dead one. With the rule on there are never two networks, and a dead cable then means none.",
      expert="Policy state against wired hours and dead-link minutes."),
    [("rule", "The setting", [("off", "off"), ("on", "on"), ("on, but missed after a sleep", "missed")], 1),
     ("desk", "At a desk with a cable", [(f"{h} hours", h * 60) for h in (4, 5, 6, 7, 8)], 2),
     ("dead", "The cable leads nowhere for", [("no time", 0), ("30 minutes", 30), ("60 minutes", 60), ("2 hours", 120)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The cable, and time on it alone",
    second="The radio, and time on it alone",
    good="The rule is on and obeyed",
    warn="In two networks, or the rule missed",
    off="Off, or in no network",
    ledger={"Cable only": "on", "Wi-Fi only": "second", "In both networks": "warn", "In no network": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
