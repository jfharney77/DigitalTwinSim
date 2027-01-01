"""Twenty readings pressed into three figures, and what can still be said about the ten minutes afterwards.

The ledger splits the 600 seconds of one entry into those that were surely busy,
those that were surely quiet, and those about which nobody can say. Nothing is
estimated: a second is sure only if every set of readings that fits the figures agrees.
"""

from __future__ import annotations

from math import ceil

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BUSY_ABOVE, ENTRY_S, PEAK, PEAK_READINGS, QUIET, READING_S, READINGS
from .leveling import L

ACT_PHASE = "remember"
ACT_TITLE = "Ten bad minutes, asked about on the same day, two days later, and much later"
INTRO = L(
    novice="A big storage system is measured all day long. Nobody can keep all those readings for ever, so this program squeezes every ten minutes into a few figures once they are a day old. It keeps the worst moment. "
           "Watch what happens to the question that everybody asks afterwards: how long did it last?",
    standard="InsightIQ keeps fine readings of a PowerScale cluster for 24 hours. After that every ten minutes become one entry with the lowest, the highest and a combined value. The height of a peak survives that, and its length doesn't.",
    expert="24 h of raw samples, then 10-minute rollups with min and max. Peak amplitude survives, duration doesn't.")


def _tenths(value: float) -> int:
    return round(value * 10)


def readings(peak_readings: int = PEAK_READINGS, peak: float = PEAK) -> list[float]:
    """The ten minutes as they were measured: a peak in the middle, quiet before and after."""
    before = (READINGS - peak_readings) // 2
    return [QUIET] * before + [peak] * peak_readings + [QUIET] * (READINGS - peak_readings - before)


def press(fine: list[float]) -> tuple[float, float, float]:
    """Lowest, highest and mean: all that is left of an entry after a day."""
    return min(fine), max(fine), sum(fine) / len(fine)


def busy_range(fine: list[float], left: str) -> tuple[int, int]:
    """The fewest and the most readings that can have been busy, given what is ``left``:
    all of them, the three figures, the mean alone, or nothing."""
    n, limit = len(fine), _tenths(BUSY_ABOVE)
    values = [_tenths(v) for v in fine]
    if left == "all":
        exact = sum(v > limit for v in values)
        return exact, exact
    if left == "nothing":
        return 0, n
    total = sum(values)
    if left == "mean":
        return int(total > n * limit), min(n, max(0, ceil(total / limit) - 1))
    low, high = min(values), max(values)
    assert low < limit < high
    # One reading was the highest and one the lowest; the other n - 2 share the rest of the sum.
    rest, others = total - low - high, n - 2
    fewest = max(0, ceil((rest - limit * others) / (high - limit)))
    most = min(others, max(0, ceil((rest - low * others) / (limit - low)) - 1))
    return 1 + fewest, 1 + most


def seconds(fine: list[float], left: str) -> tuple[int, int, int]:
    """Surely busy, surely quiet, nobody can say."""
    fewest, most = busy_range(fine, left)
    return fewest * READING_S, (len(fine) - most) * READING_S, (most - fewest) * READING_S


def book(busy: int, quiet: int, unknown: int):
    return ledger("What can be said about the ten minutes", "s", [("Surely busy", busy), ("Surely quiet", quiet), ("Nobody can say", unknown)], "Seconds in one entry", "arithmetic")


def span(busy: int, quiet: int) -> str:
    """How long it was busy, as a reading."""
    most = ENTRY_S - quiet
    return f"busy for {busy} s" if busy == most else f"busy for {busy} to {most} s"


_CHART_ROWS, _PER_ROW = 10, 5


def _chart(fine: list[float]) -> list[tuple[str, int]]:
    """The readings as columns, five waiting requests to a square, top row first."""
    runs = []
    for row in range(_CHART_ROWS, 0, -1):
        for v in fine:
            here = ceil(v / _PER_ROW) >= row
            runs.append((("warn" if v > BUSY_ABOVE else "good") if here else "off", 1))
    return runs


def _step(label: str, when: str, prose: dict[str, str], left: str, *, saved: bool = False, gone: bool = False, hold: int = 3) -> dict:
    fine = readings()
    low, high, mean = press(fine)
    busy, quiet, unknown = result = seconds(fine, left)
    fresh = left == "all" and not saved
    full = left == "three"
    looks = [
        look("fine", "20 readings" if fresh else "thrown away", tone="on" if fresh else "off", cells=_chart(fine) if fresh else ()),
        look("press", "not yet" if fresh else "done", tone="off" if fresh or gone else "second"),
        look("lowest", f"{low:.1f}" if full or saved else "", tone="on" if full else "off", fill=low / 50 if full or saved else 0),
        look("highest", f"{high:.0f}" if full or saved else "", tone="on" if full else "off", fill=high / 50 if full or saved else 0),
        look("mean", f"{mean:.1f}" if not fresh and not gone else "", tone="on" if left in ("three", "mean") else "off", fill=mean / 50 if not fresh and not gone else 0),
        look("certain", span(busy, quiet) if left != "nothing" else "no trace of it", tone="good" if not unknown else "off" if left == "nothing" else "on",
             cells=[("warn", busy // READING_S), ("off", unknown // READING_S), ("good", quiet // READING_S)]),
        look("saved", "all 20" if saved else "nothing", tone="good" if saved else "off"),
        look("letter", "answered" if not unknown else "how long?", tone="good" if not unknown else "warn"),
        look("bin", "took it" if gone else "waiting", tone="warn" if gone else "off"),
    ]
    source = {"all": "saved" if saved else "fine", "three": "entry", "mean": "entry", "nothing": ""}[left]
    lines = [line(source, "certain", tone="good" if not unknown else "on")] if source else []
    lit = ["certain", "letter", *(["fine"] if fresh else []), *(["entry", "lowest", "highest", "mean"] if full else []), *(["entry", "mean"] if left == "mean" else []), *(["saved"] if saved else []), *(["bin"] if gone else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(*result),
                readouts=[readout("highest reading", f"{high:.0f}" if left in ("all", "three") else "not shown" if left == "mean" else "gone"), readout("nobody can say", f"{unknown} of {ENTRY_S} s")])


def simulate() -> list[IdeaState]:
    fine = readings()
    low, high, mean = press(fine)
    return number([
        step(L, SETUP, "Ten minutes on one drive", dict(
            novice="A storage system for a whole company consists of many machines and hundreds of drives. InsightIQ watches it. The picture shows ten minutes in the life of a single drive, one column for each reading. A column's height is the number of "
                   "requests that stand in line. For a minute and a half there was a long line.",
            standard=f"InsightIQ measures a PowerScale cluster, down to the single drive. Here are ten minutes of one drive as {READINGS} readings. A column is the number of requests waiting. Seventeen readings are near nothing, and three stand at {high:.0f}: 90 seconds "
                     "in which this drive kept people waiting.",
            expert=f"Per-drive queue depth over 10 minutes: 17 samples at {low}, 3 at {high:.0f}."),
             when="Tuesday, ten past nine", lit=["fine"], looks=[look("fine", "20 readings", cells=_chart(fine))]),
        step(L, SETUP, "The press at the end of the day", dict(
            novice=f"Nobody can keep every reading for ever. So after one day the {READINGS} readings go through a press, and three figures come out: the lowest, the highest, and the mean. The mean is what you get if the line is spread evenly over all ten minutes. The {READINGS} "
                   "readings themselves are thrown away.",
            standard=f"Once they are 24 hours old, the readings of ten minutes are combined into one entry. The lowest and the highest value stay with it. Here that is {low}, {high:.0f} and a mean of {mean:.1f}. The single readings are gone.",
            expert=f"Downsampling at 24 h to 10-minute buckets: min {low}, max {high:.0f}, mean {mean:.1f}."),
             when="Wednesday, ten past nine", lit=["fine", "press", "entry", "lowest", "highest", "mean"],
             looks=[look("fine", "one day old", tone="second", cells=_chart(fine)), look("press", "20 into 3", tone="second"), look("lowest", f"{low:.1f}", fill=low / 50), look("highest", f"{high:.0f}", fill=high / 50),
                    look("mean", f"{mean:.1f}", fill=mean / 50)],
             lines=[line("fine", "press", tone="second"), line("press", "entry", tone="second")]),
        _step("Somebody complains the same afternoon", "Tuesday, three o'clock", dict(
            novice="Back to Tuesday. A user calls in the afternoon and says that everything stood still this morning. All twenty readings are still there. You can count them: three bad ones, so 90 seconds. The rest was fine.",
            standard="On the same day the fine readings are still there. Three of twenty stand above ten waiting requests, which we call busy here. So the drive was busy for 90 seconds and quiet for 510. Nothing is left open.",
            expert="Within 24 h: raw samples, 90 s busy, 510 s quiet, no ambiguity."), "all"),
        _step("The complaint comes two days later", "Thursday", dict(
            novice=f"Now the same call on Thursday. Three figures are left. The highest is {high:.0f}, so it really was bad. But for how long? Perhaps for one reading. Perhaps for nine lesser ones, because more than nine would have made the mean higher than {mean:.1f}. So the answer is: "
                   "somewhere between half a minute and four and a half.",
            standard=f"The entry says {low}, {high:.0f} and {mean:.1f}. The {high:.0f} proves that there was a peak, and it hasn't lost any of its height. Its length has gone. Between one and nine readings above ten fit these three figures, so the drive was busy for 30 to 270 seconds. "
                     "The truth was 90.",
            expert="From min, max and mean: 1 to 9 of 20 samples above threshold, 30 to 270 s. Amplitude exact, duration not."), "three", hold=5),
        _step("A report that shows only the mean", "the end of the month", dict(
            novice=f"The report for the month draws a line through the means. At ten past nine on Tuesday it shows {mean:.1f}, which looks like nothing at all. Who reads only this would tell the user that there was no trouble.",
            standard=f"A chart for the whole month usually shows the mean alone. {mean:.1f} is below ten, so by this line the drive was never busy. All it proves is that at least seven of the twenty readings were quiet. The peak itself can't be seen.",
            expert=f"Mean only, {mean:.1f}: below threshold, peak invisible, 0 to 13 samples busy."), "mean", hold=4),
        _step("The readings were saved in time", "another Tuesday", dict(
            novice="Another time somebody heard the grumbling in the corridor and wrote the fine readings to a file the same day. The press took its copy as always. A month later the question can still be answered to the half minute.",
            standard="Another peak, and this time somebody exported the fine readings before they were a day old. The file has all twenty. That is the only cure, and one has to think of it within 24 hours.",
            expert="Raw samples exported inside the window: full resolution kept."), "all", saved=True),
        _step("The oldest entry falls off the end", "long afterwards", dict(
            novice="The history has a place on a disk, and that place has an end. When it is full, the oldest entries go. One day it is this one's turn. Then nobody can say even that anything happened.",
            standard="When the store is full, the oldest history is removed by itself, as a user reports in Dell's forum. After that there is neither a height nor a length.",
            expert="Datastore full: oldest rollups pruned."), "nothing", gone=True),
    ])


def _answer(count: int, peak: float, left: str):
    result = busy, quiet, unknown = seconds(readings(count, peak), left)
    most = ENTRY_S - quiet
    truth = count * READING_S
    if not unknown:
        said = f"The answer is exact: the drive was busy for {busy} seconds."
    elif not busy:
        said = f"It may have been busy for up to {most} seconds, or not at all. The truth is {truth}."
    else:
        said = f"It was busy for at least {busy} and at most {most} seconds. The truth is {truth}."
    return book(*result), said, "good" if not unknown else "warn"


WHAT_IF = what_if(
    "Another peak, another day",
    L(novice="Choose how long the peak was, how high, and what you have left when somebody asks. The higher the peak, the less the three figures tell you about its length. A single bad reading is the one case where they tell you everything.",
      standard="Choose the length and the height of the peak and what is left of the readings. High peaks leave the widest gap between the shortest and the longest time that fit the figures.",
      expert="Peak duration, amplitude and retained statistics against the feasible range of busy time."),
    [("length", "The peak lasted", [("30 seconds", 1), ("90 seconds", 3), ("3 minutes", 6), ("5 minutes", 10), ("9 minutes", 18)], 1),
     ("height", "Requests waiting at the worst", [("15", 15.0), ("42", 42.0), ("100", 100.0)], 1),
     ("left", "What you can look at", [("all readings, on the same day", "all"), ("lowest, highest and mean", "three"), ("only the mean", "mean")], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="What is left to read the answer from",
    second="The press at work",
    good="Quiet, or a question that is answered",
    warn="Busy, or a question left open",
    off="Nobody can say, thrown away, or nothing there",
    ledger={"Surely busy": "warn", "Surely quiet": "good", "Nobody can say": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
