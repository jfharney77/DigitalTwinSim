"""Graded labs for the G-SYNC twin (``docs/LAB_PATTERN.md``,
``future_enhancements/27``).

The trace page plays one fixed panel. A lab states a goal and leaves the
panel to the reader: set the variable-refresh range and a frame-rate cap,
the engine presents the frames, and ``grade_scenario`` scores the result.

Pure module, same rule as ``engine.py``: no FastAPI, no IO, no clock, no
randomness (AST-checked in ``tests/test_labs.py``). ``main.py`` is the only
caller that touches HTTP, and the static build runs this same module in the
browser.

* ``measure()`` turns one run into named numbers. The work rate is frames
  shown per second of the run on the variable-refresh path, waits included.
  A run with no frames delivers nothing and a cap set too low delivers less.
  It is an illustrative proxy, not a benchmark.
* ``LABS``: three labs of rising difficulty. Every criterion cites an entry
  of ``presets.EXPLAINS`` and carries its equation verbatim.
* ``REFERENCE_SOLUTIONS`` / ``GAMING_ATTEMPTS`` stay server-side.

Every range, hold limit and threshold here is illustrative. None describes
what a shipped monitor does.
"""

from __future__ import annotations

from twinkit.labs import Criterion, Lab, LabGoal, LabResult, Objective, grade

from .engine import scenario_summary, simulate_scenario
from .leveling import L
from .models import FramesState, RunSummary, Scenario
from .presets import EXPLAINS

_EQ = {e.id: e.equation for e in EXPLAINS}


# --- measurement -------------------------------------------------------------

def measure(
    scenario: Scenario, trace: list[FramesState], summary: RunSummary
) -> dict[str, float]:
    """One run as named numbers. Keys are the wire names criteria refer to.

    Counts and waits come from the last step of the trace, which totals the
    whole run; the rate comes from the run's summary, read off the same
    frame records.
    """
    last = trace[-1]
    return {
        "framesPerSecond": float(summary.frames_per_second),
        "framesShown": float(last.frames_rendered),
        "framesInRange": float(last.frames_in_range),
        "framesBelowRange": float(last.frames_below_range),
        "framesAboveRange": float(last.frames_above_range),
        "tornFramesInRange": float(last.torn_frames),
        "repeatedScans": float(last.repeated_scans),
        "repeatCollisions": float(last.repeat_collisions),
        "msWaitedOutsideRange": float(last.ms_waited_outside_range),
        "strobedScans": float(last.strobed_scans),
        "unaccountedTicks": float(
            last.variable.elapsed_ticks - last.variable.render_ticks
            - last.variable.wait_ticks
        ),
        "minRefreshHz": float(scenario.min_refresh_hz),
        "maxRefreshHz": float(scenario.max_refresh_hz),
        "frameCapFps": float(scenario.frame_cap_fps),
        "slowFrames": float(scenario.low_frames),
        "fastFrames": float(scenario.fast_frames),
    }


# --- criteria shared between labs ---------------------------------------------

def _work(floor: float) -> Criterion:
    return Criterion(
        id="work", label="Delivered work: frames shown per second",
        metric="framesPerSecond", op=">=", threshold=floor, unit="frames/s",
        weight=2.0, guards_work=True,
        explain_id="work-rate", equation=_EQ["work-rate"],
        why=L(
            standard=(
                "The work is frames reaching the screen, divided by the "
                "time the run took with every wait included. A run with "
                "no frames scores zero, and a cap far below what the GPU "
                "produces lowers it, so slowing the game down is not a "
                "way through."
            ),
            novice=(
                "This line checks that pictures are still getting to the "
                "screen at a good pace. It counts the frames shown and "
                "divides by how long the run took, including any "
                "waiting. If the game draws nothing the figure is zero. "
                "If you slow the game right down to avoid trouble, the "
                "figure falls below the mark, and that does not count as "
                "solving the problem."
            ),
            expert="frames ÷ elapsed ≥ floor. Idle is 0; an over-tight cap fails here.",
        ),
    )


def _all_frames() -> Criterion:
    return Criterion(
        id="all-frames", label="The whole frame list is played",
        metric="framesShown", op=">=", threshold=68, unit="frames",
        explain_id="ledger", equation=_EQ["ledger"],
        why=L(
            standard=(
                "The lab is about one fixed stretch of play. Removing the "
                "frames that cause trouble would remove the problem "
                "instead of solving it, so the count of frames shown is "
                "measured."
            ),
            novice=(
                "The exercise uses one set stretch of a game. If you take "
                "out the frames that cause the trouble, there is nothing "
                "left to fix. So the grader counts the frames that were "
                "shown and needs all of them."
            ),
            expert="Frame count measured. Dropping the awkward frames is not a solution.",
        ),
    )


def _none_above() -> Criterion:
    return Criterion(
        id="none-above", label="No frame arrives above the ceiling",
        metric="framesAboveRange", op="<=", threshold=0, unit="frames",
        weight=2.0, explain_id="frame-cap", equation=_EQ["frame-cap"],
        why=L(
            standard=(
                "A frame that finishes sooner than one scan takes lands "
                "while a scan is under way, and waits or tears. A cap at "
                "or under the panel's maximum makes every such frame take "
                "one cap period, which puts it back inside the range."
            ),
            novice=(
                "When the game finishes a frame before the monitor has "
                "finished drawing the last one, that frame has to wait or "
                "be shown in two pieces. A speed limit on the game, set "
                "no higher than the fastest the monitor can draw, means "
                "no frame is ever ready too early."
            ),
            expert="t < scan period lands mid-scan. Cap ≤ max Hz lifts every such frame into range.",
        ),
    )


# --- lab 1: cap under the ceiling ------------------------------------------------

_CAP_START = Scenario()

CAP_UNDER_THE_CEILING = Lab(
    id="cap-under-the-ceiling",
    title="Cap under the ceiling",
    difficulty=1,
    goal=LabGoal(
        statement=L(
            standard=(
                "The lab starts with the trace's own panel, the twin's "
                "illustrative 48 to 360 Hz range, and no "
                "frame-rate cap. Some frames finish faster than the panel "
                "can scan, and those wait or tear. Keep every frame out "
                "of that band without giving up frames the display could "
                "have shown."
            ),
            novice=(
                "The starting setup is the made-up monitor from the main "
                "page (48 to 360 redraws a second), "
                "with no speed limit on the game. For part of the run the "
                "game is faster than the monitor, and those frames have "
                "to wait or get cut in two. Stop that from happening, but "
                "do not slow the game down more than you need to."
            ),
            expert="Twin's 48 to 360 Hz panel, no cap: fast frames land mid-scan. Remove them at the least cost in frames.",
        ),
        constraints=[
            L(
                standard="All 68 frames are played, the 16 fast ones included.",
                novice=(
                    "Keep the whole stretch of play: all 68 frames, "
                    "including the 16 very fast ones."
                ),
                expert="68 frames, 16 of them fast.",
            ),
            L(
                standard="The panel's maximum stays at 360 Hz or lower, and no frame arrives above it.",
                novice=(
                    "The monitor may not be faster than 360 redraws a "
                    "second. No frame may be ready before the monitor is."
                ),
                expert="Max ≤ 360 Hz; 0 frames above range.",
            ),
        ],
        delivered_work=L(
            standard=(
                "Delivered work is frames shown per second of the run, "
                "and it must reach 120."
            ),
            novice=(
                "The screen still has to get its pictures. The grader "
                "divides the frames shown by the length of the run and "
                "needs at least 120 a second."
            ),
            expert="Work ≥ 120 frames/s over the run.",
        ),
    ),
    criteria=[
        _work(120),
        _all_frames(),
        Criterion(
            id="fast-frames", label="The fast frames are played",
            metric="fastFrames", op=">=", threshold=16, unit="frames",
            explain_id="ceiling", equation=_EQ["ceiling"],
            why=L(
                standard=(
                    "The fast frames are the ones that land mid-scan. The "
                    "lab asks you to deal with them, so the scenario has "
                    "to contain them."
                ),
                novice=(
                    "The very fast frames are the ones that cause the "
                    "trouble this exercise is about. They have to stay in "
                    "the run, and the grader checks that they did."
                ),
                expert="Fast-frame count measured; they are the case under test.",
            ),
        ),
        Criterion(
            id="same-panel", label="The panel's maximum refresh",
            metric="maxRefreshHz", op="<=", threshold=360, unit="Hz",
            explain_id="range", equation=_EQ["range"],
            why=L(
                standard=(
                    "A faster panel shortens the scan and moves the "
                    "ceiling up. The lab is about what to do with the "
                    "panel you have, so its maximum is measured."
                ),
                novice=(
                    "A faster monitor would be ready sooner and some of "
                    "the trouble would go away. This exercise is about "
                    "making the best of the monitor you already have, so "
                    "the grader checks you did not swap it for a faster "
                    "one."
                ),
                expert="Max Hz measured. Buying a higher ceiling is outside the lab.",
            ),
        ),
        _none_above(),
    ],
    objective=Objective(
        label="Frames shown per second", metric="framesPerSecond",
        direction="maximize", par=125.4, worst=120, unit="frames/s",
        explain_id="work-rate", equation=_EQ["work-rate"],
    ),
    hints=[
        L(
            standard=(
                "Step to the fast frames and read the above-range count "
                "and the wait outside the range. Those frames finished "
                "sooner than one scan takes."
            ),
            novice=(
                "Play the run to the step with the fast frames. The "
                "telemetry counts frames above the range and adds up how "
                "long they waited. Those are frames that were ready "
                "before the monitor was."
            ),
            expert="At the fast-frame step, above-range frames are those with t < scan period.",
        ),
        L(
            standard=(
                "A frame-rate cap makes a fast frame take one cap period. "
                "Any cap at or under the panel's maximum clears the "
                "above-range count."
            ),
            novice=(
                "A speed limit on the game makes each fast frame take a "
                "little longer. Any limit that is no higher than the "
                "monitor's fastest rate gets rid of the frames above the "
                "range."
            ),
            expert="Cap ≤ max Hz zeroes the above-range count.",
        ),
        L(
            standard=(
                "A lower cap than necessary holds back frames the panel "
                "could have shown. Set the cap as close to the panel's "
                "maximum as it will go."
            ),
            novice=(
                "If the speed limit is lower than it needs to be, the "
                "game is slowed for nothing and fewer pictures reach the "
                "screen. Put the limit as near to the monitor's fastest "
                "rate as you can."
            ),
            expert="Cap = max Hz loses nothing; lower trades frames for no gain.",
        ),
    ],
    start=_CAP_START.model_dump(by_alias=True),
)


# --- lab 2: move the floor ------------------------------------------------------

_FLOOR_START = Scenario()

MOVE_THE_FLOOR = Lab(
    id="move-the-floor",
    title="Move the floor",
    difficulty=2,
    goal=LabGoal(
        statement=L(
            standard=(
                "The lab starts with the trace's own panel, whose 48 Hz "
                "minimum is the one most G-SYNC Compatible monitors list "
                "and not the Pulsar monitors' listed 1 Hz. The slow "
                "frames fall under its minimum refresh, so the display "
                "re-scans old frames to fill the gaps. Choose a minimum "
                "that needs fewer repeat scans, without more frames "
                "arriving during a repeat."
            ),
            novice=(
                "The starting setup is the made-up monitor from the main "
                "page. Its slowest rate, 48 redraws a second, is what most "
                "G-SYNC Compatible monitors list; the real Pulsar monitors "
                "list 1. "
                "When the game slows down, this monitor cannot wait long "
                "enough, so it draws the old picture again to fill in. "
                "Pick a slowest rate for the monitor that needs fewer of "
                "those repeats, and make sure new frames do not keep "
                "turning up in the middle of one."
            ),
            expert="Slow frames sit under the twin's 48 Hz floor (a G-SYNC Compatible figure, not Pulsar's). Cut repeat scans without adding collisions.",
        ),
        constraints=[
            L(
                standard="All 68 frames are played, the 8 slow ones included.",
                novice=(
                    "Keep the whole stretch of play: all 68 frames, "
                    "including the 8 slow ones."
                ),
                expert="68 frames, 8 of them slow.",
            ),
            L(
                standard="The panel's minimum refresh is 30 Hz or higher.",
                novice=(
                    "In this exercise the monitor cannot go slower than "
                    "30 redraws a second."
                ),
                expert="Min ≥ 30 Hz.",
            ),
            L(
                standard=(
                    "The display makes at most 10 repeat scans, and at "
                    "most 1 frame arrives during a repeat."
                ),
                novice=(
                    "The monitor may draw an old picture again no more "
                    "than 10 times, and no more than 1 new frame may "
                    "arrive in the middle of a repeat."
                ),
                expert="Repeat scans ≤ 10; collisions ≤ 1.",
            ),
        ],
        delivered_work=L(
            standard=(
                "Delivered work is frames shown per second of the run, "
                "and it must reach 125."
            ),
            novice=(
                "The screen still has to get its pictures: at least 125 "
                "frames shown for each second of the run."
            ),
            expert="Work ≥ 125 frames/s over the run.",
        ),
    ),
    criteria=[
        _work(125),
        _all_frames(),
        Criterion(
            id="slow-frames", label="The slow frames are played",
            metric="slowFrames", op=">=", threshold=8, unit="frames",
            explain_id="floor", equation=_EQ["floor"],
            why=L(
                standard=(
                    "The slow frames are the ones that fall under the "
                    "floor. Without them the display never has to repeat "
                    "a scan, so their count is measured."
                ),
                novice=(
                    "The slow frames are what push the monitor into "
                    "repeating old pictures. Take them out and there is "
                    "nothing to solve, so the grader checks they are "
                    "still in the run."
                ),
                expert="Slow-frame count measured; they are the case under test.",
            ),
        ),
        Criterion(
            id="floor-limit", label="The panel's minimum refresh",
            metric="minRefreshHz", op=">=", threshold=30, unit="Hz",
            explain_id="range", equation=_EQ["range"],
            why=L(
                standard=(
                    "A panel that could be left unrefreshed for any "
                    "length of time would never need a repeat scan. The "
                    "lab gives the panel a hold limit, and the minimum "
                    "you choose is measured against it."
                ),
                novice=(
                    "If a monitor could leave a picture up for as long as "
                    "it liked, it would never need to repeat one. This "
                    "exercise says the monitor has a limit, and the "
                    "grader checks that your choice respects it."
                ),
                expert="Min Hz measured against the lab's hold limit.",
            ),
        ),
        Criterion(
            id="few-repeats", label="Repeat scans",
            metric="repeatedScans", op="<=", threshold=10, unit="scans",
            weight=2.0, explain_id="floor", equation=_EQ["floor"],
            why=L(
                standard=(
                    "A frame slower than the hold limit forces at least "
                    "one repeat scan, and a much slower one forces "
                    "several. A lower minimum lengthens the hold limit, "
                    "so fewer frames fall under it and each needs fewer "
                    "repeats."
                ),
                novice=(
                    "Each frame that takes longer than the monitor can "
                    "wait forces it to draw the old picture again at "
                    "least once. If the monitor is allowed to wait "
                    "longer, fewer frames are too slow for it, and the "
                    "ones that still are need fewer repeats."
                ),
                expert="Repeats follow t > hold. Lower min Hz, longer hold, fewer and smaller n.",
            ),
        ),
        Criterion(
            id="few-collisions", label="Frames that arrive during a repeat",
            metric="repeatCollisions", op="<=", threshold=1, unit="frames",
            weight=2.0, explain_id="floor", equation=_EQ["floor"],
            why=L(
                standard=(
                    "Repeats are placed from the last frame interval, "
                    "which is a guess about the next. Moving the floor "
                    "moves where the repeats fall, and a floor that sits "
                    "among the frame times puts more repeats where frames "
                    "arrive. Fewer repeats does not always mean fewer "
                    "collisions."
                ),
                novice=(
                    "The monitor guesses when to repeat from how long the "
                    "last frame took. Changing its slowest rate changes "
                    "where those repeats land. If the new rate sits right "
                    "among the speeds the game is running at, more frames "
                    "turn up while a repeat is in progress. So cutting "
                    "the number of repeats can still make the collisions "
                    "worse."
                ),
                expert="Repeat placement is a prediction. A floor inside the frame-time spread collides more.",
            ),
        ),
    ],
    objective=Objective(
        label="Repeat scans", metric="repeatedScans", direction="minimize",
        par=2, worst=10, unit="scans",
        explain_id="floor", equation=_EQ["floor"],
    ),
    hints=[
        L(
            standard=(
                "Step to the slow frames and read their slowest and "
                "fastest rate against the panel's minimum. Every one of "
                "them is under the floor at the start."
            ),
            novice=(
                "Play the run to the step with the slow frames. The "
                "telemetry shows how fast the slowest and fastest of them "
                "are. Compare that with the monitor's slowest rate. At "
                "the start, every one of them is too slow."
            ),
            expert="Compare the slow step's fps span with min Hz: all of it is below.",
        ),
        L(
            standard=(
                "Lower the minimum one choice at a time and watch both "
                "counts. The repeats fall steadily. The collisions do "
                "not."
            ),
            novice=(
                "Lower the monitor's slowest rate one step at a time and "
                "grade each one. The number of repeats keeps going down. "
                "The number of collisions jumps around."
            ),
            expert="Step min Hz down: repeats are monotone, collisions are not.",
        ),
        L(
            standard=(
                "A floor in the middle of the slow frames' rates splits "
                "them: some are in range, some are not, and the guess "
                "about the next frame is wrong more often. Put the floor "
                "under as many of the slow frames as the lab allows."
            ),
            novice=(
                "If the monitor's slowest rate sits in the middle of the "
                "slow frames, some of them are fine and some are not, and "
                "the monitor's guesses go wrong more often. Set the "
                "slowest rate below as many of the slow frames as the "
                "rules let you."
            ),
            expert="A floor amid the slow frames mispredicts. Take it to the lab's limit.",
        ),
    ],
    start=_FLOOR_START.model_dump(by_alias=True),
)


# --- lab 3: fit a narrower panel ------------------------------------------------

_NARROW_START = Scenario(min_refresh_hz=48, max_refresh_hz=240)

FIT_A_NARROWER_PANEL = Lab(
    id="fit-a-narrower-panel",
    title="Fit a narrower panel",
    difficulty=3,
    goal=LabGoal(
        statement=L(
            standard=(
                "The same frames now meet a panel with a narrower range, "
                "48 to 240 Hz, the range NVIDIA's monitor list gives most "
                "often for G-SYNC Compatible monitors. "
                "More frames arrive above its ceiling, and the floor "
                "still leaves the slow frames outside. Set the cap and "
                "the minimum so that as little time as possible is spent "
                "waiting outside the range."
            ),
            novice=(
                "The same stretch of play is now shown on a monitor that "
                "cannot go as fast and cannot wait very long: 48 to 240 "
                "redraws a second, the most common range in NVIDIA's list "
                "of G-SYNC Compatible monitors. More frames "
                "are ready too early, and the slow ones are still too "
                "slow. Choose a speed limit for the game and a slowest "
                "rate for the monitor so that frames spend as little time "
                "waiting as possible."
            ),
            expert="48 to 240 Hz, the commonest G-SYNC Compatible listing; same frames. Minimise wait outside the range with the cap and the floor.",
        ),
        constraints=[
            L(
                standard="All 68 frames are played.",
                novice="Keep the whole stretch of play: all 68 frames.",
                expert="68 frames.",
            ),
            L(
                standard=(
                    "The panel's maximum is 240 Hz or lower and its "
                    "minimum is 40 Hz or higher."
                ),
                novice=(
                    "The monitor may not go faster than 240 redraws a "
                    "second or slower than 40."
                ),
                expert="Max ≤ 240 Hz; min ≥ 40 Hz.",
            ),
            L(
                standard=(
                    "No frame arrives above the ceiling, and at most 2 "
                    "frames arrive during a repeat."
                ),
                novice=(
                    "No frame may be ready before the monitor is, and no "
                    "more than 2 new frames may arrive in the middle of a "
                    "repeat."
                ),
                expert="0 frames above range; collisions ≤ 2.",
            ),
        ],
        delivered_work=L(
            standard=(
                "Delivered work is frames shown per second of the run, "
                "and it must reach 119."
            ),
            novice=(
                "The screen still has to get its pictures: at least 119 "
                "frames shown for each second of the run."
            ),
            expert="Work ≥ 119 frames/s over the run.",
        ),
    ),
    criteria=[
        _work(119),
        _all_frames(),
        Criterion(
            id="narrow-ceiling", label="The panel's maximum refresh",
            metric="maxRefreshHz", op="<=", threshold=240, unit="Hz",
            explain_id="range", equation=_EQ["range"],
            why=L(
                standard=(
                    "The lab's panel scans no faster than this. A higher "
                    "maximum would move the ceiling above more of the "
                    "frames, so the value is measured."
                ),
                novice=(
                    "The monitor in this exercise has a top speed. A "
                    "faster one would make the problem smaller, so the "
                    "grader checks you kept to it."
                ),
                expert="Max Hz measured against the lab's panel.",
            ),
        ),
        Criterion(
            id="narrow-floor", label="The panel's minimum refresh",
            metric="minRefreshHz", op=">=", threshold=40, unit="Hz",
            explain_id="range", equation=_EQ["range"],
            why=L(
                standard=(
                    "The lab's panel cannot be left unrefreshed longer "
                    "than this allows. The slow frames stay under the "
                    "floor whatever you choose, so the question is where "
                    "the repeats fall."
                ),
                novice=(
                    "The monitor in this exercise cannot wait very long "
                    "between redraws. The slow frames will be too slow "
                    "for it whatever you pick. What you can change is "
                    "where the repeats land."
                ),
                expert="Min Hz measured. The slow frames stay below; only repeat placement moves.",
            ),
        ),
        _none_above(),
        Criterion(
            id="few-collisions", label="Frames that arrive during a repeat",
            metric="repeatCollisions", op="<=", threshold=2, unit="frames",
            weight=2.0, explain_id="floor", equation=_EQ["floor"],
            why=L(
                standard=(
                    "The floor sets the hold limit, and the hold limit "
                    "sets how the last interval is divided into repeats. "
                    "A longer scan also makes each repeat a bigger target "
                    "for the next frame. The count does not fall steadily "
                    "as the floor moves, so it has to be searched."
                ),
                novice=(
                    "The monitor's slowest rate decides how it spaces its "
                    "repeats. On a slower monitor each repeat also takes "
                    "longer, so a new frame is more likely to arrive "
                    "during one. The number of collisions goes up and "
                    "down as you change the slowest rate, so you have to "
                    "try the choices and see."
                ),
                expert="Hold sets n and the spacing; scan time sets the target width. Non-monotone in min Hz.",
            ),
        ),
    ],
    objective=Objective(
        label="Time waited outside the range", metric="msWaitedOutsideRange",
        direction="minimize", par=1.944, worst=3.5, unit="ms",
        explain_id="ceiling", equation=_EQ["ceiling"],
    ),
    hints=[
        L(
            standard=(
                "Deal with the ceiling first. A cap at the panel's "
                "maximum clears the above-range count and costs no "
                "frames."
            ),
            novice=(
                "Start with the frames that are ready too early. A speed "
                "limit equal to the monitor's fastest rate removes them "
                "all and does not slow anything the monitor could have "
                "shown."
            ),
            expert="Cap = max Hz first: above-range to 0 at no cost.",
        ),
        L(
            standard=(
                "What is left is the wait at collisions. Read the "
                "collision count and the wait outside the range for each "
                "minimum the lab allows."
            ),
            novice=(
                "The waiting that remains comes from frames arriving "
                "during a repeat. Try each slowest rate the rules allow "
                "and read the collision count and the waiting time for "
                "each."
            ),
            expert="Residual wait is collisions. Tabulate it over the allowed min Hz.",
        ),
        L(
            standard=(
                "The count is not lowest at the lowest floor or at the "
                "one you started with. Two frames can collide for less "
                "total wait than one, so grade on the wait, not on the "
                "count."
            ),
            novice=(
                "The best choice is not the one you started with, and "
                "the fewest collisions does not always mean the least "
                "waiting. Two short waits can add up to less than one "
                "long one. Judge each choice by the total time waited."
            ),
            expert="Minimise the wait, not the count: two short collisions can beat one long one.",
        ),
    ],
    start=_NARROW_START.model_dump(by_alias=True),
)


LABS: list[Lab] = [CAP_UNDER_THE_CEILING, MOVE_THE_FLOOR, FIT_A_NARROWER_PANEL]
LABS_BY_ID: dict[str, Lab] = {lab.id: lab for lab in LABS}


# --- answers and cheap tricks (never served) ---------------------------------

REFERENCE_SOLUTIONS: dict[str, Scenario] = {
    CAP_UNDER_THE_CEILING.id: Scenario(frame_cap_fps=360),
    MOVE_THE_FLOOR.id: Scenario(min_refresh_hz=30),
    FIT_A_NARROWER_PANEL.id: Scenario(
        min_refresh_hz=40, max_refresh_hz=240, frame_cap_fps=240,
    ),
}

_NOTHING = Scenario(
    matched_frames=0, uneven_frames=0, low_frames=0, fast_frames=0,
    pulsar_frames=0,
)

GAMING_ATTEMPTS: dict[str, dict[str, Scenario]] = {
    CAP_UNDER_THE_CEILING.id: {
        "zero load": _NOTHING,
        "drop the fast frames": Scenario(fast_frames=0),
        "a faster panel": Scenario(max_refresh_hz=480, frame_cap_fps=480),
        "a very low cap": Scenario(frame_cap_fps=60),
        "a cap above the ceiling": Scenario(frame_cap_fps=480),
    },
    MOVE_THE_FLOOR.id: {
        "zero load": _NOTHING,
        "drop the slow frames": Scenario(low_frames=0),
        "a floor under the limit": Scenario(min_refresh_hz=24),
        "a floor among the slow frames": Scenario(min_refresh_hz=36),
        "cap the game down to the floor": Scenario(min_refresh_hz=30, frame_cap_fps=60),
    },
    FIT_A_NARROWER_PANEL.id: {
        "zero load": _NOTHING,
        "the wider panel": Scenario(min_refresh_hz=30, max_refresh_hz=360, frame_cap_fps=360),
        "a floor under the limit": Scenario(
            min_refresh_hz=24, max_refresh_hz=240, frame_cap_fps=240,
        ),
        "only the cap": Scenario(min_refresh_hz=48, max_refresh_hz=240, frame_cap_fps=240),
        "a low cap": Scenario(min_refresh_hz=40, max_refresh_hz=240, frame_cap_fps=120),
        "drop the slow frames": Scenario(
            min_refresh_hz=40, max_refresh_hz=240, frame_cap_fps=240, low_frames=0,
        ),
    },
}


def grade_scenario(lab_id: str, scenario: Scenario) -> LabResult:
    """Present the reader's scenario and grade the result.

    Pure and deterministic. Raises ``KeyError`` for an unknown lab id
    (``main.py`` turns that into a 404).
    """
    lab = LABS_BY_ID[lab_id]
    trace = simulate_scenario(scenario)
    metrics = measure(scenario, trace, scenario_summary(scenario))
    return grade(lab, metrics)
