"""Four paths to the storage, one of them bad: what every request in one second met on its way.

The ledger splits 36,000 requests into those sent down clean paths, those a
failing path answered, and those that failed there and had to be sent again.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import AGEING_DAYS, DUSTY_PLUG, LIMIT, PATHS, REQUESTS, SCREEN_READS, WORN_CABLE
from .leveling import L

ACT_PHASE = "flaky"
ACT_TITLE = "One cable starts to fail, one time in a hundred"
INTRO = L(
    novice="A server is a computer that works for many people at once. Its files usually live in another machine, and several cables lead there, so that one can break without harm. This page is about "
           "a cable that does not break. It fails one time in a hundred, nobody notices, and everything gets a little slow. PowerPath is a program that counts, and stops using it.",
    standard="A server reaches its storage by four paths. A cut path is easy: the other three take over. A path that works 99 times in 100 is worse, because nothing reports it and a quarter "
             "of the traffic keeps meeting it. PowerPath counts requests per failure and benches a path that falls under a limit.",
    expert="Intermittent path errors, asb:iopf. 1 in 100 on one of four paths: 90 retries/s until the limit trips it into autostandby.")


def is_benched(per_failure: int | None, limit: int) -> bool:
    """A path is benched when it manages fewer requests per failure than the limit. ``None`` never fails; limit 0 is no check."""
    return per_failure is not None and per_failure < limit


def loads(faults: list[int | None], benched: list[bool]) -> list[int]:
    """Requests a second on each path: an equal share for each path in use, the odd ones to the last of them."""
    used = benched.count(False)
    shares = iter([REQUESTS // used + (i >= used - REQUESTS % used) for i in range(used)])
    return [0 if b else next(shares) for b in benched]


def met(faults: list[int | None], benched: list[bool]) -> tuple[int, int, int]:
    """Sent down clean paths, answered by a failing path, failed there."""
    clean = answered = failed = 0
    for per_failure, load in zip(faults, loads(faults, benched)):
        if per_failure is None:
            clean += load
        else:
            lost = round(load / per_failure)
            failed += lost
            answered += load - lost
    return clean, answered, failed


def screens_held_up(failed: int) -> int:
    """Of 100 screens that each need SCREEN_READS answers, how many meet at least one failure."""
    return round(100 * (1 - (1 - failed / REQUESTS) ** SCREEN_READS))


def book(faults, benched):
    clean, answered, failed = met(faults, benched)
    return ledger("What the requests of one second met", "requests",
                  [("Sent down a clean path", clean), ("Sent down a failing path, answered", answered), ("Failed there and sent again", failed)],
                  "Asked for in one second", "arithmetic")


def _rate(per_failure: int | None) -> str:
    return "never" if per_failure is None else f"1 in {per_failure:,}"


def _step(label: str, when: str, faults: list[int | None], prose: dict[str, str], judged: bool = True, hold: int = 3) -> dict:
    """``judged`` is False while PowerPath has not counted enough to judge the paths."""
    benched = [judged and is_benched(f, LIMIT) for f in faults]
    share = loads(faults, benched)
    _, _, failed = met(faults, benched)
    tones = ["off" if b else "good" if f is None else "warn" if is_benched(f, LIMIT) else "on" for f, b in zip(faults, benched)]
    out = [i + 1 for i, b in enumerate(benched) if b]
    looks = [look("sent-again", str(failed), tone="warn" if failed >= 10 else "on" if failed else "good"),
             look("limit", _rate(LIMIT), tone="second"),
             look("bench", f"path {out[0]}" if out else "empty", tone="second" if out else "off")]
    lines = []
    for i in range(PATHS):
        t, n, w = tones[i], i + 1, max(0.12, share[i] / 18_000)
        looks += [look(f"count-{n}", _rate(faults[i]), tone=t), look(f"cable-{n}", f"{share[i]:,}", tone=t), look(f"port-{n}", tone=t)]
        lines += [line("program", f"count-{n}", tone=t, weight=w, moving=not benched[i]), line(f"count-{n}", f"card-{i // 2 + 1}", tone=t, weight=w, moving=not benched[i]),
                  line(f"switch-{i // 2 + 1}", f"cable-{n}", tone=t, weight=w, moving=not benched[i]), line(f"cable-{n}", f"port-{n}", tone=t, weight=w, moving=not benched[i])]
    for c in (1, 2):
        pair = share[2 * c - 2] + share[2 * c - 1]
        lines.append(line(f"card-{c}", f"switch-{c}", tone="good", weight=min(1, pair / 26_000)))
    lit = ["powerpath", *[f"count-{i + 1}" for i in range(PATHS)], *[f"cable-{i + 1}" for i in range(PATHS)], "sent-again", *(["bench", "limit"] if judged else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(faults, benched),
                readouts=[readout("on each path in use", f"{max(share):,} a second"), readout("screens that wait for a second try", f"{screens_held_up(failed)} in 100")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "The files are in another machine", dict(
            novice="On the left is a server, a computer that runs a booking program for many desks. On the right is the machine that holds its files. Every time a desk opens a booking, the "
                   "program asks for data and the answer comes back over cables. One such question is called a request.",
            standard="A server runs a booking program. Its data lives in a storage array, a separate machine full of drives. The program sends about 36,000 requests a second and waits for the "
                     "answers.",
            expert="Host, SAN, array. 36,000 IOPS from one application."),
             when="before opening", lit=["server", "program", "array", "volume"], looks=[look("program", "36,000 a second")]),
        step(L, SETUP, "Four ways to get there", dict(
            novice="So that one broken cable can't stop the bookings, everything is there more than once. Two cards in the server, two switches, and four sockets on the storage. That makes four "
                   "separate ways, called paths. Each has a cable that belongs to it alone.",
            standard="Two cards, two switches and four storage ports make four paths to the same data. Each path has one cable of its own, between the switch and the storage.",
            expert="2 HBAs, 2 fabrics, 4 target ports: 4 paths per LUN."),
             when="before opening", lit=["card-1", "card-2", "switch-1", "switch-2", "port-1", "port-2", "port-3", "port-4", "cable-1", "cable-2", "cable-3", "cable-4"]),
        step(L, SETUP, "Someone has to choose", dict(
            novice="PowerPath is a program on the server. For every request it picks a path. It also remembers how often each path has let it down, and it has a limit: a path may "
                   "fail one request in a thousand, and no more.",
            standard="PowerPath sits between the program and the cards. It picks a path for each request and counts, path by path, how many requests get through for each one that fails. "
                     "The limit here is 1,000, taken from a sample screen of Dell's.",
            expert="PowerPath: load-balancing plus per-path I/Os-per-failure count; iopf limit 1000, as in Dell's sample output."),
             when="before opening", lit=["powerpath", "count-1", "count-2", "count-3", "count-4", "limit"], looks=[look("limit", _rate(LIMIT), tone="second")]),
        _step("Four clean paths", "Monday, 09:00", [None] * 4, dict(
            novice="PowerPath deals the requests out like cards, 9,000 a second to each path. Green means that a path has not failed once. Nothing has to be asked twice.",
            standard="The load is shared evenly: 9,000 requests a second on each path, all clean, drawn in green.",
            expert="4 × 9,000 IOPS, zero errors.")),
        _step("One cable goes bad, a little", "Monday, 11:00", [None, None, WORN_CABLE, None], dict(
            novice="The third cable is worn. It loses one request in a hundred, which sounds like nothing. But it still gets 9,000 a second, so 90 of them fail every second, wait, and are asked "
                   "again. A screen needs a hundred answers and must wait for the last one. About one screen in five is now slow. No light is red and nobody has been told.",
            standard="Path 3 now fails one request in 100. It is not down, so nothing reports it, and it still gets a quarter of the traffic: 90 failures a second, each one a wait and a second try. "
                     "A screen that needs 100 answers waits for the slowest, so about 22 screens in 100 are held up.",
            expert="1% errors on path 3, still online: 90 retries/s, ~22% of 100-read transactions hit one."), judged=False, hold=4),
        _step("PowerPath benches the path", "when it has counted enough", [None, None, WORN_CABLE, None], dict(
            novice="PowerPath's count says that path 3 gets about a hundred requests through for each one it loses. The limit is a thousand. So it stops using the path. The cable is still plugged "
                   "in, drawn in grey, and carries nothing. The other three take 12,000 each, and nothing has to be asked twice.",
            standard="Path 3 manages 100 requests per failure and the limit is 1,000, so PowerPath benches it. It stays connected and carries nothing. The three others take 12,000 each, and "
                     "failures drop to zero. Three good paths do better than four with a bad one.",
            expert="100 < 1000: path 3 goes asb:iopf. 3 × 12,000 IOPS, zero retries."), hold=5),
        _step("A fault that is allowed", "Monday, 15:00", [None, DUSTY_PLUG, WORN_CABLE, None], dict(
            novice="Now path 2 gets a small fault. It loses one request in three thousand, which is better than the limit, so PowerPath keeps it, drawn in yellow. Four requests a second still "
                   "have to be asked again. A limit has to be somewhere, and some faults will be on the good side of it.",
            standard="Path 2 starts to fail one request in 3,000. That is above the limit, so it stays in use, in yellow, and 4 requests a second are tried again. Any limit lets something "
                     "through.",
            expert="Path 2 at 1 in 3,000 passes the 1,000 limit: stays active, 4 retries/s.")),
        _step("The bench is not a repair", "Tuesday, 11:00", [None, None, WORN_CABLE, None], dict(
            novice="Path 2 has been cleaned. A day has gone by, and PowerPath gives path 3 a fresh chance, as it is set to do. But nobody has changed the cable. So 90 requests a "
                   "second fail again, until PowerPath has counted once more. Somebody still has to go and swap that cable.",
            standard="Path 2 is repaired. After one day, the ageing period, PowerPath wipes the mark on path 3 and uses it again. Nobody replaced the cable, so the 90 failures a second are back "
                     "until the count catches it. Benching hides a fault for a day at a time.",
            expert="iopf aging period (1 d) expires, path 3 returns, still faulty: 90 retries/s until re-trip. Swap the cable."), judged=False, hold=4),
    ])


def _answer(per_failure: int, limit: int, paths: int):
    faults = [per_failure] + [None] * (paths - 1)
    benched = [is_benched(f, limit) for f in faults]
    each = max(loads(faults, benched))
    failed = met(faults, benched)[2]
    if benched[0]:
        rest = "The one path left takes" if paths == 2 else f"The other {paths - 1} paths take"
        after = "all 36,000 a second, with only the bad one behind it" if paths == 2 else f"{'' if REQUESTS % (paths - 1) == 0 else 'about '}{each:,} a second each, and nothing is tried again"
        return book(faults, benched), f"The path is benched, because {per_failure:,} requests per failure is under the limit. {rest} {after}.", "warn" if paths == 2 else "good"
    why = "Nobody is counting" if not limit else f"{per_failure:,} requests per failure is within the limit"
    slow = screens_held_up(failed)
    tail = "fewer than 1 screen in 100 waits" if slow == 0 else f"about {slow} in 100 screens wait" if slow > 1 else "about 1 screen in 100 waits"
    return book(faults, benched), f"{why}, so the path stays. {failed} request{'' if failed == 1 else 's'} a second must be sent again, and {tail} for one.", "warn" if failed >= 10 else "on"


WHAT_IF = what_if(
    "Move the limit",
    L(novice="One path is faulty and the rest are clean. Choose how bad it is, how strict PowerPath should be, and how many paths there are. Look for the fault that slips just past the limit, "
             "and for the case where benching leaves only one good path.",
      standard="One path is faulty, the others are clean. Choose the fault, the limit and the number of paths. With only two paths, benching one takes the spare away.",
      expert="Fault rate against iopf limit against path count."),
    [("fault", "The bad path fails", [(_rate(n), n) for n in (50, 100, 500, 900, 1500, 4500)], 1),
     ("limit", "Bench a path that fails more than", [("no check", 0), *((_rate(n), n) for n in (300, 1000, 5000))], 0),
     ("paths", "Paths to the storage", [("2", 2), ("4", 4), ("8", 8)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Fails, but within the limit",
    second="The limit, and the bench",
    good="Clean",
    warn="Fails too often",
    ledger={"Sent down a clean path": "good", "Sent down a failing path, answered": "on", "Failed there and sent again": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert AGEING_DAYS == 1
