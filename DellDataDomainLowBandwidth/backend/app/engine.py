"""A night's backup over a line, with and without comparing it to old pages.

The ledger splits 1,000 GB into what the other store has already, what comparing
saves and what is sent. The time is the longer of what the line needs and what the
comparing machines need. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BACKUP_GB, DELLS_LIMIT, FAST, MACHINES, NIGHT_HOURS, RATIO, SAME, THIN, WORTH_IT
from .leveling import L

ACT_PHASE = "only-the-word"
ACT_TITLE = "Send a night's backup over a thin line"
INTRO = L(
    novice="Every night a shop's backup is copied to a second building, in case the first one burns. Most of it is there already, so only what is new is sent. On a very thin line even that takes until the next afternoon. Look closely at "
           "what is new: much of it is yesterday's page with one word changed. This twin shows what happens when only the word is sent.",
    standard="Between two Data Domain stores only new pieces are copied. Low-bandwidth optimization goes further. It finds a stored piece that is nearly the same and sends the difference, which about halves what crosses the line. Both "
             "machines have to work for that, so it pays on lines below about 6 Mb/s and costs time on fast ones.",
    expert="Delta compression on top of deduplicated replication. For links under 6 Mb/s; above that the comparing becomes the bottleneck.")


def split(same: float, comparing: bool, ratio: float = RATIO) -> tuple[float, float, float]:
    """GB that are there already, saved by comparing, and sent."""
    there = round(BACKUP_GB * same, 1)
    new = BACKUP_GB - there
    sent = round(new / ratio, 1) if comparing else round(new, 1)
    return there, round(new - sent, 1), sent


def hours(sent: float, mbps: float, comparing: bool) -> float:
    """The longer of two: what the line needs, and what the machines need while they compare."""
    speed = min(mbps, MACHINES) if comparing else mbps
    return round(sent * 8000 / speed / 3600, 1)


def used(mbps: float, comparing: bool) -> float:
    """The part of the line that is filled."""
    return min(1.0, MACHINES / mbps) if comparing else 1.0


def advice(mbps: float, ratio: float) -> bool:
    """Whether Dell's article would have it on: a thin line and a dial at 2.00 or more."""
    return mbps < DELLS_LIMIT and ratio >= WORTH_IT


def book(there: float, saved: float, sent: float):
    return ledger("What becomes of tonight's backup", "GB", [("There already", there), ("Saved by comparing", saved), ("Sent over the line", sent)], "Tonight's backup", "arithmetic")


#: One square of the drawn pile, in GB.
SQUARE = 2.5


def pile(there: float, saved: float, sent: float):
    return [("on", round(sent / SQUARE)), ("good", round(saved / SQUARE)), ("second", round(there / SQUARE))]


def _step(label: str, when: str, same: float, mbps: float, comparing: bool, prose: dict[str, str], *, hold: int = 3) -> dict:
    there, saved, sent = split(same, comparing)
    took = hours(sent, mbps, comparing)
    fill = used(mbps, comparing)
    late = took > NIGHT_HOURS
    looks = [
        look("pile", f"{sent:,g} GB are sent", tone="on", cells=pile(there, saved, sent)),
        look("known", f"{there:g} GB" if there else "nothing", tone="second" if there else "off"),
        look("compare", f"saves {saved:g} GB" if comparing else "off", tone="good" if comparing else "off"),
        look("dial", f"{RATIO:.2f}" if comparing else "no reading", tone="good" if comparing else "off"),
        look("wire", f"{mbps:g} Mb/s, " + ("full" if fill == 1 else f"{100 * fill:.0f}% used"), tone="on" if fill == 1 else "warn", fill=fill),
        look("clock", f"{took:g} hours", tone="warn" if late else "good", fill=min(1.0, took / 24)),
        look("store", f"{there:g} GB known" if there else "empty", tone="second" if there else "off"),
        look("rebuild", "fits the word in" if comparing else "nothing to do", tone="good" if comparing else "off"),
        look("sign", "turn it on" if mbps < DELLS_LIMIT else "leave it off", tone="on" if mbps < DELLS_LIMIT else "warn" if comparing else "good"),
    ]
    lines = [line("pile", "known", tone="on", weight=0.6)]
    if comparing:
        lines += [line("known", "compare", tone="on", weight=0.4), line("compare", "wire", tone="on", weight=0.2), line("wire", "rebuild", tone="on", weight=0.2), line("rebuild", "store", tone="good", weight=0.4)]
    else:
        lines += [line("known", "wire", tone="on", weight=0.4), line("wire", "store", tone="on", weight=0.4)]
    lit = ["pile", "known", "wire", "clock", "store", *(["compare", "dial", "rebuild"] if comparing else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(there, saved, sent),
                readouts=[readout("time for the copy", f"{took:g} hours"), readout("held up by", "the line" if fill == 1 else "the two machines")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A second house for the backup", dict(
            novice="On the left is tonight's backup of a small branch, 1,000 GB, drawn as a pile of pages. It has to get to another building, on the right. Between them is a line of 5 megabits a second, which is very little. A "
                   "film at home needs as much.",
            standard="A branch keeps its backups in a Data Domain store and copies them to a second one far away. The line between them carries 5 Mb/s.",
            expert="Data Domain to Data Domain replication over a 5 Mb/s WAN link."),
             when="18:00", lit=["pile", "wire", "store"],
             looks=[look("pile", "1,000 GB", tone="on", cells=[("on", 400)]), look("wire", "5 Mb/s", tone="on"), look("store", "waiting", tone="off")]),
        step(L, SETUP, "Two clerks", dict(
            novice="Before anything is sent, two clerks go through the pile. They aren't people. The first takes out every page that the other house has already. The second holds each page that is left against an old one that is nearly the "
                   "same, and keeps only the word that has changed. The second one can be sent home.",
            standard="Two steps thin the pile. The first leaves out every piece that the other store holds exactly the same. The second, the function of this twin, finds a similar piece over there and keeps the difference. It can be turned "
                     "on and off for each copy.",
            expert="Stage 1: deduplication by fingerprint. Stage 2: delta against a similar segment found by its sketch. Per replication context."),
             when="18:05", lit=["known", "compare"],
             looks=[look("known", "always on", tone="second"), look("compare", "can be turned on", tone="good")]),
        _step("The very first copy", "the first weeks", 0.0, THIN, False, dict(
            novice="The other house is still empty, so everything has to go over. At this speed it takes 444 hours, more than 18 days. Nobody waits for that if it can be helped. The first copy can also be made with both machines side by side, and one "
                   "is then driven to its place.",
            standard="With an empty store at the far end all 1,000 GB are sent: 444 hours at 5 Mb/s. A way round that is to make the first copy with both stores in one room.",
            expert="Initial seed: 1,000 GB at 5 Mb/s, 444 h. Seed locally if you can.")),
        _step("The next night, only what is new", "every night after", SAME, THIN, False, dict(
            novice="From now on 950 of the 1,000 GB are there already, in blue. Only 50 are new. Even so they need 22 hours, and the next backup begins after 24. By morning only a little more than half of it is over there.",
            standard="95% is known at the far end and stays at home. The other 50 GB still take 22.2 hours on this line. The night has 12.",
            expert="95% deduplicated: 50 GB, 22.2 h. Misses the window.")),
        _step("The second clerk joins in", "with comparing", SAME, THIN, True, dict(
            novice="Now the second clerk works too. Of the 50 new gigabytes half is old text with something changed. Only the changes go into the line, 25 GB in all, and the other house fits them into its own old pages. 11 hours, and the copy is done "
                   "by morning, over the same thin line.",
            standard="For each new piece the machines find a similar one at the far end and send the difference. 25 GB cross the line in place of 50, in 11.1 hours. The machines work harder and still wait for the line, so their work costs "
                     "nothing.",
            expert="Low-bw-optim 2.00: 25 GB, 11.1 h, link still the bottleneck."), hold=5),
        _step("The branch gets a faster line", "a year later", SAME, FAST, True, dict(
            novice="A year later the branch has a line that is twenty times as fast. The clerks can't keep up. The line stands nine tenths empty and waits for them. It takes 5.6 hours, which is better than before. But is it as good as it could be?",
            standard="At 100 Mb/s the machines hold things up. They send 10 Mb/s while they compare, and nine tenths of the line stay empty. The copy takes 5.6 hours.",
            expert="100 Mb/s link, 10 Mb/s of delta output: 10% utilisation, CPU and disk bound, 5.6 h.")),
        _step("The second clerk goes home", "the day after", SAME, FAST, False, dict(
            novice="Somebody turns the comparing off. Now twice as much is sent, and it takes 1.1 hours, a fifth of the time. On a fast line it is quicker to send the page than to look for the word.",
            standard="Without comparing 50 GB are sent in 1.1 hours, twice the data in a fifth of the time. Dell's advice is to use the function below 6 Mb/s and to leave it off above.",
            expert="LBO off: 50 GB, 1.1 h. Twice the bytes, a fifth of the time."), hold=4),
    ])


def _answer(mbps: float, same: float, ratio: float):
    there, saved, sent = split(same, True, ratio)
    plain = split(same, False)[2]
    with_, without = hours(sent, mbps, True), hours(plain, mbps, False)
    times = f"{with_:g} hours with comparing and {without:g} without"
    if ratio < WORTH_IT:
        return book(there, saved, sent), f"{times}, and Dell says to turn it off, because the dial shows less than 2.00.", "off"
    if mbps < DELLS_LIMIT:
        tail = ", and with hardly anything new Dell doesn't recommend it." if same >= 0.96 else ", and Dell recommends it here."
        return book(there, saved, sent), times + tail, "on" if same >= 0.96 else "good"
    if with_ < without:
        return book(there, saved, sent), f"{times}, but only because the machines here are assumed to be quick. Dell expects no gain from 6 Mb/s on.", "on"
    return book(there, saved, sent), f"{times}, so the comparing holds up the line. Turn it off.", "warn"


WHAT_IF = what_if(
    "Choose a line and a pile",
    L(novice="Choose the line, how much of the backup is there already, and how much smaller the rest gets by comparing. Look for the line on which comparing starts to cost time.",
      standard="The machines are assumed to send 10 Mb/s while they compare. Find the line at which comparing loses, and see what Dell's advice says there.",
      expert="Link rate, dedupe hit rate and delta factor; delta output capped at 10 Mb/s."),
    [("mbps", "The line", [(f"{m} Mb/s", m) for m in (2, 5, 10, 20, 50, 100, 200)], 1),
     ("same", "There already", [("80%", 0.80), ("90%", 0.90), ("95%", 0.95), ("98%", 0.98)], 2),
     ("ratio", "Smaller by comparing", [("1.3 times", 1.3), ("2 times", 2.0), ("3 times", 3.0), ("4 times", 4.0)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Sent over the line",
    second="There already, so it stays at home",
    good="Saved by comparing, or in good time",
    warn="Too slow, or a line left empty",
    ledger={"There already": "second", "Saved by comparing": "good", "Sent over the line": "on"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
