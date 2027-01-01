"""Seventeen gigabytes of one laptop: what the factory loads, what the home line loads, and what expires in between.

The ledger splits the 17 GB by where they were loaded. Minutes are the gigabytes
of the home line divided by its speed, and nothing else.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import COMMON_GB, LIMIT_MONTHS, LINE_MBITS, PERSONAL_GB, PROGRAMS_GB, TOTAL_GB, WINDOWS_GB
from .leveling import L

ACT_PHASE = "load"
ACT_TITLE = "Seventeen gigabytes, and where they are loaded"
INTRO = L(
    novice="A new employee gets a laptop by mail. The company's programs have to get onto it somehow. They can come through the internet line at home, on the first morning at work. Or Dell can load them in "
           "the factory, before the laptop is packed. Follow one laptop, and then a second one that was left on a shelf.",
    standard="With Connected Provisioning Dell loads a company's programs and rules in the factory, and only the personal part is left for the first morning. The prepared laptop carries passes with a date. "
             "Microsoft gives them six months.",
    expert="Factory pre-provisioning over Autopilot: 16.5 of 17 GB off the user's WAN, with a six-month shelf life.")


def split(service: bool, months: float) -> tuple[float, float]:
    """Gigabytes from the factory that can still be used, and gigabytes that come over the home line at the first sign-in."""
    if service and months <= LIMIT_MONTHS:
        return WINDOWS_GB + COMMON_GB, PERSONAL_GB
    return WINDOWS_GB, PROGRAMS_GB


def minutes(gigabytes: float, mbits: float = LINE_MBITS) -> float:
    return gigabytes * 8000 / mbits / 60


def book(factory: float, home: float):
    return ledger("Where the laptop's 17 GB were loaded", "GB", [("In the factory", factory), ("Over the home line", home), ("Not there yet", TOTAL_GB - factory - home)],
                  "Windows and the company's programs", "illustrative")


_SLOWEST = minutes(PROGRAMS_GB)
_CELL = 0.5
_MONTHS = 8


def _cells(gigabytes: float) -> int:
    return round(gigabytes / _CELL)


def _step(label: str, when: str, prose: dict[str, str], *, factory: float, home: float, place: str, box: str, months: int = 0, shelf: str = "", stale: bool = False, line_says: str = "idle",
          loads: str = "", hold: int = 3) -> dict:
    """``place`` is bench, shelf or table; ``stale`` marks the common programs whose passes have run out."""
    spent = minutes(home)
    late = _cells(COMMON_GB) if stale else 0
    missing = _cells(TOTAL_GB - factory - home)
    here = {p: place == p for p in ("bench", "shelf", "table")}
    looks = [
        look("drive", "13 squares have expired" if stale else f"{factory + home:g} of {TOTAL_GB} GB" if factory + home else "empty", tone="warn" if stale else "on" if factory + home else "off",
             cells=[("on", _cells(factory) - late), ("warn", late), ("second", _cells(home)), ("off", missing)]),
        look("calendar", shelf or "no date yet", tone="warn" if months > LIMIT_MONTHS else "good" if months else "off",
             cells=[("good", min(months, LIMIT_MONTHS)), ("warn", max(0, months - LIMIT_MONTHS)), ("off", _MONTHS - months)]),
        look("factory-line", loads or "idle", tone="on" if loads else "off"),
        look("home-line", line_says, tone="off" if line_says == "idle" else "warn" if spent > 10 else "second"),
        look("minutes", f"{spent:.1f} minutes" if home else "not yet", tone="off" if not home else "warn" if spent > 10 else "good", fill=spent / _SLOWEST),
        *[look(p, box if here[p] else "", tone=("warn" if months > LIMIT_MONTHS else "on") if here[p] else "off") for p in here],
    ]
    lines = []
    if loads:
        lines.append(line("factory-line", "bench", weight=1))
    if place == "table":
        lines += [line("shelf", "table", weight=0.4), line("home-line", "table", tone="warn" if spent > 10 else "second", weight=0.1 + 0.3 * spent / _SLOWEST)]
    if place == "shelf":
        lines.append(line("bench", "shelf", weight=0.4))
    return step(L, ACT_PHASE, label, prose, when=when, looks=looks, lines=lines, hold=hold, book=book(factory, home),
                lit=["drive", place, *(["minutes"] if home else []), *(["factory-line"] if loads else []), *(["home-line"] if place == "table" else []), *(["calendar"] if months else [])],
                readouts=[readout("on the laptop", f"{factory + home:g} of {TOTAL_GB} GB"), readout("minutes on the home line", f"{spent:.1f}")])


def simulate() -> list[IdeaState]:
    in_time, personal = split(True, 0.25)
    reset, again = split(True, 7)
    return number([
        step(L, SETUP, "Two ways onto one laptop", dict(
            novice="A laptop needs Windows and the programs of its company before anybody can work on it. There are two lines it can get them through. The one in Dell's factory is thick. The one in the "
                   "employee's living room is thin, and the family is using it too.",
            standard="What a company puts on a laptop can come over Dell's own network in the factory or over the employee's line at home. The bottom row is the laptop's drive.",
            expert="Two delivery paths for the build: factory LAN or user WAN."),
             when="before the order", lit=["factory-line", "bench", "home-line", "table"],
             looks=[look("factory-line", "thick"), look("home-line", f"{LINE_MBITS} Mb/s", tone="second")],
             lines=[line("factory-line", "bench", weight=1), line("home-line", "table", tone="second", weight=0.1)]),
        step(L, SETUP, "Seventeen gigabytes in three parts", dict(
            novice="An average laptop of this kind holds seventeen gigabytes, says Dell. Ten are Windows, green here. Six and a half, yellow, are programs that everybody in the company gets. The last half, in blue, belongs to one person: their "
                   "own settings and the program that only they use. That half can't be loaded before somebody knows who will open the box.",
            standard="Dell once gave 17 GB as the average image: about 10 GB of Windows and 7 GB of programs. In this story 0.5 GB of the seven are personal and have to wait for the person. Each square is "
                     "half a gigabyte: green for Windows, yellow for the common programs, blue for the personal part.",
            expert="17 GB: 10 OS, 6.5 device-targeted, 0.5 user-targeted (split of the 7 illustrative)."),
             when="before the order", lit=["drive"], looks=[look("drive", "10, 6.5 and 0.5 GB", tone="second", cells=[("good", _cells(WINDOWS_GB)), ("on", _cells(COMMON_GB)), ("second", _cells(PERSONAL_GB))])]),
        _step("The laptop is built", "Monday, in the factory", dict(
            novice="The laptop comes off the line, and its drive is empty. All seventeen gigabytes are still to come.", standard="A new laptop with an empty drive. All 17 GB are missing.", expert="Bare drive: 0 of 17 GB."),
              factory=0, home=0, place="bench", box="new"),
        _step("Windows goes on", "Monday, a little later", dict(
            novice="First comes Windows. Without the service that is where the factory would stop, and the box would be closed now.",
            standard="Windows and the drivers go on: 10 GB. A laptop ordered without the service would leave the factory like this.", expert="OS and drivers: 10 GB. Baseline ship state."),
              factory=WINDOWS_GB, home=0, place="bench", box="Windows", loads="10 GB of Windows"),
        _step("The company's programs follow, and the box is sealed", "Monday, before the truck", dict(
            novice="Now the laptop signs in to the company from the factory floor. It is told which programs and rules belong on it, and loads them through the thick line. It also gets passes that say it belongs "
                   "to the company. The passes have a date on them. Then the box is closed.",
            standard="Still in the factory, the laptop enrolls with the company's management service and loads its programs, rules and certificates: 6.5 GB more. Then it is sealed. From here on a clock runs, "
                     "and Microsoft allows six months until the person signs in.",
            expert="Technician flow: enroll, device-targeted apps and policies, reseal. 16.5 of 17 GB. Six-month window opens."),
              factory=in_time, home=0, place="bench", box="sealed", loads="6.5 GB of programs"),
        _step("The first morning, a week later", "the next Monday, at home", dict(
            novice="The employee opens the box, picks a language and types a password. The laptop now knows whose it is and fetches the last half gigabyte. On this line that takes a little more than a minute. Everything "
                   "else was on it before it came through the door.",
            standard="The employee signs in, and only the personal part comes over the home line: 0.5 GB in 1.3 minutes. The other 16.5 GB, 97% of it all, came with the box.",
            expert="User flow: 0.5 GB, 1.3 min at 50 Mb/s. 97% preloaded."),
              factory=in_time, home=personal, place="table", box="ready", months=1, shelf="1 week", line_says="0.5 GB", hold=5),
        _step("Its twin stays in the cupboard", "seven months later, at the company", dict(
            novice="A second laptop from the same delivery was put in a cupboard, for somebody who would be hired some day. Seven months pass. Nothing about the box has changed, and no light blinks. But the passes "
                   "inside have run out, and nobody can see that from outside.",
            standard="A second laptop of the same delivery has waited seven months as a spare. Microsoft's six are over. Its programs are still on the drive, and the certificates they need may not be valid any "
                     "more. The box looks as it did on the first day.",
            expert="Month 7: IME certificates possibly expired. No external sign."),
              factory=in_time, home=0, place="shelf", box="looks the same", months=7, shelf="7 months", stale=True),
        _step("It has to begin again", "the morning after that", dict(
            novice="Now somebody is hired and gets this laptop. Programs report errors, and somebody at the company has to delete its old record and set it back. Then seven gigabytes come through the thin line after "
                   "all. The download alone takes nineteen minutes, and putting the programs in place takes longer. This is the morning the company had paid to avoid.",
            standard="In this story the late laptop is set back to Windows, IT deletes its old record, and all 7 GB of programs come over the home line: 18.7 minutes of download, and the installing on top. Microsoft "
                     "only says that programs may fail, so this is the worse case. The service was paid for and gave nothing.",
            expert="Past the window: delete the Intune record, reset, re-enroll. 7 GB, 18.7 min plus install. Worst case assumed."),
              factory=reset, home=again, place="table", box="starts over", months=7, shelf="7 months", line_says="7 GB", hold=4),
    ])


def _time(spent: float) -> str:
    if spent < 1:
        return "less than a minute"
    if spent < 60:
        n = round(spent)
        return f"about {n} {'minute' if n == 1 else 'minutes'}"
    return f"about {spent / 60:.1f} hours"


def _answer(service: bool, months: float, mbits: int):
    factory, home = split(service, months)
    spent = minutes(home, mbits)
    page = book(factory, home)
    if not service:
        return page, f"Without the service all {PROGRAMS_GB} GB of programs come over the home line, {_time(spent)} of download. Time on the shelf changes nothing.", "second"
    if months > LIMIT_MONTHS:
        return page, f"Too late: the passes have run out, and {home:g} GB come over the home line after all, {_time(spent)} of download.", "warn"
    return page, f"Only {home:g} GB comes over the home line, {_time(spent)} of download.", "good"


WHAT_IF = what_if(
    "Load it your way",
    L(novice="Choose who loads the programs, how long the laptop waits in its box, and how fast the line at home is. Look for the month in which the service stops being worth anything, and for a line that makes it "
             "hardly matter.",
      standard="Choose the service, the time on the shelf and the speed of the home line. The turn comes after the sixth month. On a very fast line there is less to save.",
      expert="WAN download time by provisioning model, shelf time and bandwidth. Install time not counted."),
    [("service", "Programs are loaded", [("in the factory", True), ("at home", False)], 0),
     ("months", "Time on the shelf", [("1 week", 0.25), ("3 months", 3), ("6 months", 6), ("7 months", 7), ("a year", 12)], 0),
     ("mbits", "The line at home", [(f"{n} Mb/s", n) for n in (10, 25, 50, 200, 1000)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Loaded in the factory",
    second="Loaded over the home line",
    good="In time, quick, or Windows in the plan",
    warn="Expired, too late or slow",
    off="Not there yet, or idle",
    ledger={"In the factory": "on", "Over the home line": "second", "Not there yet": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
