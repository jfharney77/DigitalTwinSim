"""One day at a desk, minute by minute, seen by a person and seen by a laptop's camera.

The lock knows only whether a face was seen. Whether somebody was really there is
used afterwards, to count where the lock was right. The ledger splits the 480
minutes into right, open with nobody there, and locked with somebody there.
"""

from __future__ import annotations

from typing import Sequence

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BIG_SCREEN_AT, BIG_SCREEN_MIN, BREAK_MIN, BREAKS_AT, DAY_MIN, HALF_MIN, WALK_AWAY_MIN, WINDOWS_MIN
from .leveling import L

ACT_PHASE = "presence"
ACT_TITLE = "Live the same day five times, and see when the laptop is wrong"
INTRO = L(
    novice="A laptop on an empty desk should be locked, so that nobody who walks by can read it. But how does it know that the desk is empty? This program from Dell looks through the camera: no face for "
           "a minute, and it locks. Watch how good that is, and what happens when you only turn your head.",
    standard="Dell Optimizer locks the laptop a minute after its camera last saw a face. That is far nearer to the truth than a clock that waits for ten quiet minutes. But the camera does not know that "
             "you have left. It knows that it sees no face.",
    expert="Walk Away Lock: a 60 s face-absence timer in place of a 10 min idle timer. Fewer exposed minutes, new false locks.")

ABSENT = frozenset(m for start in BREAKS_AT for m in range(start, start + BREAK_MIN))
AT_BIG_SCREEN = frozenset(range(BIG_SCREEN_AT, BIG_SCREEN_AT + BIG_SCREEN_MIN))


def faces(turned_away: bool) -> list[bool]:
    """What the camera reports, minute by minute. This is all that the lock is ever told."""
    return [m not in ABSENT and not (turned_away and m in AT_BIG_SCREEN) for m in range(DAY_MIN)]


def locked(signal: Sequence[bool], wait: int) -> list[bool]:
    """Locked once the signal has been missing for ``wait`` minutes, open again when it is back."""
    out, missing = [], 0
    for seen in signal:
        out.append(not seen and missing >= wait)
        missing = 0 if seen else missing + 1
    return out


def judge(is_locked: Sequence[bool]) -> list[str]:
    """Compare the lock with who was really there: work, away, exposed or locked-out, for each minute."""
    return [("exposed" if not shut else "away") if m in ABSENT else ("locked-out" if shut else "work") for m, shut in enumerate(is_locked)]


def book(day: Sequence[str]):
    exposed, out = day.count("exposed"), day.count("locked-out")
    return _ledger(len(day) - exposed - out, exposed, out)


def _ledger(right: int, exposed: int, out: int):
    return ledger("The minutes of the day", "minutes", [("As it should be", right), ("Open with nobody there", exposed), ("Locked with somebody there", out)], "At the desk or on a break", "arithmetic")


_TONE = {"work": "good", "away": "off", "exposed": "warn", "locked-out": "on"}


def _runs(day: Sequence[str]) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for kind in day:
        if out and out[-1][0] == _TONE[kind]:
            out[-1] = (out[-1][0], out[-1][1] + 1)
        else:
            out.append((_TONE[kind], 1))
    return out


def _half(region: str, day: Sequence[str]):
    exposed, out = day.count("exposed"), day.count("locked-out")
    said = f"{exposed} open" + (f", {out} locked out" if out else "")
    return look(region, said, tone="on" if out else "warn" if exposed >= WINDOWS_MIN else "good", cells=_runs(day))


_KEYS = [line("keys", "clock", tone="second", weight=0.2), line("clock", "lock", tone="second", weight=0.2)]
_CAM = [line("camera", "optimizer", tone="second", weight=0.3), line("optimizer", "lock", tone="second", weight=0.3)]


def _step(label: str, when: str, day: list[str], prose: dict[str, str], *, camera: tuple[str, str], optimizer: tuple[str, str], clock: tuple[str, str], keys: tuple[str, str], lock: tuple[str, str],
          chair: tuple[str, str], big: tuple[str, str], door: tuple[str, str], lines, hold: int = 3) -> dict:
    said = dict(camera=camera, optimizer=optimizer, clock=clock, keys=keys, lock=lock, chair=chair, door=door)
    looks = [look(k, *v) for k, v in said.items()] + [look("big-screen", *big), _half("morning", day[:HALF_MIN]), _half("afternoon", day[HALF_MIN:])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=[k.region_id for k in looks if k.tone != "off"], looks=looks, lines=lines, hold=hold, book=book(day),
                readouts=[readout("open with nobody there", f"{day.count('exposed')} min"), readout("locked with somebody there", f"{day.count('locked-out')} min")])


def by_clock() -> list[str]:
    """Only Windows: it waits for the keys to be still. At the desk somebody touches one at least every ten minutes."""
    return judge(locked([m not in ABSENT for m in range(DAY_MIN)], WINDOWS_MIN))


def by_camera(turned_away: bool, sensor: bool = True) -> list[str]:
    return judge(locked(faces(turned_away), WALK_AWAY_MIN)) if sensor else by_clock()


def simulate() -> list[IdeaState]:
    plain = ["away" if m in ABSENT else "work" for m in range(DAY_MIN)]
    return number([
        step(L, SETUP, "An open laptop and an empty chair", dict(
            novice="You are looking down on a desk from above. Somebody has gone for coffee and left the laptop open. Whoever walks past can read the mail, or send one. A locked laptop would ask for a "
                   "password or a face first.",
            standard="A desk seen from above. The chair is empty and the laptop is open. Anyone who comes through the door can read it and write in its owner's name.",
            expert="Unattended, unlocked session: the exposure to be cut."),
             when="any day", lit=["lock", "chair", "door"], looks=[look("lock", "open", tone="warn"), look("chair", "empty", tone="off"), look("door", "to the coffee", tone="second")],
             lines=[line("chair", "door", tone="second", weight=0.4)]),
        step(L, SETUP, "Two ways to guess", dict(
            novice="The laptop can guess in two ways. Windows listens to the keys and the mouse, and locks when they have been still for a long time. Dell Optimizer looks through the camera and locks when it "
                   "has seen no face for a while.",
            standard="Windows waits until keys and mouse have been still for a set time. Dell Optimizer uses a camera with a sensor and waits until no face has been seen. Neither of them knows whether you are "
                     "there.",
            expert="Idle timer on input versus absence timer on face detection."),
             when="any minute", lit=["keys", "clock", "camera", "optimizer", "lock"], looks=[look("keys", "touched?", tone="second"), look("clock", "waits", tone="second"), look("camera", "a face?", tone="second"),
                                                                                            look("optimizer", "waits", tone="second"), look("lock", "is told", tone="second")],
             lines=[*_KEYS, *_CAM]),
        step(L, SETUP, "The day to compare", dict(
            novice="Below is one working day, with a small cell for each minute and half an hour in each row. Green is somebody at work. The six dark stretches are breaks of a quarter of an hour. A perfect lock "
                   "would be open in the green and shut in the dark.",
            standard="The day has 480 minutes, a cell for each and 30 to a row. Green is work, and the six dark stretches are breaks of 15 minutes. A perfect lock would give exactly this picture.",
            expert="Ground truth: 390 min present, 6 × 15 min absent."),
             when="08:30 to 17:30", lit=["morning", "afternoon"], looks=[look("morning", "3 breaks", tone="good", cells=_runs(plain[:HALF_MIN])), look("afternoon", "3 breaks", tone="good", cells=_runs(plain[HALF_MIN:]))]),
        _step("Only the clock of Windows", "Monday, 10:05", by_clock(), dict(
            novice="On Monday only Windows is watching. It locks after ten quiet minutes. So in each break the laptop stands open for ten minutes with nobody there. Those are the orange cells: an hour in the "
                   "whole day.",
            standard="Windows alone, set to ten minutes. Every break starts with ten open minutes, in orange. Six breaks make 60.",
            expert="10 min idle timer: 6 × 10 = 60 min exposed."),
              camera=("not used", "off"), optimizer=("off", "off"), clock=("5 of 10 min", "second"), keys=("still", "off"), lock=("still open", "warn"), chair=("empty", "off"), big=("not there", "off"),
              door=("out for 5 min", "second"), lines=[*_KEYS, line("chair", "door", tone="second", weight=0.4)]),
        _step("One minute after the face has gone", "Tuesday, 10:05", by_camera(False), dict(
            novice="On Tuesday Dell Optimizer is on. The camera sees the face leave, and one minute later the laptop locks. Six breaks now leave six open minutes in all. The orange has nearly vanished.",
            standard="Walk Away Lock is on, with Dell's 60 seconds. The camera loses the face, and a minute later the laptop is locked. 60 open minutes have become 6.",
            expert="WAL at 60 s: 6 × 1 = 6 min exposed, down 90%."),
              camera=("no face", "off"), optimizer=("1 min is up", "second"), clock=("5 of 10 min", "off"), keys=("still", "off"), lock=("locked", "good"), chair=("empty", "off"), big=("not there", "off"),
              door=("out for 5 min", "second"), lines=[*_CAM, line("chair", "door", tone="second", weight=0.4)], hold=4),
        _step("Turned to the big screen", "Wednesday, 10:35", by_camera(True), dict(
            novice="On Wednesday there is a big screen far to the left. From half past ten somebody spends an hour reading on it, with their back almost to the laptop. The camera sees no face, so after a minute the "
                   "laptop locks, although its owner sits right there. The yellow cells are minutes of being locked out.",
            standard="A big screen stands far to the left, and an hour is spent reading on it with the face turned away by more than 90 degrees. The camera sees no face and the laptop locks after a minute: 59 minutes "
                     "in yellow. In life one touches a key and signs in, and a little later it happens again.",
            expert="Yaw over 90°: face not detected, false lock. Worst case 59 min of one 60 min stretch."),
              camera=("no face", "off"), optimizer=("1 min is up", "second"), clock=("5 of 10 min", "off"), keys=("still", "off"), lock=("locked", "on"), chair=("looks left", "on"), big=("is read", "second"),
              door=("nobody", "off"), lines=[*_CAM, line("chair", "big-screen", tone="second", weight=0.4)], hold=5),
        _step("The laptop is moved", "Thursday, 10:35", by_camera(False), dict(
            novice="On Thursday the laptop stands next to the big screen. Now the camera sees the face from the side, and a face from the side is enough. The yellow is gone. If the desk has no room for that, the "
                   "program can be told to stop looking while a big screen is connected.",
            standard="The laptop is moved closer to the big screen, so that the camera sees the face at less than 90 degrees. The lock is right again. The other way is a setting that turns the detection off while an "
                     "outside monitor is connected.",
            expert="Yaw under 90°: detection holds. Alternative: disable detection with external monitors."),
              camera=("face, sideways", "second"), optimizer=("sees you", "second"), clock=("5 of 10 min", "off"), keys=("still", "off"), lock=("open", "good"), chair=("looks left", "good"), big=("is read", "second"),
              door=("nobody", "off"), lines=[line("chair", "camera", tone="second", weight=0.3), *_CAM, line("chair", "big-screen", tone="second", weight=0.4)]),
        _step("Somebody has switched it off", "at the next desk, 10:05", by_camera(True, sensor=False), dict(
            novice="At the next desk nobody moved the laptop. After a morning of being locked out, the owner switched the camera lock off for good. Now there is no yellow and all the orange is back. A guard that "
                   "bothers people gets sent home, and then it guards nothing.",
            standard="A colleague with the same big screen had enough after one morning and switched Walk Away Lock off. The laptop is back to Windows' ten minutes and 60 open minutes a day.",
            expert="User disables WAL after false locks: back to 60 min exposed."),
              camera=("not used", "off"), optimizer=("switched off", "warn"), clock=("5 of 10 min", "second"), keys=("still", "off"), lock=("still open", "warn"), chair=("empty", "off"), big=("there", "off"),
              door=("out for 5 min", "second"), lines=[*_KEYS, line("chair", "door", tone="second", weight=0.4)], hold=4),
    ])


def tally(wait: int, break_min: int, stretch: int) -> tuple[int, int, int]:
    """Right, exposed and locked-out minutes of a day with six breaks and an hour turned away, ``stretch`` minutes at a time."""
    exposed = len(BREAKS_AT) * min(wait, break_min)
    out = (BIG_SCREEN_MIN // stretch) * max(0, stretch - wait) if stretch else 0
    return DAY_MIN - exposed - out, exposed, out


def _answer(wait: int, break_min: int, stretch: int):
    right, exposed, out = tally(wait, break_min, stretch)
    times = BIG_SCREEN_MIN // stretch if out else 0
    said = f"Open with nobody there for {exposed} minutes"
    if times:
        return _ledger(right, exposed, out), f"{said}, and locked in front of its owner {'once' if times == 1 else f'{times} times'}.", "on"
    return _ledger(right, exposed, out), f"{said}, and never locked in front of its owner.", "warn" if exposed >= 30 else "good"


WHAT_IF = what_if(
    "Your day at the desk",
    L(novice="Choose how long the program waits, how long your breaks are, and how long you turn away from the laptop at a time. A short wait protects you more, and it also locks you out more often. Look for "
             "a wait that is just longer than your longest look away.",
      standard="Choose the wait, the length of the six breaks and how long you look away at a time, an hour of it in all. The wait that suits you is just over your longest look away.",
      expert="Trade-off of absence timeout against false locks. Optimum: just above the longest off-axis stretch."),
    [("wait", "Lock after", [(f"{n} min", n) for n in (1, 2, 3, 5, 10)], 0),
     ("breaks", "Each of the six breaks", [("5 min", 5), ("15 min", 15), ("30 min", 30)], 1),
     ("stretch", "You look away for", [("never", 0), ("1 min at a time", 1), ("2 min at a time", 2), ("5 min at a time", 5), ("15 min at a time", 15), ("a whole hour", 60)], 3)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Locked, with its owner sitting there",
    second="What the laptop goes by, or a way out",
    good="Somebody at work, or a lock that is right",
    warn="Open with nobody there",
    off="A break with the laptop locked, or not in use",
    ledger={"As it should be": "good", "Open with nobody there": "warn", "Locked with somebody there": "on"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
