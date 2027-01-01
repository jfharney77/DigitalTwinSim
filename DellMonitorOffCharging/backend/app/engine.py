"""24 hours of a monitor: with a picture, dark with power on the cable, dark without.

The button ends the picture. Whether the cable goes dead as well is a line in the
menu, and what that costs or saves depends on what the laptop does at night.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BATTERY_WH, DAY_HOURS, LAPTOP_ASLEEP_W, LAPTOP_AWAKE_W, LAPTOP_DAY_W, MOST_W, OFF_W, PICTURE_HOURS, PICTURE_W
from .leveling import L

ACT_PHASE = "lights-out"
ACT_TITLE = "Press the button at six, and look at the meter until morning"
INTRO = L(
    novice="One cable from this monitor does everything for a laptop: it brings the picture over, and it charges the battery. In the evening you press the button, and the screen goes dark. Watch the electricity meter under the desk, "
           "because for the meter the evening may look quite different.",
    standard="A monitor with a USB-C cable is a lamp and a power supply in one housing. The button turns off the lamp. Whether the laptop is still fed is decided by a line in the menu, and whether that matters is decided by the laptop.",
    expert="USB-C charging in off mode: panel off against port live, metered over 24 hours for a laptop that is awake, asleep or shut down.")


def hours(picture: int, laptop_stays: bool, charging: bool) -> tuple[int, int, int]:
    """Hours with a picture, dark with power on the cable to a laptop, and dark with none."""
    dark = DAY_HOURS - picture
    fed = dark if laptop_stays and charging else 0
    return picture, fed, dark - fed


def day_wh(picture: int, with_laptop: bool, night_w: float, charging: bool) -> float:
    """What the wall gives in 24 hours. ``night_w`` is what the laptop takes in the dark hours, if it is on the cable."""
    dark = DAY_HOURS - picture
    own = picture * PICTURE_W + dark * OFF_W
    return round(own + (picture * LAPTOP_DAY_W if with_laptop else 0) + (dark * night_w if charging else 0), 1)


def battery_lasts(night_w: float) -> float:
    """Hours until a full battery is empty, with nothing on the cable."""
    return BATTERY_WH / night_w if night_w else float("inf")


def battery_left(picture: int, night_w: float, charging: bool) -> float:
    """Share of the battery that is left in the morning."""
    return 1.0 if charging else max(0.0, 1 - (DAY_HOURS - picture) * night_w / BATTERY_WH)


def book(parts: tuple[int, int, int]):
    return ledger("The 24 hours of a day", "hours", [("With a picture", parts[0]), ("Dark, with power on the cable", parts[1]), ("Dark, with nothing on the cable", parts[2])], "One day", "arithmetic")


TOP_WH = 700


def _step(label: str, when: str, prose: dict[str, str], *, with_laptop: bool, stays: bool, night_w: float = 0, charging: bool = True, laptop: tuple[str, str], battery: tuple[str, str, float], hold: int = 3) -> dict:
    parts = hours(PICTURE_HOURS, stays, charging)
    picture, fed, idle = parts
    wh = day_wh(PICTURE_HOURS, with_laptop, night_w, charging)
    at_night = OFF_W + (night_w if charging and stays else 0)
    flows = charging and stays and night_w > 0
    live = bool(fed)
    lit = ["meter", "button", "menu", "monitor", "supply", "lamp", "socket", "hours", "day", "laptop", "battery", *([] if stays else ["label"])]
    looks = [look("meter", f"{at_night:g} W", tone="warn" if flows else "off"), look("button", "pressed", tone="off"), look("menu", "on" if charging else "off", tone="second" if charging else "off"),
             look("supply", "feeds one" if flows else "ready" if live else "idle", tone="second" if live else "off"), look("lamp", "dark", tone="off"),
             look("socket", "live" if live else "nothing on it" if charging else "dead", tone="second" if live else "off"), look("laptop", *laptop),
             look("battery", battery[0], tone=battery[1], fill=battery[2]), look("hours", f"{picture} lit, {DAY_HOURS - picture} dark", tone="on", cells=[("on", picture), ("second", fed), ("off", idle)]),
             look("day", f"{wh:.0f} Wh", tone="warn" if flows else "on", fill=wh / TOP_WH)]
    if not stays:
        looks.append(look("label", f"{OFF_W} W off", tone="on"))
    lines = [line("supply", "lamp", tone="off", moving=False)]
    if live:
        lines += [line("meter", "supply", tone="second", weight=0.5, moving=flows), line("supply", "socket", tone="second", weight=0.5, moving=flows), line("socket", "laptop", tone="second", weight=0.5, moving=flows)]
    elif stays:
        lines.append(line("socket", "laptop", tone="off", moving=False))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("from the wall in 24 hours", f"{wh:.0f} Wh"), readout("from the wall at night", f"{at_night:g} W")])


def simulate() -> list[IdeaState]:
    alone, by_day = day_wh(PICTURE_HOURS, False, 0, True), day_wh(PICTURE_HOURS, True, 0, True)
    awake = day_wh(PICTURE_HOURS, True, LAPTOP_AWAKE_W, True)
    dark = DAY_HOURS - PICTURE_HOURS
    gone = ("at home", "off")
    return number([
        step(L, SETUP, "A lamp with a picture in front", dict(
            novice="A monitor is a lamp with a picture in front of it. This one needs 26 watts for that. On its label stands 0.3 watts for the time when it is off, so next to nothing.",
            standard="The P2724DEB uses 26 W while it shows a picture and 0.3 W when it is off. Both stand in its guide, and so does a third number: 210 W at most.",
            expert=f"P2724DEB: {PICTURE_W:g} W on, {OFF_W} W off, {MOST_W} W max."),
             when="on the box", lit=["monitor", "supply", "lamp", "label", "meter"],
             looks=[look("meter", f"{PICTURE_W:g} W"), look("supply", "feeds one"), look("lamp", "lit"), look("label", f"{OFF_W} W off")],
             lines=[line("meter", "supply", weight=0.4), line("supply", "lamp", weight=0.4)]),
        step(L, SETUP, "One cable that does everything", dict(
            novice=f"What are the 210 watts for? For other devices. A single cable leads from the back to the laptop. It carries the picture one way and electricity the other. So there is a large power supply in the monitor, and the lamp is the "
                   f"small part of it. By day this laptop takes {LAPTOP_DAY_W} watts.",
            standard=f"The rest is for whatever hangs on its sockets. One USB-C cable brings the laptop's picture over and sends power back. By day the laptop in this story takes {LAPTOP_DAY_W} W, and the meter shows {PICTURE_W + LAPTOP_DAY_W:g}.",
            expert=f"Single USB-C cable: video in, power out. {LAPTOP_DAY_W} W laptop load by day, {PICTURE_W + LAPTOP_DAY_W:g} W at the wall."),
             when="any afternoon", lit=["monitor", "supply", "lamp", "socket", "laptop", "meter", "battery"],
             looks=[look("meter", f"{PICTURE_W + LAPTOP_DAY_W:g} W"), look("supply", "feeds two"), look("lamp", "lit"), look("socket", "live", tone="second"), look("laptop", f"takes {LAPTOP_DAY_W} W", tone="second"), look("battery", "full", tone="good", fill=1)],
             lines=[line("meter", "supply", weight=0.8), line("supply", "lamp", weight=0.4), line("supply", "socket", tone="second", weight=0.5), line("socket", "laptop", tone="second", weight=0.5)]),
        _step("The monitor from the label", "a day without a laptop", dict(
            novice=f"First a day with nothing on the cable. Eight hours with a picture, in yellow, and sixteen dark ones, in grey. In the evening somebody presses the button, and the meter all but stops. In 24 hours it has counted {alone:.0f} "
                   "watt-hours. This is the monitor that the label talks about.",
            standard=f"Nothing hangs on the cable. Eight hours with a picture and sixteen dark ones at {OFF_W} W make {alone:.0f} Wh. This is the monitor that the label describes.",
            expert=f"No load on USB-C: {alone:.0f} Wh a day, {OFF_W} W at night, as specified."), with_laptop=False, stays=False, laptop=("none", "off"), battery=("none", "off", 0)),
        _step("A laptop by day, taken home at six", "an ordinary day", dict(
            novice=f"Now a laptop is on the cable by day, and in the evening its owner takes it home. By day the meter runs faster. At night nothing hangs on the cable, and the meter all but stops. {by_day:.0f} watt-hours.",
            standard=f"The laptop takes {LAPTOP_DAY_W} W for eight hours, which adds {by_day - alone:.0f} Wh, and then it goes home. The night is as dark as before. {by_day:.0f} Wh.",
            expert=f"Day load only: {by_day:.0f} Wh, night at {OFF_W} W."), with_laptop=True, stays=False, laptop=gone, battery=("elsewhere", "off", 0)),
        _step("The laptop stays on the cable, awake", "after six, charging on in Off Mode", dict(
            novice=f"This time the laptop stays on the desk, and it doesn't fall asleep. Somebody presses the button, the screen goes dark, and they go home. But the button only turns off the lamp. The cable stays live, in blue, and the laptop goes "
                   f"on taking {LAPTOP_AWAKE_W} watts until the morning. In the morning the meter stands at {awake:.0f}, more than half as much again as yesterday.",
            standard=f"The laptop stays on the cable and stays awake. The button puts out the picture and nothing else. For {dark} dark hours the monitor goes on feeding the laptop with {LAPTOP_AWAKE_W} W. The day comes to {awake:.0f} Wh, {awake - by_day:.0f} "
                     f"more than yesterday. In the morning the battery is full.",
            expert=f"Panel off, port live: {OFF_W + LAPTOP_AWAKE_W:g} W for {dark} h, {awake:.0f} Wh a day."), with_laptop=True, stays=True, night_w=LAPTOP_AWAKE_W, laptop=(f"uses {LAPTOP_AWAKE_W} W", "second"), battery=("full", "good", 1), hold=5),
        _step("The line in the menu turned off", "after six, charging off in Off Mode", dict(
            novice=f"There is a line in the monitor's menu for this. With it turned off, the cable goes dead together with the picture, and the meter all but stops. But the laptop is still awake, and now it lives on its battery. That is empty after {battery_lasts(LAPTOP_AWAKE_W):g} "
                   f"hours, at ten at night. In the morning somebody finds a dead laptop.",
            standard=f"With the menu line at Off in Off Mode the cable goes dead with the picture. The day is back at {by_day:.0f} Wh. The laptop stays awake on its battery, {BATTERY_WH} Wh at {LAPTOP_AWAKE_W} W, and it is empty after {battery_lasts(LAPTOP_AWAKE_W):g} hours. Nobody "
                     "was told.",
            expert=f"Off in Off Mode: port dead, {by_day:.0f} Wh. {BATTERY_WH} Wh at {LAPTOP_AWAKE_W} W lasts {battery_lasts(LAPTOP_AWAKE_W):g} h, flat by 22:00."),
              with_laptop=True, stays=True, night_w=LAPTOP_AWAKE_W, charging=False, laptop=("awake, unfed", "warn"), battery=(f"empty after {battery_lasts(LAPTOP_AWAKE_W):g} h", "warn", 0), hold=4),
        _step("Charging on, and the laptop shut down", "after six, the better way", dict(
            novice=f"The remedy isn't in the monitor at all. Turn charging on again and shut down the laptop in the evening. The cable stays live, but nobody takes anything from it. {by_day:.0f} watt-hours, and the battery is full in the morning.",
            standard=f"Charging is on again, and the laptop is shut down in the evening. The cable is live and hardly anything flows. {by_day:.0f} Wh and a full battery. What helped was a setting of the laptop, or a habit, and not one of the monitor.",
            expert=f"Port live, no load: {by_day:.0f} Wh, battery topped up. Fix the sleep policy, not the monitor."),
              with_laptop=True, stays=True, night_w=0, laptop=("shut down", "off"), battery=("full", "good", 1)),
    ])


NIGHTS = [("Is taken home", "home", 0), ("Is shut down", "down", 0), (f"Sleeps, {LAPTOP_ASLEEP_W} W", "asleep", LAPTOP_ASLEEP_W), (f"Stays awake, {LAPTOP_AWAKE_W} W", "awake", LAPTOP_AWAKE_W)]


def _answer(night: str, charging: bool, picture: int):
    night_w = next(w for _, key, w in NIGHTS if key == night)
    stays = night != "home"
    parts = hours(picture, stays, charging)
    wh = day_wh(picture, True, night_w, charging)
    dark = DAY_HOURS - picture
    left = battery_left(picture, night_w, charging)
    if not stays:
        said, tone = f"{wh:.0f} Wh in a day. Nothing hangs on the cable at night, so the menu line makes no difference.", "good"
    elif charging and night_w:
        said, tone = f"{wh:.0f} Wh in a day, and {dark * night_w} of them go into the laptop while the screen is dark. Its battery is full in the morning.", "warn" if dark * night_w > 100 else "good"
    elif left < 1:
        said = f"{wh:.0f} Wh in a day. The laptop is " + (f"empty after {battery_lasts(night_w):g} hours." if left == 0 else f"down to {left:.0%} of its battery in the morning.")
        tone = "warn" if left == 0 else "good"
    else:
        said, tone = f"{wh:.0f} Wh in a day. The laptop takes nothing at night, and its battery is as full as it was.", "good"
    return book(parts), said, tone


WHAT_IF = what_if(
    "What does your laptop do at night?",
    L(novice="Choose what the laptop does when you go home, whether the line in the monitor's menu is on, and how many hours a day there is a picture. Look for the case in which neither setting of the menu line is good.",
      standard="Choose the laptop's night, the menu line and the hours with a picture. For a laptop that stays awake both settings are bad, and for one that sleeps or is shut down both are fine.",
      expert="Night load, off-mode charging and panel hours. The setting only matters with a load on the port."),
    [("night", "At night the laptop", [(label, key) for label, key, _ in NIGHTS], 3),
     ("charging", "USB-C charging in the menu", [("On in Off Mode", True), ("Off in Off Mode", False)], 0),
     ("picture", "Hours with a picture", [(str(n), n) for n in (4, PICTURE_HOURS, 12)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="With a picture, and the monitor's own power",
    second="Power on the cable to the laptop",
    good="Battery full in the morning",
    warn="Meter still running, or the battery empty",
    off="Dark, idle or not there",
    ledger={"With a picture": "on", "Dark, with power on the cable": "second", "Dark, with nothing on the cable": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
