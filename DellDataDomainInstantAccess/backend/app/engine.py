"""Eighty machines whose storage has died, and a backup store that lets 64 of them run.

The ledger splits the 80 into those on normal storage, those running out of the backup
and those that are down. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DAYS, FORGOTTEN, MACHINES, MOVED_ON_DAY_2, PLACES, REQUESTS
from .leveling import L

ACT_PHASE = "guest"
ACT_TITLE = "Run from the backup, and don't forget to move out"
INTRO = L(
    novice="A company's storage has died, and with it eighty of its computers. Copies of all of them lie in a backup store. Copying them back takes a long time. Instant Access leaves the copying out: the "
           "computers start right where their copies are. It is a wonderful trick, and it is a guest room. It has 64 beds, and it is booked for seven days.",
    standard="Instant Access starts virtual machines straight from their backup on a Data Domain store, with nothing copied back first. Up to 64 can run at once, for seven days unless someone extends the time. "
             "After that they need to live somewhere else.",
    expert="DD Instant Access via PPDM: up to 64 concurrent VMs, 7-day default retention, Storage vMotion to exit.")


def start(down: int, guests: int) -> tuple[int, int]:
    """Machines still down and machines in the store, after every free place has been filled."""
    room = min(down, PLACES - guests)
    return down - room, guests + room


def for_each(guests: int) -> int:
    """Requests a second for each guest if all share alike, rounded to tens."""
    return round(REQUESTS / guests / 10) * 10 if guests else 0


def book(home: int, guests: int, down: int):
    return ledger("The company's virtual machines", "machines", [("On normal storage", home), ("Running out of the backup", guests), ("Down", down)], f"All {home + guests + down}", "arithmetic")


def days_left(day: int, limit: int = DAYS) -> int:
    """Days left on the calendar, for a start on day 1."""
    return max(0, limit - (day - 1))


def _step(label: str, when: str, prose: dict[str, str], home: int, guests: int, down: int, day: int, *, storage: str, moving: bool = False, starting: bool = False, dead: bool = False,
          over: bool = False, hold: int = 3) -> dict:
    left = days_left(day) if guests or over else DAYS
    looks = [
        look("storage", storage, tone="warn" if dead else "good", cells=[("good", home), ("warn" if dead else "off", MACHINES - home)]),
        look("down", f"{down} down" if down else "none", tone="warn" if down else "off", cells=[("warn", down), ("off", MACHINES - down)]),
        look("hosts", f"{home + guests} running" if home + guests else "nothing to run", tone="on" if guests else "good" if home else "warn"),
        look("places", f"{guests} of {PLACES}" if guests else "all free", tone="on" if guests else "off", cells=[("on", guests), ("off", PLACES - guests)]),
        look("calendar", "over" if over else f"{left} day{'' if left == 1 else 's'} left" if guests else "not started", tone="warn" if over else "on" if guests else "off",
             cells=[("on" if guests else "off", left), ("warn" if over else "off", DAYS - left)]),
        look("backups", f"{MACHINES} copies", tone="second"),
        look("fast-disks", "at work" if guests else "idle", tone="on" if guests else "off"),
        look("manager", "starts them" if starting else "moves them" if moving else "watches" if guests else "time is up" if over else "ready", tone="on" if guests else "warn" if over else "second"),
        look("each", f"about {for_each(guests):,}" if guests else "none", tone="on" if guests else "off"),
    ]
    lines = []
    if guests:
        lines += [line("backups", "fast-disks", tone="second", weight=0.3), line("places", "hosts", weight=max(0.2, guests / PLACES))]
    if home and not dead:
        lines.append(line("hosts", "storage", tone="good", weight=max(0.2, home / MACHINES)))
    if starting:
        lines.append(line("manager", "calendar", moving=True, weight=0.3))
    lit = ["storage", "hosts", "backups", *(["down"] if down else []), *(["places", "calendar", "fast-disks", "manager", "each"] if guests or over else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(home, guests, down),
                readouts=[readout("people can work on", f"{home + guests} of {MACHINES}"), readout("running out of the backup", str(guests))])


def simulate() -> list[IdeaState]:
    down, guests = start(MACHINES, 0)
    first = (0, guests, down)
    later_down, later_guests = start(down, guests - MOVED_ON_DAY_2)
    second = (MOVED_ON_DAY_2, later_guests, later_down)
    fourth = (MACHINES - FORGOTTEN, FORGOTTEN, 0)
    end = (MACHINES - FORGOTTEN, 0, FORGOTTEN)
    return number([
        step(L, SETUP, "Computers made of files", dict(
            novice="A virtual machine is a computer that exists only as a program and a few very large files. This company has eighty of them: mail, accounts, the shop, and so on. Large servers, called hosts, "
                   "run them, and the files lie on the storage at the left. One square is one machine.",
            standard="Eighty virtual machines run on a few hosts. Their disks are large files on the storage at the left. One square stands for one machine.",
            expert="80 VMs, VMDKs on the production array."),
             when="an ordinary day", lit=["storage", "hosts"], looks=[look("storage", "80 at home", tone="good", cells=[("good", MACHINES)]), look("hosts", "80 running", tone="good")],
             lines=[line("hosts", "storage", tone="good", weight=0.8)]),
        step(L, SETUP, "A copy of each, every night", dict(
            novice="Every night a copy of all eighty goes into the box on the right, a Data Domain. It is built to keep a great many copies in little space. It is a vault, and nobody works in it. Nobody "
                   "has needed it so far.",
            standard="A Data Domain store on the right takes a backup of every machine each night. It is built for keeping copies in little space, not for running machines all day.",
            expert="Nightly image backups to DD. A dedupe target, not primary storage."),
             when="every night", lit=["storage", "hosts", "backups", "manager"],
             lines=[line("hosts", "storage", tone="good", weight=0.8)],
             looks=[look("storage", "80 at home", tone="good", cells=[("good", MACHINES)]), look("hosts", "80 running", tone="good"), look("backups", f"{MACHINES} copies", tone="second"), look("manager", "copies them", tone="second")]),
        _step("The storage dies", "day 1, morning", dict(
            novice="The storage fails, and all eighty machines stop. Mail, accounts, shop: everything is dark. The copies are safe next door. New storage comes tomorrow. Copying eighty machines back would begin "
                   "only then and would take many hours more.",
            standard="The storage fails and all 80 machines are down. The backups are sound. New storage arrives tomorrow, and a normal restore can start only then.",
            expert="Array lost, 80 VMs down, backups intact. Nowhere to restore to until day 2."),
              0, 0, MACHINES, 1, storage="dead", dead=True),
        _step("64 start straight from the backup", "day 1, before noon", dict(
            novice="The hosts are shown the copies in the vault as if they were a disk, and the machines simply start. Sixty-four squares light up. Not one byte has been copied back. People log in and work. "
                   "Sixteen machines have to wait, because the vault has no more places. The important ones went first.",
            standard="The hosts start 64 machines directly from their backups. Nothing was copied back first. The other 16 wait, because 64 at once is the limit. The most important went first.",
            expert="64 concurrent IA sessions, zero bytes restored. 16 queued at the cap."),
              *first, 1, storage="dead", dead=True, starting=True, hold=5),
        _step("The first 20 move out", "day 2", dict(
            novice="The new storage stands. Twenty machines move over to it while they keep running, and their users notice nothing. That frees twenty places in the vault, and the sixteen that were waiting "
                   "start there. Everybody is back at work.",
            standard="New storage is ready. Twenty machines are moved to it with Storage vMotion, without stopping. The 16 that were waiting take their places in the store. All 80 are running.",
            expert="20 Storage vMotions complete, 16 more IA sessions start. 80 of 80 up."),
              *second, 2, storage=f"{MOVED_ON_DAY_2} at home", moving=True),
        _step("Five are left, and nobody owns them", "day 4", dict(
            novice="Nearly all have moved. Five test machines are still in the vault. They run well, so nobody complains, and nobody thinks of them. The calendar has four days left. On a machine you can't "
                   "see where it lives.",
            standard="75 machines are on the new storage. Five test machines still run out of the backup. They work, so nobody reports anything. Four of the seven days are left.",
            expert="75 migrated, 5 IA sessions orphaned, 4 days of retention left."),
              *fourth, 4, storage="75 at home"),
        _step("The seven days are over", "day 8", dict(
            novice="The time is up, and the five are down. Whatever they had written in those seven days is gone. So this twin assumes: Dell's pages give the period and don't say what happens at its end. One click "
                   "would have extended the time, and a move would have settled it. Running from the backup was the start of the rescue, and somebody has to finish it.",
            standard="The period runs out and the five machines are down, with everything they wrote since day 1. That end is this twin's assumption. Dell names seven days as the default and doesn't describe "
                     "what follows. Extending the time or moving the five would have prevented it.",
            expert="Retention expires, 5 VMs lost with a week of deltas. Assumed: Dell documents the default, not the expiry behavior."),
              *end, 8, storage="75 at home", over=True, hold=4),
    ])


def outcome(machines: int, storage_day: int, limit: int) -> tuple[int, int, int]:
    """Machines at home, in the store and down on the evening before new storage arrives."""
    guests = min(machines, PLACES) if storage_day - 1 <= limit else 0
    return 0, guests, machines - guests


def _answer(machines: int, storage_day: int, limit: int):
    home, guests, down = outcome(machines, storage_day, limit)
    made = book(home, guests, down)
    if not guests:
        return made, f"The {limit} days ran out before the new storage came on day {storage_day}. By this twin's assumption all {machines} machines are down.", "warn"
    each = f"about {for_each(guests):,} requests a second for each"
    if down:
        return made, f"{guests} run out of the backup, with {each}. {down} stay down until the first ones move out on day {storage_day}.", "second"
    return made, f"All {machines} run out of the backup until day {storage_day}, with {each}.", "good"


WHAT_IF = what_if(
    "Plan your own bad week",
    L(novice="Choose how many machines you have, when new storage arrives and how long the guests may stay. You see the evening before the storage comes. Look for the two walls: the beds and the calendar.",
      standard="Choose the number of machines, the day on which new storage is ready and the length of stay. The ledger shows the evening before. The two limits are 64 places and the days.",
      expert="Concurrency cap and retention against array lead time."),
    [("machines", "Machines", [(str(n), n) for n in (5, 20, 40, 64, 80, 120, 200)], 4),
     ("storage_day", "New storage is ready on", [(f"day {n}", n) for n in (2, 5, 8, 10, 15, 21)], 0),
     ("limit", "How long they may stay", [("7 days", DAYS), ("extended to 14", 2 * DAYS)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Running out of the backup",
    second="The backups, and the program for them",
    good="On normal storage",
    warn="Down, dead, or out of time",
    off="Free, idle, or not there",
    ledger={"On normal storage": "good", "Running out of the backup": "on", "Down": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
