"""Twelve screens in a studio, and how many of them anybody can vouch for.

The ledger counts screens that were checked and are right, checked and off, and
not checked. The point is the last row: it is the one that people leave full.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DRIFTED_ONE_IN, HOURS_PER_SCREEN, MORNING_HOURS, MOST_TRIES, SCREENS, SESSION_MIN
from .leveling import L

ACT_PHASE = "night"
ACT_TITLE = "Who checks the screens, and how many get checked"
INTRO = L(
    novice="People who work with pictures need screens that show the right colors. Screens change slowly, each in its own way, and nobody notices. The cure is to measure them, which is "
           "dull, so it seldom happens. This monitor has a small meter hidden in its lower edge, and it measures itself at night.",
    standard="The U3226Q has a color meter in its lower edge. On a schedule, once it has gone to sleep, it swings the meter out, measures itself and corrects what is off. The colors are no "
             "better than a careful person would get. What changes is that every screen is checked.",
    expert="Built-in colorimeter with scheduled standby validation and auto-recalibration. Coverage is the gain, accuracy is not.")

Counts = tuple[int, int, int]


def drifted(screens: int) -> list[int]:
    """Which screens are off after 200 hours, counted from 0. An invention: one in six."""
    return [i for i in range(screens) if i % DRIFTED_ONE_IN == 2]


def by_hand(screens: int, hours: int) -> Counts:
    """A person goes round with a meter, from the first desk on, for as long as the hours last."""
    done = min(screens, hours // HOURS_PER_SCREEN)
    off = sum(i < done for i in drifted(screens))
    return done - off, off, screens - done


def by_themselves(screens: int, upright: int = 0) -> Counts:
    """Every screen checks itself, except those turned upright (the last desks)."""
    done = screens - min(upright, screens)
    off = sum(i < done for i in drifted(screens))
    return done - off, off, screens - done


def corrected(counts: Counts, tries_needed: int = 1) -> Counts:
    """After Auto Recalibrate: a screen that is off gets three tries, and then a warning."""
    right, off, unchecked = counts
    return (right + off, 0, unchecked) if tries_needed <= MOST_TRIES else counts


def book(counts: Counts):
    return ledger("What the studio knows about its screens", "screens", [("Checked and right", counts[0]), ("Checked and off", counts[1]), ("Not checked", counts[2])],
                  "All the screens in the studio", "illustrative")


def _runs(tones: list[str]) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for t in tones:
        if out and out[-1][0] == t:
            out[-1] = (t, out[-1][1] + 1)
        else:
            out.append((t, 1))
    return out


def _desks(counts: Counts) -> list[tuple[str, int]]:
    done = counts[0] + counts[1]
    bad = drifted(SCREENS) if counts[1] else []
    return _runs(["off" if i >= done else "warn" if i in bad else "good" for i in range(SCREENS)])


def _step(label: str, when: str, counts: Counts, hours: int, prose: dict[str, str], lit: list[str], looks: list, lines: list, session: str = "none", hold: int = 3) -> dict:
    known = counts[0] + counts[1]
    tone = "warn" if counts[1] else "good" if known == SCREENS else "on" if known else "off"
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, hold=hold, book=book(counts), lines=lines,
                looks=[look("studio", tone=tone, text=f"{known} of {SCREENS} checked", cells=_desks(counts)),
                       look("list", f"{counts[0]} right, {counts[1]} off, {counts[2]} unknown", tone=tone, fill=known / SCREENS),
                       look("person", ("1 hour" if hours == 1 else f"{hours} hours") if hours else "not needed" if known else "busy elsewhere", tone="second" if hours else "off"), *looks],
                readouts=[readout("screens nobody can vouch for", str(counts[2])), readout("hours of a person's time", str(hours)), readout("a night's session on one screen", session)])


_IN_USE = [look("panel", "in use", tone="second"), look("meter", "folded in", tone="off"), look("spot", tone="off")]
_MEASURING = [look("panel", "asleep", tone="off"), look("meter", "folded out", tone="on"), look("spot", tone="on")]
_OUT = line("meter", "spot", tone="on", weight=0.5)
_REPORT = line("studio", "list", tone="good", weight=0.6)


def simulate() -> list[IdeaState]:
    session = f"at least {SESSION_MIN} minutes"
    night = by_themselves(SCREENS)
    fixed = corrected(night)
    upright = corrected(by_themselves(SCREENS, 1))
    return number([
        step(L, SETUP, "A screen with a meter in its edge", dict(
            novice="On the left is one monitor, seen from the front. On the right is the studio it belongs to, with twelve of them. In its lower edge, folded away, sits a small eye that can "
                   "measure color. It also has a clock for its schedule, and it keeps its own results.",
            standard="One U3226Q up close, and the studio with twelve of them. Its lower edge holds a color meter, folded in. The schedule and the results are kept in the monitor, so no "
                     "computer is needed.",
            expert="U3226Q: integrated colorimeter, on-board scheduler and calibration LUT, 12 seats."),
             when="moving in", lit=["monitor", "meter", "schedule", "results", "studio"],
             looks=[look("meter", "folded in", tone="on"), look("schedule", "every 200 h", tone="second"), look("studio", "12 screens", tone="second", cells=[("second", SCREENS)])]),
        step(L, SETUP, "How it measures itself", dict(
            novice="When its time has come, the meter swings out in front of the glass, like a doctor's mirror. It has to warm up for 20 minutes first. Then the screen shows one color "
                   "after another at that spot, and the meter compares what it sees with what it should see.",
            standard="The meter swings out over one spot near the lower edge. After 20 minutes of warming up it reads test colors there and compares them with the target.",
            expert="Meter deploys over a single patch, 20 or 30 min warm-up, then a patch sequence."),
             when="the first try", lit=["meter", "spot", "schedule"], looks=[look("meter", "folded out", tone="on"), look("spot", tone="on"), look("schedule", "now", tone="second")],
             lines=[_OUT]),
        _step("200 hours later, all look fine", "Monday morning", (0, 0, SCREENS), 0, dict(
            novice="Five weeks of work have gone by. The screens have all changed a little, and your eyes have got used to it. Ask anyone in the room which screen is right and they will say: "
                   "all of them, I think. That is why the desks are dark here. Nobody knows.",
            standard="After 200 hours of work each screen has drifted at its own pace. They look fine, because eyes adapt. Not one of the twelve has been checked, so all of them are dark.",
            expert="T+200 h: 12 unverified displays."),
              ["studio", "list", "panel"], [*_IN_USE, look("schedule", "200 h are up", tone="on")], []),
        _step("Someone goes round with a meter", "Monday, by noon", by_hand(SCREENS, MORNING_HOURS), MORNING_HOURS, dict(
            novice="So a colleague takes a meter from the drawer and starts at the first desk. Hang it up, wait for it to warm up, measure, write it down. By lunch four screens are done. One of "
                   "them was off, in orange. Then the phone rings, and the other eight stay as they were.",
            standard="The usual way: a person with a hand-held meter and a laptop, about an hour for each screen. After a morning four are done and one of those was off. Eight are still "
                     "unknown, and in most studios they stay that way.",
            expert="Manual pass: 4 of 12 in 4 h, 1 out of tolerance."),
              ["person", "studio", "list"], [*_IN_USE, look("schedule", "200 h are up", tone="on")], [line("person", "monitor", tone="second", weight=0.5), _REPORT]),
        _step("At night every screen checks itself", "the other way, 03:00", night, 0, dict(
            novice="Now without the colleague. The studio is empty and the screens are asleep. On every desk the small eye swings out, warms up and measures. By morning all twelve are known: "
                   "ten are right and two are off. Nobody had to remember it, and nobody stayed late.",
            standard="The same twelve screens, on their own schedule. In standby each one swings its meter out, warms up and measures. Not one is left unknown: ten are right, two are "
                     "off, and no one was there.",
            expert="Unattended standby validation: 12 of 12, 2 out of tolerance, 0 h labor."),
              ["studio", "list", "meter", "spot", "schedule"], [*_MEASURING, look("schedule", "03:00", tone="on"), look("results", "off", tone="warn")], [_OUT, _REPORT], session, hold=5),
        _step("The two that are off correct themselves", "the same night, 03:20", fixed, 0, dict(
            novice="A screen that finds itself off doesn't wait for morning. It adjusts its colors, which takes six minutes, and measures again. After three tries that don't work it puts up "
                   "a warning. Here one try was enough on both.",
            standard="With Auto Recalibrate on, a screen that is off corrects itself in about 6 minutes. If it is still off after three tries, it shows a warning. Here both are "
                     "right after one.",
            expert="Auto Recalibrate above dE 2, 6 min Express, max 3 attempts."),
              ["studio", "list", "meter", "spot", "results"], [*_MEASURING, look("schedule", "03:20", tone="on"), look("results", "fixed", tone="good")], [_OUT, _REPORT], session),
        _step("One screen stands upright", "a month later", upright, 0, dict(
            novice="An editor has turned one screen on its side to read long pages. That way up the meter does not work, says Dell's guide. So this screen, the dark square, is skipped night after night. If "
                   "nobody turns it back once in a while, it's the one unknown screen in the room.",
            standard="The screen on the last desk has been turned upright, and Dell's guide says that calibration does not work that way. It is skipped every night until somebody turns it back. "
                     "Eleven are known and one is not.",
            expert="Portrait: calibration unsupported. 11 of 12."),
              ["studio", "list"], [*_MEASURING, look("schedule", "03:00", tone="on"), look("results", "right", tone="good")], [_OUT, _REPORT], "none on that one"),
        _step("Who checks the meter?", "once a year", upright, HOURS_PER_SCREEN, dict(
            novice="There is a second thing the list can't tell you. All the good news comes from those small meters, and each reads one spot at the bottom of its screen. If one of them were wrong, its "
                   "list would still say right. So once a year someone holds a better meter next to it and compares. The person is back, only much less often.",
            standard="Every green desk rests on the word of its own meter, which reads one spot near the lower edge. A meter that has gone wrong would still report that all is well. Dell's software "
                     "can compare it with a better meter, so a person is needed after all, if rarely.",
            expert="Common-mode risk: reference the internal meter to an external one, or trust it."),
              ["person", "meter", "list"], [look("panel", "in use", tone="second"), look("meter", "on trial", tone="on"), look("spot", tone="on")],
              [_OUT, line("person", "monitor", tone="second", weight=0.5)], "none", hold=4),
    ])


def _answer(screens: int, how: int, upright: int):
    if how:
        counts = by_hand(screens, how)
        done, unknown = screens - counts[2], counts[2]
        tail = "Every screen is known." if not unknown else f"{unknown} {'is' if unknown == 1 else 'are'} still unknown."
        return book(counts), f"{done} checked in {done * HOURS_PER_SCREEN} {'hour' if done == 1 else 'hours'} of somebody's time, and {counts[1] or 'none'} found off. {tail}", "good" if not unknown else "warn"
    counts = by_themselves(screens, upright)
    if counts[2] == screens:
        return book(counts), "Nothing is checked, because every screen here stands upright.", "off"
    tail = f"{counts[2]} upright {'screen was' if counts[2] == 1 else 'screens were'} skipped." if counts[2] else "None is left out."
    return book(counts), f"By morning {screens - counts[2]} {'is' if screens - counts[2] == 1 else 'are'} known, {counts[1] or 'none'} of them off, and nobody spent an hour on it. {tail}", "warn" if counts[2] else "good"


WHAT_IF = what_if(
    "Your own studio",
    L(novice="Choose how many screens you have, who checks them, and how many of them stand upright. Find out from how many screens on a person no longer gets round in a morning.",
      standard="Choose the number of screens, who checks them, and how many stand upright. With one or two screens a person does as well. The difference grows with each one.",
      expert="Fleet size, labor hours, portrait units. Manual coverage saturates at hours over 1 h per unit."),
    [("screens", "Screens in the studio", [(str(n), n) for n in (1, 2, 4, 8, SCREENS, 30)], 4),
     ("how", "Who checks them", [("a person, 2 hours", 2), ("a person, 4 hours", 4), ("a person, 8 hours", 8), ("each one by itself", 0)], 3),
     ("upright", "Screens turned upright", [(str(n), n) for n in (0, 1, 3)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The meter, and the clock that wakes it",
    second="A screen in use, or a hand-held meter",
    good="Checked and right",
    warn="Checked and off",
    ledger={"Checked and right": "good", "Checked and off": "warn", "Not checked": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
