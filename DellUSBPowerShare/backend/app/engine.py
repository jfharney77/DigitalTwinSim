"""One battery fills another until a line is reached: what stays in the laptop, what gets into the phones, what is lost.

The socket gives power only in the states that Dell's article names, and only down
to the line that is set. Everything else follows from the sizes of the two batteries.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, bar, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import GIVES, HALF, LAPTOP_WH, LOST_PART, PHONE_WH, QUARTER
from .leveling import L

ACT_PHASE = "jug"
ACT_TITLE = "Fill the phones from the laptop in the bag"
INTRO = L(
    novice="On the train the phone is empty, and in the bag is a laptop with a much larger battery. Some laptops can fill the phone while they sleep, through one marked socket. They stop at a line, so that the "
           "laptop still works in the evening. See how far one battery goes, and what happens if somebody means well and shuts the laptop down first.",
    standard="USB PowerShare lets a sleeping laptop charge a phone from its own battery. It stops when the laptop is down to a line set in the BIOS, a quarter or a half in Dell's article. Shut down and on battery, it "
             "gives nothing.",
    expert="USB PowerShare: S3 on battery down to a set threshold, S4 and S5 on AC only.")


def phone_needs() -> float:
    """Wh that leave the laptop for one full phone."""
    return PHONE_WH * LOST_PART / (LOST_PART - 1)


def share(phones: int, keep: float | None, state: str = "asleep", plugged: bool = False) -> tuple[float, float, float]:
    """Wh left in the laptop, in the phones and lost. ``keep`` is the share held back, None when the option is off.

    Only the battery's own charge is counted: on the charger the phones are fed from the wall."""
    gives = keep is not None and GIVES[state][0] and not plugged
    out = min(phones * phone_needs(), LAPTOP_WH * (1 - keep)) if gives else 0
    lost = out / LOST_PART
    return round(LAPTOP_WH - out, 2), round(out - lost, 2), round(lost, 2)


def book(parts: tuple[float, float, float]):
    return ledger("The battery's charge this morning", "Wh", [("Left in the laptop", parts[0]), ("In the phones", parts[1]), ("Lost as warmth", parts[2])], "Full battery", "arithmetic")


def wh(v: float) -> str:
    return f"{v:g} Wh"


STATES = {"asleep": "state-asleep", "hibernating": "state-hibernate", "shut down": "state-off"}


def _battery(left: float, keep: float):
    kept = min(left, keep * LAPTOP_WH)
    return bar("battery", LAPTOP_WH, [("second", kept, f"{wh(kept)} kept"), ("second", left - kept, f"{wh(left - kept)} to give")], marks=[(keep * LAPTOP_WH, f"stops at {keep:.0%}")])


def _step(label: str, when: str, phones: int, keep: float, state: str, prose: dict[str, str], hold: int = 3) -> dict:
    parts = share(phones, keep, state)
    left, inside, lost = parts
    gives = GIVES[state][0]
    at_line = gives and left <= keep * LAPTOP_WH
    flowing = gives and phones > 0
    looks = [look(r, "now" if s == state else "", tone="on" if s == state and gives else "off") for s, r in STATES.items() if s == state]
    looks += [
        look("tap", "shut" if at_line or not gives else "open", tone="off" if at_line or not gives else "on"),
        look("marked-socket", "stopped" if at_line else "gives nothing" if not gives else "gives power" if flowing else "ready", tone="on" if gives and not at_line else "off"),
        look("lost", wh(lost), tone="warn" if lost else "off", fill=lost / 9),
        look("setting", f"{keep:.0%} left", tone="second"),
        look("charger", "at home", tone="off"),
    ]
    for i in range(3):
        mine = min(max(inside - i * PHONE_WH, 0), PHONE_WH)
        wanted = i < phones
        looks.append(look(f"phone-{i + 1}", wh(mine) if mine else "empty" if wanted else "", tone="on" if mine else "off", fill=mine / PHONE_WH))
    lines = []
    if flowing:
        lines = [line("battery", "tap", weight=0.6, moving=not at_line), line("tap", "marked-socket", weight=0.6, moving=not at_line), line("marked-socket", "phones", weight=0.5, moving=not at_line),
                 line("tap", "lost", tone="warn", weight=0.2, moving=not at_line)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["battery", "tap", "marked-socket", "phone-1", "phone-2", "phone-3", "lost", "setting", STATES[state]],
                looks=looks, lines=lines, bars=[_battery(left, keep)], hold=hold, book=book(parts),
                readouts=[readout("phones filled", f"{inside / PHONE_WH:g}"), readout("left in the laptop", f"{left / LAPTOP_WH:.0%}")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One socket has a sign beside it", dict(
            novice="A laptop has several USB sockets. Beside one of them a small lightning bolt or a battery is printed. Only that one can feed a phone while the laptop isn't being used. The others are dead as soon as "
                   "the laptop sleeps.",
            standard="Beside one USB socket is a lightning bolt or a small battery. Only that socket can give power while the laptop isn't awake. The plain one beside it can't.",
            expert="Only ports marked with the bolt or battery icon support PowerShare."),
             when="at home", lit=["marked-socket", "plain-socket"], looks=[look("marked-socket", "can share"), look("plain-socket", "can't", tone="off")]),
        step(L, SETUP, "A line is set, and the lid is shut", dict(
            novice="On many newer laptops this is switched off when you buy them. Somebody has turned it on in the BIOS, the settings that lie below Windows, and has drawn a line at half: no phone may take the battery below "
                   "that. Then the lid is shut, and the laptop sleeps. Sleeping is the one way of being unused in which it shares from its battery.",
            standard="The option has been turned on in the BIOS, with the line at half. On many newer laptops it is off at first. The lid is shut and the laptop sleeps. Hibernating or shut down, it would share only with its "
                     "charger plugged in.",
            expert="Enabled in BIOS, threshold 50%. S3 works on battery; S4 and S5 need AC."),
             when="five minutes later", lit=["setting", "state-asleep", "battery"],
             looks=[look("setting", "50% left", tone="second"), look("state-asleep", "now"), look("state-hibernate", "", tone="off"), look("state-off", "", tone="off")],
             bars=[_battery(LAPTOP_WH, HALF)]),
        _step("Out of the door", "08:00", 0, HALF, "asleep", dict(
            novice="The laptop's battery is full. In this story that is 54 watt-hours, the unit in which batteries are measured. A phone's battery holds 15 of them. The charger is at home, and nothing is plugged in yet.",
            standard="The battery holds 54 Wh, and each phone would take 15. The charger is at home. Nothing hangs on the socket yet.",
            expert="54 Wh full, 15 Wh phones, no AC, no load."), hold=3),
        _step("The first phone is full", "on the train", 1, HALF, "asleep", dict(
            novice="The first phone has its 15 watt-hours. For that, 18 had to leave the laptop, because some of it turns to warmth in the cable and in both machines. That is a third of the laptop's battery for one phone.",
            standard="15 Wh are in the phone, and 18 have left the laptop. The other 3 became warmth on the way. One phone costs a third of the battery.",
            expert="18 Wh out for 15 in; a third of capacity per phone.")),
        _step("The line is reached", "a little later", 2, HALF, "asleep", dict(
            novice="The second phone is half full when the laptop's battery comes down to the line. The laptop shuts the tap, although the phone is still hungry. Half of the battery stays for whoever owns the laptop. This is "
                   "what the line is for.",
            standard="The second phone is at 7.5 of its 15 Wh when the battery reaches the line at half. The laptop stops giving, and 27 Wh stay for itself. All that could go has gone: one phone and a half.",
            expert="Threshold hit at 27 Wh; output cut with phone 2 at 50%."), hold=5),
        _step("The same morning, with the line at a quarter", "another day", 3, QUARTER, "asleep", dict(
            novice="On another day the line is at a quarter. Now two phones get full and a third one gets a little. The price is on the left: the laptop has 13.5 watt-hours for the evening, half of what it kept before. A "
                   "generous line is paid for by the laptop.",
            standard="With the line at a quarter, 40.5 Wh may go. Two phones are full and a third has 3.75 Wh. The laptop keeps 13.5 Wh, half of what it had with the other line.",
            expert="25% threshold: 2.25 phones, 13.5 Wh retained."), hold=4),
        _step("The same morning, but shut down", "a third day", 2, HALF, "shut down", dict(
            novice="This time somebody wanted to do it well and shut the laptop down, to save its battery. The phone is on the same cable in the same socket, and it stays empty the whole way. Shut down, the socket works only "
                   "with the laptop's charger plugged in, and then there is an outlet nearby for the phone too.",
            standard="The laptop was shut down to save power, and the phone on its cable gets nothing. Shut down or hibernating, the socket gives power only when the laptop is on its own charger. The battery is full, and it is no "
                     "help to anybody.",
            expert="S5 on battery: port dead. AC required in S4 and S5."), hold=4),
    ])


def _answer(state: str, keep: float | None, phones: int):
    plugged = state.endswith("charger")
    doing = state.split(",")[0]
    parts = share(phones, keep, doing, plugged)
    left, inside, _ = parts
    hungry = f"{'The phone stays' if phones == 1 else 'The phones stay'} empty"
    if keep is None:
        said, tone = f"{hungry}: the option is off, as on many newer laptops until somebody turns it on.", "off"
    elif plugged:
        said, tone = f"The {'phone is' if phones == 1 else 'phones are'} fed from the wall, and the laptop's battery isn't touched.", "second"
    elif not GIVES[doing][0]:
        said, tone = f"{hungry}: {doing} and without its charger, the laptop gives nothing.", "off"
    elif inside < phones * PHONE_WH:
        said, tone = f"The laptop stops at its line with {wh(left)} left, and the phones have {wh(inside)} of the {phones * PHONE_WH} they wanted.", "warn"
    else:
        said, tone = f"{'The phone is' if phones == 1 else 'Both phones are' if phones == 2 else f'All {phones} phones are'} full, and the laptop has {wh(left)} left, still above its line.", "on"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Pack your own bag",
    L(novice="Choose what the laptop is doing in the bag, where the line is, and how many empty phones want to be filled. Look for the setting that fills two phones, and for the ones that fill none.",
      standard="Choose the laptop's state, the line and the number of phones. Two phones get full only with the line at a quarter, and only while the laptop sleeps.",
      expert="Power state, threshold and load. Two full phones need S3 and the 25% threshold."),
    [("state", "The laptop is", [(s, s) for s in ("asleep", "hibernating", "shut down", "shut down, on its charger")], 0),
     ("keep", "Stop when this much is left", [("a quarter", QUARTER), ("a half", HALF), ("option is off", None)], 1),
     ("phones", "Empty phones", [("1", 1), ("2", 2), ("3", 3)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Charge going to a phone, or in it",
    second="Charge the laptop keeps, and its line",
    warn="Lost as warmth on the way",
    off="Shut, empty or not giving",
    ledger={"Left in the laptop": "second", "In the phones": "on", "Lost as warmth": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
