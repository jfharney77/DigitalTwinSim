"""One battery, two things that empty it, and a switch on the larger one.

The ledger splits a full battery into what radio and keys took, what the lights
took, and what is left. All of it follows from Dell's run times; the size of the
battery is not needed.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BLUETOOTH_HOURS, DARK_HOURS, FULL_HOURS, HALF_HOURS, WEEK_HOURS
from .leveling import L

ACT_PHASE = "play"
ACT_TITLE = "Forty hours of play from one charge"
LAMPS = 60          #: squares drawn for the lamps; how many there really are was not read
INTRO = L(
    novice="This keyboard has no cable and lives on a battery. The battery does two jobs. It lets the keys talk to the computer, and it lights the keys from below. Dell says how long a charge lasts with the lights "
           "on and with the lights off. Those two numbers are enough to work out which job costs more.",
    standard="Dell gives two run times for the same battery: 72 hours with the lights as delivered and 798 with the lights off. The difference is what the light takes. The twin follows a week of 40 hours.",
    expert="72 h with default RGB, 798 h without, same cell: solve for the lighting share. 40 h week.")

LIT_HOURS = {"half": HALF_HOURS, "full": FULL_HOURS}


def radio_rate(run: int = DARK_HOURS) -> float:
    """Percent of the battery that radio and keys take in an hour."""
    return 100 / run


def light_rate(level: str) -> float:
    """Percent that the lights take in an hour: the run time with them less the run time without."""
    return 0.0 if level == "off" else 100 / LIT_HOURS[level] - radio_rate()


def lasts(level: str, share: float = 1.0, run: int = DARK_HOURS) -> float:
    """Hours until the battery is empty, with the lights on for ``share`` of the time."""
    return 100 / (radio_rate(run) + share * light_rate(level))


def used(level: str, hours: float, share: float = 1.0, run: int = DARK_HOURS) -> tuple[float, float, float]:
    """Percent gone into radio and keys, into light, and left. It stops when the battery is empty.

    What is left is rounded first and the light gets the remainder, so the three always add to 100."""
    h = min(hours, lasts(level, share, run))
    left = max(0.0, round(100 - 100 * h / lasts(level, share, run), 1))
    if level == "off":
        return round(100 - left, 1), 0.0, left
    radio = round(h * radio_rate(run), 1)
    return radio, round(100 - left - radio, 1), left


def book(radio: float, light: float, left: float):
    return ledger("Where a full battery goes", "% of a charge", [("Radio and keys", radio), ("Light", light), ("Still in the battery", left)], "One charge", "arithmetic")


def _play(label: str, when: str, level: str, prose: dict[str, str], *, hours: float = WEEK_HOURS, share: float = 1.0, run: int = DARK_HOURS, hold: int = 3) -> dict:
    radio, light, left = used(level, hours, share, run)
    scale = 100 / HALF_HOURS          # the week with the lights as delivered carries the full weight
    thin = radio_rate(run) / scale
    wide = min(1.0, share * light_rate(level) / scale)
    dark = level == "off"
    looks = [
        look("battery", f"{left:.0f}% left" if left else "empty", tone="good" if left else "warn", fill=left / 100),
        look("light-tap", {"off": "off", "half": "half", "full": "full"}[level], tone="off" if dark else "on"),
        look("lamps", "dark, 0% of the charge" if dark else f"{light:.0f}% of the charge", tone="off" if dark else "on",
             cells=[("off", LAMPS)] if dark else [("on", LAMPS)]),
        look("radio-tap", "Bluetooth" if run == BLUETOOTH_HOURS else "2.4 GHz", tone="second"),
        look("keys", f"{radio:.0f}% of the charge", tone="second"),
        look("clock", f"{hours:g} hours", tone="second"),
        look("hands", "away half of the time" if share < 1 else "typing", tone="second"),
    ]
    lines = [] if dark else [line("battery", "light-tap", tone="on", weight=wide), line("light-tap", "lamps", tone="on", weight=wide)]
    lines += [line("battery", "radio-tap", tone="second", weight=thin), line("radio-tap", "keys", tone="second", weight=thin)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["battery", "light-tap", "lamps", "radio-tap", "keys", *(["hands"] if share < 1 else [])], looks=looks, lines=lines, hold=hold,
                book=book(radio, light, left), readouts=[readout("a charge lasts", f"{lasts(level, share, run):,.0f} hours"), readout("gone into light", f"{light:.0f}%")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Charged, and off the cable", dict(
            novice="The keyboard has been on its cable for two or three hours, and the battery is full. Now the cable comes off. From here on everything it does comes out of the tank on the left.",
            standard="After 2 to 3 hours on the cable the battery is full. The cable comes off, and the keyboard runs from the battery.",
            expert="Charged in 2 to 3 h, now wireless."),
             when="Sunday evening", lit=["battery", "clock"], looks=[look("battery", "100%", tone="good", fill=1), look("clock", "0 hours", tone="second")]),
        step(L, SETUP, "Two pipes on one battery", dict(
            novice="Two pipes leave the battery. The upper one goes to small lamps under the keys. The lower one goes to the keys and to the radio that sends each letter to the computer. Dell has timed it. With the lamps "
                   "on, a charge lasts 72 hours. With the lamps off, it lasts 798.",
            standard="The battery feeds the lamps through the upper pipe and radio and keys through the lower one. Dell's run times are 72 hours with the lamps as delivered and 798 hours with the lamps off.",
            expert="Two loads: RGB, and radio plus scanning. 72 h with both, 798 h with the second alone."),
             when="Sunday evening", lit=["battery", "light-tap", "lamps", "radio-tap", "keys"],
             looks=[look("battery", "100%", tone="good", fill=1), look("light-tap", "on: 72 h", tone="on"), look("radio-tap", "alone: 798 h", tone="second")]),
        _play("A week with the lights on", "next Sunday", "half", dict(
            novice="A week later, 40 hours have been played with the lights as they came. More than half of the battery is gone. Look at the two pipes. The thin blue one took 5 percent, for all the letters of the week. The "
                   "wide yellow one took 51 percent, for the glow. Of every ten parts that were used, nine went into light.",
            standard="After 40 hours at half brightness 55.6% of the charge is gone. Radio and keys took 5.0%, the lights 50.6%. That is 91% of everything used, for being looked at.",
            expert="40 h: 40/72 = 55.6% used, 40/798 = 5.0% radio and keys, 50.6% RGB. Lighting is 91% of the load."), hold=5),
        _play("The same week in the dark", "if the lights are off", "off", dict(
            novice="Here is the same week again with the lights switched off. Nothing else is different. The same keys were pressed and the same letters were sent. Only 5 percent of the battery is gone. At this rate it "
                   "would last for more than a month without a break.",
            standard="With the lights off the same 40 hours take 5.0%, and 95.0% is left. Radio and keys used exactly what they used before. One charge would last 798 hours.",
            expert="RGB off: 5.0% for 40 h, 798 h a charge.")),
        _play("In the dark, over Bluetooth", "a quieter radio", "off", dict(
            novice="There is a second kind of radio in it, called Bluetooth, which reports to the computer less often. The week takes 2 percent now. That is less than half of 5, but it only saves 3 parts in a hundred. The "
                   "light took 51.",
            standard="Over Bluetooth the week takes 2.2% and a charge lasts 1,800 hours. The other radio cost 5.0%. The change is worth 2.8% of the battery, where the lights were worth 50.6%. For games the faster radio is "
                     "better.",
            expert="BT, RGB off: 1,800 h, 2.2% for 40 h. Second-order beside lighting, and slower reports."), run=BLUETOOTH_HOURS),
        _play("As bright as it goes", "Tuesday night", "full", dict(
            novice="Now the opposite. The lights are turned up as far as they go. After 30 hours the battery is empty, and the week isn't over. Ninety-six percent went into light. It looks splendid, and the cable has to come "
                   "out twice a week.",
            standard="At full brightness a review measured about 30 hours. In that time radio and keys take 3.8% and the lights 96.2%. The 40-hour week needs a second charge.",
            expert="100% RGB: about 30 h, 96% lighting. Won't cover the week."), hours=FULL_HOURS, hold=4),
        _play("Lights only while you type", "a middle way", "half", dict(
            novice="Nobody looks at a keyboard when they are out of the room. The lights can go out by themselves when the hands are away. If that is half of the time, light takes 25 percent of the battery and not 51. The glow is "
                   "there whenever somebody sits at it, and a charge lasts more than five days without a break.",
            standard="The keyboard can turn its lights off when nobody types, and it is delivered that way. If they are out for half of the 40 hours, light takes 25.3% and 69.7% of the charge is left. A charge lasts 132 "
                     "hours.",
            expert="RGB timeout, 50% duty: 25.3% lighting, 69.7% left, 132 h."), share=0.5),
    ])


def _answer(level: str, hours: int, share: float):
    parts = used(level, hours, share)
    radio, light, left = parts
    run = lasts(level, share)
    if left:
        said = f"After {hours} hours, {left:g}% of the charge is left. It lasts {run:,.0f} hours like this."
        if light:
            said += f" Light took {100 * light / (light + radio):.0f}% of what was used."
        tone = "good" if left >= 50 else "on"
    else:
        said, tone = f"The battery is empty after {run:,.0f} hours.", "warn"
        if hours > run + 1:
            said = f"The battery is empty after {run:,.0f} hours, so {hours} hours can't be played on one charge."
    return book(*parts), said, tone


WHAT_IF = what_if(
    "Your own week",
    L(novice="Choose how bright the lights are, how long you play before you charge again, and for how much of that time the lights are out because your hands are away. Try to reach 100 hours without giving up the "
             "light.",
      standard="Choose brightness, hours between two charges and how much of the time the lights are out. 100 hours with light are possible at half brightness if the lights are out half of the time.",
      expert="Lighting level, hours between charges, lighting duty cycle. 2.4 GHz only."),
    [("level", "Lights", [("off", "off"), ("half, as delivered", "half"), ("full", "full")], 1),
     ("hours", "Hours before you charge", [(str(n), n) for n in (10, 20, 40, 72, 100, 200, 400, 798)], 2),
     ("share", "Lights out while your hands are away", [("never", 1.0), ("half of the time", 0.5), ("three quarters of the time", 0.25)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The lights, and what they take",
    second="Radio and keys, the hands and the clock",
    good="Charge that is still in the battery",
    warn="The battery is empty",
    off="Dark, or switched off",
    ledger={"Radio and keys": "second", "Light": "on", "Still in the battery": "good"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert used("half", WEEK_HOURS) == (5.0, 50.6, 44.4)
