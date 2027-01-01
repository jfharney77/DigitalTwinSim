"""Forty steps of speed: which are always there, which come and go, and which are given up.

The ledger divides the 40 steps of 0.1 GHz up to the example's top speed. The total
never moves. The answers' times follow from the clock and from one drawn pause.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ALL_CORES, BASE, CORES, KILOCYCLES, MOST_BINS, PAUSE_US, TOP
from .leveling import L

ACT_PHASE = "steady"
ACT_TITLE = "Take the top speed away, and see what happens to the answers"
INTRO = L(
    novice="A processor doesn't run at one speed. When only a few of its cores have work, they run faster, and when others join in, all slow down a little. That is good for almost everybody. But somebody whose answers must "
           "always take the same time doesn't want it. Watch what happens when the fastest speeds are simply not used.",
    standard="A few busy cores run faster than many, so a processor's clock keeps changing. Dell Controlled Turbo holds it at the speed that all cores can keep up together. The best answers get slower, and the pauses in which the clock "
             "changes go away.",
    expert="Pin to all-core turbo: lose the few-core bins, lose the frequency transitions, lose the jitter.")

#: The time line of the answers: slots of 0.1 microseconds.
FIRST_SLOT, SLOTS = 3.3, 20


def split(turbo: bool = True, controlled: bool = False, bins: int = 0) -> tuple[int, int, int]:
    """Steps always there, steps that come and go, steps not used."""
    if not turbo:
        return BASE, 0, TOP - BASE
    if controlled:
        return ALL_CORES - bins, 0, TOP - ALL_CORES + bins
    return ALL_CORES, TOP - ALL_CORES, 0


def clock(busy: int, turbo: bool = True, controlled: bool = False, bins: int = 0) -> int:
    """How fast a busy core runs, in steps: with turbo free, the fewer cores are busy the faster."""
    always, swing, _ = split(turbo, controlled, bins)
    return always + swing - swing * (busy - 1) // (CORES - 1)


def answer_us(steps: int) -> float:
    return KILOCYCLES / (steps / 10)


def answers(turbo: bool = True, controlled: bool = False, bins: int = 0) -> list[float]:
    """Moments at which answers arrive under a load that keeps changing. The last few wait for the clock."""
    speeds = sorted({clock(n, turbo, controlled, bins) for n in range(1, CORES + 1)}, reverse=True)
    late = [answer_us(s) + PAUSE_US for s in speeds[-3:]] if len(speeds) > 1 else []
    return [answer_us(s) for s in speeds] + late


def slots(times: list[float]) -> list[tuple[str, int]]:
    """The time line as runs of cells, empty and lit."""
    lit = {round((t - FIRST_SLOT) / 0.1) for t in times}
    assert max(lit) < SLOTS
    return [("on" if i in lit else "off", 1) for i in range(SLOTS)]


def ghz(steps: int) -> str:
    return f"{steps / 10:.1f} GHz"


def span(times: list[float]) -> str:
    a, b = f"{min(times):.1f}", f"{max(times):.1f}"
    return f"all after {a} µs" if a == b else f"from {a} to {b} µs"


def book(always: int, swing: int, unused: int):
    return ledger("The forty steps up to the top speed", "steps", [("Always there", always), ("Comes and goes", swing), ("Not used", unused)], f"Steps of 0.1 GHz up to {ghz(TOP)}", "arithmetic")


def _step(label: str, when: str, busy: int, prose: dict[str, str], *, turbo: bool = True, controlled: bool = False, bins: int = 0, wandering: bool = False, one_job: bool = False, hold: int = 3) -> dict:
    how = dict(turbo=turbo, controlled=controlled, bins=bins)
    always, swing, unused = split(**how)
    now = answers(**how)
    speed = f"{ALL_CORES / 10} to {ghz(TOP)}" if wandering else ghz(clock(busy, **how))
    looks = [
        look("turbo", "on" if turbo else "off", "on" if turbo else "off"),
        look("controlled", "on" if controlled else "off", "on" if controlled else "off"),
        look("licence", f"{bins} step lower" if bins == 1 else "not used", "on" if bins else "off"),
        look("cores", f"{busy} busy", "on", cells=[("on", busy), ("off", CORES - busy)]),
        look("speed", speed, "warn" if swing else "good"),
        look("bar", f"{always} always, {swing} come and go" if swing else f"{always} always, {unused} not used", "warn" if swing else "good", cells=[("good", always), ("warn", swing), ("off", unused)]),
        look("before", span(answers()), "second", cells=[("second" if t == "on" else t, n) for t, n in slots(answers())]),
        look("now", span(now), "warn" if swing else "good", cells=slots(now)),
    ]
    lines = [line("cores", "speed", tone="on", weight=0.3), line("cores", "bar", tone="on", weight=0.3)]
    if controlled:
        lines.append(line("controlled", "cores", tone="on", weight=0.3))
    if bins:
        lines.append(line("licence", "cores", tone="on", weight=0.2))
    lit = ["cores", "speed", "bar", "now", "before", *(["controlled"] if controlled else []), *(["licence"] if bins else []), *(["turbo"] if not turbo else [])]
    outs = [readout("a busy core runs at", speed), readout("answers arrive", span(now))]
    if one_job:
        outs.append(readout("one hour's calculation takes", f"{minutes(clock(busy, **how))} minutes"))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(always, swing, unused), readouts=outs)


def minutes(steps: int) -> int:
    """What a calculation of 60 minutes at the top speed takes at another."""
    return round(60 * TOP / steps)


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Sixteen cores and one clock speed that isn't one", dict(
            novice="A processor is made of cores, and each can do a piece of work by itself. This one has sixteen. It has a base speed that it always reaches, and a feature called turbo that makes it faster when it can. How much faster depends on how "
                   "many cores are busy.",
            standard="The example has 16 cores, a base speed of 2.6 GHz and turbo. With all cores busy it reaches 3.4 GHz, with a few 4.0. All three numbers are made up for the example.",
            expert="16 cores: 2.6 base, 3.4 all-core turbo, 4.0 max turbo. Illustrative."),
             when="in the shop", lit=["cores", "turbo", "speed", "heat"],
             looks=[look("cores", "16 cores", "on", cells=[("on", CORES)]), look("turbo", "on"), look("speed", "3 speeds", "on"), look("heat", "set limits", "second")],
             lines=[line("turbo", "cores", weight=0.3), line("heat", "cores", tone="second", weight=0.2)]),
        step(L, SETUP, "The same speed drawn as forty steps", dict(
            novice="The bar shows the speed in forty small steps. The first 34 are always there when turbo is on, whatever the other cores do. The last six are there only when few cores are busy.",
            standard=f"The bar divides {ghz(TOP)} into 40 steps of 0.1. The first {ALL_CORES} can be reached by all cores together. The last {TOP - ALL_CORES} are there only for a few.",
            expert=f"40 bins of 100 MHz: {ALL_CORES} all-core, {TOP - ALL_CORES} opportunistic."),
             when="in the shop", lit=["bar", "cores"], looks=[look("bar", "34 and 6", "on", cells=[("good", ALL_CORES), ("warn", TOP - ALL_CORES)])]),
        _step("As delivered, the speed keeps changing", "09:30", 4, dict(
            novice="Work comes and goes. Four cores are busy, then nine, then two. The speed goes up and down with them, again and again. The blue marks show when answers arrive. Some are early. A few on the right are late, because the processor takes a "
                   "short pause when it changes its speed, and those answers had to wait for it.",
            standard="The number of busy cores keeps changing, and the clock with it, between 3.4 and 4.0 GHz. Most answers arrive after 3.4 to 4.0 microseconds. A few wait while the clock changes and arrive later still. How long that "
                     "pause is, Dell doesn't say; it is drawn here as 0.8.",
            expert="Load-dependent clock, 3.4 to 4.0 GHz. Service time 3.4 to 4.0 µs plus transition stalls (0.8 µs assumed)."), wandering=True),
        _step("The setting takes six steps away", "10:00", 4, dict(
            novice="Now the setting is turned on. The last six steps are given up, even though only four cores are busy and could use them. The early answers are gone. Every answer takes 4.0 microseconds, which is as long as the slowest took before, "
                   "if you leave out the late ones. Those are gone too, because the speed no longer changes.",
            standard=f"With Controlled Turbo on, the six steps are given up and a busy core runs at {ghz(ALL_CORES)}. No answer comes early any more. None has to wait for a change of clock either, so all take 4.0 microseconds.",
            expert=f"Pinned to all-core turbo. Best case 3.4 to 4.0 µs, transition stalls gone."), controlled=True, hold=4),
        _step("All cores get work at once", "10:05", CORES, dict(
            novice="Prices jump, and all sixteen cores get work in the same moment. Without the setting everything would slow down now. With it nothing happens. The speed is the same as before, and so is the time an answer takes. "
                   "It was held at the speed that all can keep up together.",
            standard=f"The load goes from 4 busy cores to all {CORES}, and the clock stays at {ghz(ALL_CORES)}. The answers take the same 4.0 microseconds as before. The load has changed and nothing else has.",
            expert=f"4 to {CORES} active cores: {ghz(ALL_CORES)} before and after. Load-invariant latency."), controlled=True, hold=5),
        _step("One step lower, to be safe", "10:30", CORES, dict(
            novice="With a licence that is bought for one server, one, two or three more steps can be taken off. On a hot day even 3.4 may be too much for all cores at once, and then the speed would drop and change again. "
                   "One step lower leaves some room. Every answer takes 0.1 microseconds more.",
            standard=f"A licence for the server allows one, two or three steps less. Heat and power can push the all-core speed down too, and one step of room makes that less likely. Answers take 4.1 microseconds in place of 4.0.",
            expert="DPAT licence, limit minus 1 bin: thermal and power margin for 3% of clock."), controlled=True, bins=1),
        _step("Turbo off, to compare", "10:45", CORES, dict(
            novice="There is an older way to get an even speed: turn turbo off altogether. That works too. But then the processor falls back to its base speed, and fourteen steps are given up in place of six. Each answer takes 5.2 microseconds.",
            standard=f"Turning turbo off also gives an even clock, at the base speed of {ghz(BASE)}. It gives up 14 steps in place of 6, and every answer takes 5.2 microseconds. Dell says that its setting may do better, and in this sum it does.",
            expert=f"Turbo disabled: {ghz(BASE)}, 14 bins lost against 6. Even, and 30% slower than pinned."), turbo=False),
        _step("One long calculation on one core", "18:00", 1, dict(
            novice="In the evening the same server has to do one long calculation, and only one core can work on it. It would run at the top speed for an hour. With the setting still on it takes 71 minutes. Nobody here needs even answers. "
                   "For work like this the setting is only a loss, and it is changed in the BIOS, with a restart.",
            standard=f"A single long job on one core would run at {ghz(TOP)} without the setting. With it the hour becomes {minutes(ALL_CORES)} minutes, 18% more, and nobody gains anything. Changing it back takes a restart.",
            expert=f"Single-threaded batch: {ghz(TOP)} forgone, 60 becomes {minutes(ALL_CORES)} min."), controlled=True, one_job=True, hold=4),
    ])


def _answer(mode: str, bins: int, busy: int):
    how = dict(turbo=mode != "off", controlled=mode == "controlled", bins=bins if mode == "controlled" else 0)
    always, swing, unused = split(**how)
    now = clock(busy, **how)
    who = "One busy core runs" if busy == 1 else f"{busy} busy cores run"
    if swing:
        said, tone = f"{who} at {ghz(now)} until the load changes. Then the speed changes too, anywhere between {ghz(always)} and {ghz(always + swing)}.", "warn"
    elif mode == "controlled":
        said, tone = f"{who} at {ghz(now)}, like any other number of cores. A lone calculation of an hour takes {minutes(now)} minutes.", "good"
    else:
        said, tone = f"{who} at {ghz(now)}, like any other number of cores. A lone calculation of an hour takes {minutes(now)} minutes.", "second"
    if bins and mode != "controlled":
        said += " The licence changes nothing without Controlled Turbo."
    return book(always, swing, unused), said, tone


WHAT_IF = what_if(
    "Hold it your way",
    L(novice="Choose how the processor runs, how many cores are busy, and how many extra steps are taken off. Change only the number of busy cores and see whether the speed moves. Then look at what a lone calculation pays.",
      standard="Choose the mode, the extra steps and the number of busy cores. With Controlled Turbo the number of cores no longer matters. The price is in the time a lone calculation takes.",
      expert="Mode × bins × active cores. Load invariance against single-thread time."),
    [("mode", "How it runs", [("As delivered", "free"), ("Controlled Turbo", "controlled"), ("Turbo off", "off")], 0),
     ("bins", "Extra steps off, by licence", [("None", 0), *[(str(n), n) for n in range(1, MOST_BINS + 1)]], 0),
     ("busy", "Busy cores", [(str(n), n) for n in (1, 4, 8, CORES)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Busy cores, and the settings in use",
    second="As delivered, and the limits of heat",
    good="Always there, and even",
    warn="Comes and goes, and uneven",
    off="Not used, or idle",
    ledger={"Always there": "good", "Comes and goes": "warn", "Not used": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
