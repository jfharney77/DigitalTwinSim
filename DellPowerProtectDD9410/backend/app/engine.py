"""One night of backups, with one controller and with two: how much of it a dead controller costs.

The ledger splits the 480 minutes of the night into backing up, waiting for the
second controller, and standing still until a person comes.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FAILS_AT_MIN, NIGHT_MIN, PATIENCE_MIN, TAKEOVER_MIN
from .leveling import L

ACT_PHASE = "takeover"
ACT_TITLE = "Break it at two in the morning, with one controller and with two"
INTRO = L(
    novice="Every night the company's computers send a copy of their data to one large store. If that store breaks in the middle of the night, there is no backup that "
           "night. It can be bought with a second brain that does nothing until the first one dies. Watch what each choice costs on a good night and on a bad one.",
    standard="The DD9410 is a backup store that can be bought as a pair of controllers. One works and one waits. When the first dies, the second takes over in about ten "
             "minutes. What that saves depends on whether the backup programs can sit through ten minutes of silence.",
    expert="DD9410 active-standby HA: ~10 min failover against a lost window, and which workloads survive the gap.")


def goes_on(can_wait: bool, patience: int, silence: int) -> bool:
    """A job goes on by itself if its protocol can wait at all and its program waits long enough."""
    return can_wait and patience >= silence


def night(pair: bool, fails_at: int | None, survives: bool = True, silence: int = TAKEOVER_MIN) -> tuple[int, int, int]:
    """Minutes spent backing up, waiting, and standing still until a person comes."""
    if fails_at is None:
        return NIGHT_MIN, 0, 0
    if not pair:
        return fails_at, 0, NIGHT_MIN - fails_at
    wait = min(silence, NIGHT_MIN - fails_at)
    rest = NIGHT_MIN - fails_at - wait
    return (fails_at + rest, wait, 0) if survives else (fails_at, wait, rest)


def confirmed_after(confirmed: list[int], on_shelves: list[int], in_partner: list[int]) -> list[int]:
    """The writes the second controller can account for: those on the shelves and those copied to its memory."""
    known = {*on_shelves, *in_partner}
    return [w for w in confirmed if w in known]


def book(backing_up: int, waiting: int, still: int):
    return ledger("One night, midnight to 08:00", "minutes",
                  [("Backing up", backing_up), ("Waiting for the second controller", waiting), ("Standing still until a person comes", still)],
                  "The night", "arithmetic")


def _step(label: str, when: str, *, pair: bool, fails_at: int | None, job: str, prose: dict[str, str], hold: int = 3) -> dict:
    survives = goes_on(job == "waits", PATIENCE_MIN, TAKEOVER_MIN)
    done, wait, still = night(pair, fails_at, survives)
    dead = fails_at is not None
    before = done if not dead else fails_at
    tens = [n // 10 for n in (before, wait, done - before, still)]
    other = "stops" if job == "waits" else "waits"
    first, second = ("dead", "warn") if dead else ("working", "on"), None
    if not pair:
        second = ("not bought", "off")
    else:
        second = ("took over", "on") if dead else ("waiting", "second")
    looks = [
        look("first", first[0], tone=first[1]), look("second", second[0], tone=second[1]),
        look(job, "stopped" if still else "went on" if dead else "sending", tone="warn" if still else "good" if dead else "on"),
        look(other, "not tonight", tone="off"),
        look("night", f"{done} minutes of backup", tone="good" if not still else "warn", cells=[("good", tens[0]), ("warn", tens[1]), ("good", tens[2]), ("off", tens[3])]),
        look("person", "comes at 08:00" if still else "asleep", tone="warn" if still else "off"),
        look("cache", "out here" if pair else "in the controller", tone="on" if pair else "off"), look("disks", tone="on"),
    ]
    lines = []
    if pair and not dead:
        lines += [line(job, "first", weight=0.6), line("first", "shelves", weight=0.6), line("first", "second", "a copy of each write", tone="second", weight=0.3),
                  line("second", "shelves", tone="off", weight=0.05, moving=False)]
    elif pair:
        lines += [line("second", "shelves", weight=0.6)]
        if not still:
            lines.append(line(job, "second", weight=0.6))
    elif not dead:
        lines += [line(job, "first", weight=0.6), line("first", "shelves", weight=0.6)]
    lit = [job, "first", "night", "shelves", "disks", *(["second", "cache"] if pair else []), *(["person"] if still else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(done, wait, still),
                readouts=[readout("minutes without a backup running", str(wait + still)), readout("someone has to get up", "yes" if still else "no")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One store for everybody's backups", dict(
            novice="This is a backup store. Its brain is a server called a controller, and its memory is shelves full of disks. Every night the company's servers send "
                   "it what has changed since the night before.",
            standard="A DD9410 is a controller, which is a server, and shelves of disks. It stores every piece of data once, so many nights fit. The backups of the whole "
                     "company go through this one controller.",
            expert="Single DD9410 head, expansion shelves, 186 to 748 TB usable."),
             when="in the afternoon", lit=["first", "shelves", "disks"], looks=[look("first", "one controller")], lines=[line("first", "shelves", weight=0.3)]),
        step(L, SETUP, "Two ways to send a backup", dict(
            novice="The computers talk to it in different ways. Dell's own way, called Boost, can wait and carry on when the store goes silent. Some older ways can't. "
                   "For those, a silence means that somebody has to start the job again.",
            standard="Backup programs that use Dell's protocol, DD Boost, can wait for the store and carry on. Jobs over NDMP, CIFS or a virtual tape library have to be "
                     "started again by hand after a break.",
            expert="Boost retries through a failover. CIFS, VTL and NDMP need a manual restart."),
             when="in the afternoon", lit=["waits", "stops"], looks=[look("waits", "can wait", tone="good"), look("stops", "can't wait", tone="warn")]),
        step(L, SETUP, "The night is eight hours long", dict(
            novice="Backups run at night, when nobody is working. Here that is from midnight to eight. Each square in the strip at the bottom is ten minutes. Green will "
                   "mean that the backup is running.",
            standard="The strip is one night, midnight to 08:00, ten minutes to a square. Green is backup, orange is waiting, grey is nothing happening.",
            expert="480-minute backup window."),
             when="in the afternoon", lit=["night"], looks=[look("night", "480 minutes", tone="on")]),
        _step("One controller, a good night", "Monday night", pair=False, fails_at=None, job="waits", prose=dict(
            novice="With one controller everything works. The whole strip is green. Most nights look like this.",
            standard="One controller, no failure: 480 minutes of backup.", expert="Single node, clean window.")),
        _step("One controller, and it dies", "Tuesday, 02:00", pair=False, fails_at=FAILS_AT_MIN, job="waits", prose=dict(
            novice="At two in the morning the controller dies. The disks are fine, but nothing else can reach them. The backup stands still until somebody comes in. "
                   "Six hours of the night are gone.",
            standard="The controller fails after two hours. The data on the shelves is safe and nothing can get at it. The other 360 minutes pass with no backup.",
            expert="Head failure at +120: 360 minutes lost, data intact but offline.")),
        _step("Two controllers, a good night", "Wednesday night", pair=True, fails_at=None, job="waits", prose=dict(
            novice="Now there are two. The first does all the work. It sends the second a copy of whatever it has just received, so that the second always knows where "
                   "things stand. Otherwise the second one waits. It was paid for, and tonight nobody got anything for it.",
            standard="A pair. The first controller works and copies each new write to the memory of the second. The second serves nobody. The night is no better than "
                     "Monday's.",
            expert="Active-standby: SDPM mirrored over 2 × 25 Gb/s RDMA. Zero benefit on a clean night.")),
        _step("Ten minutes and not the night", "Thursday, 02:00", pair=True, fails_at=FAILS_AT_MIN, job="waits", hold=5, prose=dict(
            novice="At two the first controller dies again. The second one notices, takes over the shelves and the name, and is ready after about ten minutes. The backup "
                   "program has been waiting and carries on where it was. Nobody had to get up. One orange square is all it cost.",
            standard="The first controller fails at 02:00. The second takes over shelves and address by itself in about ten minutes, and it already holds "
                     "every confirmed write. A backup program that waits half an hour goes on with the same job: 470 minutes of 480.",
            expert="Automatic failover, ~10 min. Mirrored SDPM, no acknowledged write lost. Boost client with a 30 min retry resumes: 470 of 480.")),
        _step("A job that can't wait", "Friday, 02:00", pair=True, fails_at=FAILS_AT_MIN, job="stops", hold=4, prose=dict(
            novice="The same failure, and this time an old file server is sending. The store is back after ten minutes, just as before. But this server's way of sending "
                   "can't pick up again. The store stands ready and the job stands still until somebody starts it in the morning.",
            standard="The same takeover for a job over NDMP. The store is back at 02:10. The job is not: it has to be started again by hand, and at that hour nobody is "
                     "there. The pair has saved nothing for this server.",
            expert="NDMP needs a manual restart: 120 + 10 + 350. HA buys availability of the target, not of the job.")),
    ])


#: What a backup program does when the store goes silent: (can its protocol wait, minutes it waits).
_PROGRAMS = [("has to be started by hand", (False, 0)), ("waits 5 minutes", (True, 5)), ("waits 15 minutes", (True, 15)), ("waits 30 minutes", (True, 30))]
_STORES = [("one controller", None), ("a pair, over in 10 minutes", 10), ("a pair, over in 20 minutes", 20)]


def _answer(store: int | None, hour: int, program: tuple[bool, int]):
    at, clock = hour * 60, f"0{hour}:00"
    if store is None:
        made = night(False, at)
        said = f"The night ends at {clock}. {made[2]} minutes pass with no backup, whatever the program does."
        return book(*made), said, "warn"
    survives = goes_on(*program, store)
    made = night(True, at, survives, store)
    if survives:
        return book(*made), f"The job goes on by itself after {store} minutes and gets {made[0]} of the {NIGHT_MIN} minutes.", "good"
    why = "nothing starts the job again" if not program[0] else f"the program gave up after {program[1]}"
    return book(*made), f"The store is back after {store} minutes, but {why}. {made[2]} minutes pass with no backup.", "warn"


WHAT_IF = what_if(
    "Choose the store, the hour and the program",
    L(novice="Break the store at an hour you choose. Then choose what the backup program does when the store goes silent. Look for the setting that makes the second "
             "controller worth its money.",
      standard="Choose the store, the hour of the failure and what the backup program does during the silence. A pair pays off only when the program waits longer than "
               "the takeover takes.",
      expert="HA value as a function of client retry timeout against failover time."),
    [("store", "The store", _STORES, 1),
     ("hour", "The controller dies at", [(f"0{h}:00", h) for h in (1, 2, 4, 7)], 1),
     ("program", "The backup program", _PROGRAMS, 3)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="At work",
    second="Waiting, in case it is needed",
    good="Backups that are running",
    warn="Dead, stopped or interrupted",
    ledger={"Backing up": "good", "Waiting for the second controller": "warn", "Standing still until a person comes": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
