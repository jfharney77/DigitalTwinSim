"""Fifty servers behind one kind of lock, a wrong command, a right one, and an evening of unlocking.

The ledger sorts the servers by lock and firmware. Whether a command is carried
out depends on the lock and on the kind of command, and never on whether the
command is a good idea.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DONE, FORGOTTEN, SERVERS, WAITING
from .leveling import L

ACT_PHASE = "lock"
ACT_TITLE = "A lock on fifty servers, and two commands that run into it"
INTRO = L(
    novice="Most harm to servers is not done by burglars. It is done by people who are allowed to be there, tired, at two in the morning, on the wrong machine. This product is a lock against that. When it is on, nobody can change the server's "
           "settings or its built-in software, not even the head administrator. Watch what the lock does to a mistake, and what it does to an urgent repair.",
    standard="System Lockdown Mode is a switch in iDRAC, the small computer that manages a Dell server. While it is on, settings and firmware can't be changed, whoever asks. It stops the mistake at night. It also stops the security update until "
             "somebody takes it off.",
    expert="iDRAC System Lockdown Mode: config and firmware writes refused for every role until it is disabled.")

#: Commands that go through iDRAC and are refused while the lock is on, and those that are allowed all the same.
BLOCKED = {"old-firmware": "putting old firmware on", "update": "the security update", "bios": "changing a BIOS setting", "boot-order": "changing the boot order"}
ALLOWED = {"restart": "a restart", "power-limit": "a power limit", "part": "the exchange of a broken part", "maker-tool": "a RAID card's update with its maker's own tool"}


def carried_out(command: str, locked: bool) -> bool:
    return command in ALLOWED or not locked


def book(fresh: int, stale: int, unlocked: int):
    return ledger("The fifty servers", "servers", [("Locked and up to date", fresh), ("Locked and out of date", stale), ("Not locked", unlocked)], "Servers in the hall", "illustrative")


def _step(label: str, when: str, now: tuple[int, int, int], prose: dict[str, str], *, script: str = "", admin: str = "", update: str = "", command: str = "", source: str = "", stale: int | None = None,
          bypass: bool = False, hold: int = 3) -> dict:
    """``now`` is the ledger, ``command`` what ``source`` sends at all fifty servers through iDRAC."""
    fresh, old, unlocked = now
    locked = fresh + old
    errors = sum(1 for i in range(SERVERS) if command and not carried_out(command, i < locked))
    through = SERVERS - errors if command else 0
    behind = old if stale is None else stale
    looks = [
        look("servers", f"{unlocked} not locked" if unlocked else f"all {SERVERS} locked", tone="second" if unlocked == SERVERS else "warn" if unlocked or old else "good",
             cells=[("good", fresh), ("warn", old), ("second", unlocked)]),
        look("lock", "off" if not locked else f"on, at {locked}", tone="on" if locked else "off"),
        look("script", script or "", tone="warn" if source == "script" else "off"),
        look("admin", admin or "", tone="on" if source == "admin" or admin else "off"),
        look("update", update or "", tone="second" if update else "off"),
        look("open-locks", str(unlocked), tone="second" if unlocked == SERVERS else "warn" if unlocked else "good"),
        look("errors", str(errors), tone="on" if errors else "off"),
        look("to-update", str(behind), tone="warn" if behind else "good"),
    ]
    lit = ["servers", "lock", "open-locks", "to-update", *(["errors"] if errors else []), *[i for i, t in (("script", script), ("admin", admin), ("update", update)) if t]]
    lines = []
    if source:
        lines.append(line(source, "lock", tone="warn" if source == "script" else "on", weight=0.4))
        if through:
            lines.append(line("lock", "servers", tone="warn" if source == "script" else "on", weight=max(0.1, 0.6 * through / SERVERS)))
    if bypass:
        lit.append("always")
        looks.append(look("always", "still works", tone="good"))
        lines.append(line("always", "servers", tone="good", weight=0.3))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(*now),
                readouts=[readout("error messages", str(errors)), readout("servers the command reached", str(through) if command else "no command")])


def simulate() -> list[IdeaState]:
    evening = (DONE, WAITING, FORGOTTEN)
    return number([
        step(L, SETUP, "Fifty servers and a small computer in each", dict(
            novice="Each square is a server. Inside every one sits a second, very small computer called iDRAC. Through it an administrator can change the server's settings and its built-in software from far away, even when the server is off. The "
                   "built-in software is called firmware.",
            standard=f"{SERVERS} servers. Each has an iDRAC, a small computer of its own that manages it over the network. Settings and firmware are changed through it, on one server or on all {SERVERS} at once.",
            expert=f"{SERVERS} hosts, managed out of band through iDRAC."),
             when="the first day", lit=["servers", "admin"], looks=[look("servers", tone="second", cells=[("second", SERVERS)])]),
        step(L, SETUP, "What the lock covers, and what goes past it", dict(
            novice="The lock is a switch in iDRAC. It covers whatever changes a server for good: settings, firmware, the list of users. It doesn't cover daily work. A server can still be switched off and on, and a broken part can be exchanged. "
                   "And it doesn't reach programs that run on the server itself and talk directly to a part, such as a tool from the maker of a drive.",
            standard="The lock covers settings, firmware and user accounts, on every way that leads through iDRAC. Restarts, power limits and the exchange of parts still work. So do the part makers' own tools, which run in the server's operating "
                     "system and don't ask iDRAC.",
            expert="In scope: config, firmware, accounts via GUI, RACADM, Redfish, IPMI, F2. Out of scope: power ops, part replacement, in-band vendor tools."),
             when="the first day", lit=["lock", "always", "past"], looks=[look("lock", "off", tone="off"), look("always", "allowed", tone="good"), look("past", "not stopped", tone="warn")]),
        _step("Set up, and still open", "the first day", (0, 0, SERVERS), dict(
            novice="All fifty servers are set up and running, and none is locked yet. Whatever command comes now is carried out, on all of them if somebody wishes. That is handy on the first day, and dangerous from the second.",
            standard="Fifty servers, set up and up to date, with no lock. Any command from anybody with the password would be carried out on all of them.", expert="50 configured, 0 locked. Every write goes through.")),
        _step("The lock goes on", "that evening", (SERVERS, 0, 0), dict(
            novice="The administrator turns the lock on at all fifty. No server has to restart for it. From now on they can look at everything and change nothing, and that includes the administrator.",
            standard="The administrator switches the lock on everywhere. No restart is needed. From now on every account can only read, their own included.", expert="Lockdown enabled on 50, no reboot. All roles read-only."),
              admin="locks all 50"),
        _step("The wrong command, at two in the morning", "a night in May, 02:00", (SERVERS, 0, 0), dict(
            novice="A script is a list of commands that a computer carries out by itself. This one runs with the administrator's own password and was meant for another hall. It tries to put old firmware on all fifty servers. Fifty times it gets an error, "
                   "and nothing has happened. The password was right. The lock didn't care.",
            standard="A script meant for another hall runs with full rights and tries to put old firmware on all fifty servers. It gets fifty errors and changes nothing. No password could have helped here, because it had the right one.",
            expert="Misdirected downgrade job with admin rights: 50 refusals, 0 writes."),
              script="old firmware", command="old-firmware", source="script", hold=4),
        _step("The right command gets the same answer", "a day in June, 09:00", (0, SERVERS, 0), dict(
            novice="An update appears that closes a hole through which attackers could come in. Every hour counts. The administrator sends it to all fifty servers and gets the same fifty errors as the script. The lock can't tell a good change from a bad one. "
                   "All fifty are safe from mistakes now, and all fifty still have the hole.",
            standard="A security update comes out, and all fifty servers are out of date in the same minute. The administrator sends it and gets fifty errors, exactly like the script in May. The lock looks at whether something changes, and never at why. Until it "
                     "is taken off, the hole stays open.",
            expert="Critical firmware released: 50 stale. Push refused 50 times. The lock checks for a write, not for intent."),
              admin="sends the update", update="closes a hole", command="update", source="admin", bypass=True, hold=5),
        _step("An evening of unlocking", "that Thursday, 22:00", evening, dict(
            novice=f"So the work begins: lock off, update on, lock on again, one server after the other. By midnight {DONE} are done. {WAITING} have to wait, because their programs may not be interrupted tonight. And two were updated but not locked "
                   "again. Nobody has noticed yet.",
            standard=f"Lock off, update, lock on: {DONE} servers are through by midnight. {WAITING} wait for another evening. {FORGOTTEN} have the update, and nobody turned their lock on again. The work is no longer in repairing. It is in unlocking and counting.",
            expert=f"Maintenance window: {DONE} closed out, {WAITING} deferred, {FORGOTTEN} updated and left unlocked."),
              admin="off, update, on", update=f"on {DONE + FORGOTTEN}", hold=4),
        _step("The script comes back", "Friday, 02:00", evening, dict(
            novice=f"The next night the script runs again, still aimed at the wrong hall. {SERVERS - FORGOTTEN} servers give an error. The two without a lock obey, and their new firmware is replaced by the old one. After each evening of maintenance somebody "
                   "should count the locks.",
            standard=f"The same script runs once more. {SERVERS - FORGOTTEN} servers refuse, and the {FORGOTTEN} that were left open take the old firmware. A lock protects only where it is on, so a list of open ones belongs to the end of every evening.",
            expert=f"Same job again: {SERVERS - FORGOTTEN} refusals, {FORGOTTEN} downgrades. Audit lock state after every window."),
              script="old firmware", command="old-firmware", source="script", stale=WAITING + FORGOTTEN, hold=4),
    ])


def after(command: str, forgotten: int, lifted: bool) -> tuple[int, int, int]:
    """The fifty servers once the command has been sent, in the ledger's order. Before it all are up to date.

    A security update leaves those out of date that refuse it, and old firmware those that take it.
    Locks that are taken off first go on again afterward; one that was left open stays open."""
    locked = SERVERS - forgotten
    stale = (command == "update" and not lifted) or (command == "old-firmware" and lifted)
    return (0, locked, forgotten) if stale else (locked, 0, forgotten)


def _answer(command: str, forgotten: int, lifted: bool):
    what = BLOCKED.get(command) or ALLOWED[command]
    locked = 0 if lifted else SERVERS - forgotten
    done = sum(carried_out(command, i < locked) for i in range(SERVERS))
    page = book(*after(command, forgotten, lifted))
    big = what[0].upper() + what[1:]
    if command in ALLOWED:
        said, tone = f"{big} goes through on all {SERVERS} servers, because the lock doesn't cover it.", "warn" if command == "maker-tool" else "good"
    elif lifted:
        n = SERVERS - forgotten
        tail = "no lock had to be opened" if n == 0 else f"{n} locks had to come off first and have to go on again"
        said, tone = f"{big} goes through on all {SERVERS}, and {tail}.", "on"
    elif done == 0:
        said, tone = f"{big} is refused by all {SERVERS} servers, whoever sends it.", "good" if command == "old-firmware" else "warn"
    elif done == SERVERS:
        said, tone = f"{big} is carried out on all {SERVERS}, because none of them is locked.", "warn" if command == "old-firmware" else "on"
    else:
        said, tone = f"{big} is refused by {SERVERS - done} servers and carried out on the {done} that were left open.", "warn"
    return page, said, tone


WHAT_IF = what_if(
    "Send a command",
    L(novice="Choose a command, how many locks were forgotten, and whether the locks are taken off first. Compare what the bad command and the good one leave behind. Then look for the commands that the lock doesn't stop at all.",
      standard="All fifty are up to date before the command. Choose it, the number of forgotten locks, and whether they are taken off first. The first four commands are treated alike, good or bad. The last four go past the lock.",
      expert="Command class against lock state across 50 hosts."),
    [("command", "Command", [("old firmware", "old-firmware"), ("a security update", "update"), ("a BIOS setting", "bios"), ("the boot order", "boot-order"), ("a restart", "restart"), ("a power limit", "power-limit"),
                             ("a new part for a broken one", "part"), ("a RAID maker's own tool", "maker-tool")], 1),
     ("forgotten", "Servers left open", [("none", 0), ("2", 2), ("10", 10), ("all 50", 50)], 0),
     ("lifted", "The locks", [("stay on", False), ("are taken off first", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The administrator, the lock and its errors",
    second="Not locked, or an update",
    good="Locked and up to date, or allowed",
    warn="Out of date, or something that can go wrong",
    ledger={"Locked and up to date": "good", "Locked and out of date": "warn", "Not locked": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert DONE + WAITING + FORGOTTEN == SERVERS
