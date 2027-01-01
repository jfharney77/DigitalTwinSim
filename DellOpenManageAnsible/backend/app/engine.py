"""200 servers and one file that says how they should be: run it, run it again, and get it wrong.

The ledger sorts the 200 servers into those that are as the file asks, those that
differ and those that cannot be reached. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import AT_ONCE, AWAY, DIFFERENT, SERVERS, WAIT_MINUTES
from .leveling import L

ACT_PHASE = "desired"
ACT_TITLE = "Run the same file again and again, and count what changes"
INTRO = L(
    novice="Somebody looks after 200 servers, which are large computers in a computer room. A short file says how each of them should be set up. A program reads the file, looks at every server, and changes "
           "only what does not fit. Watch what happens when it is run twice, and what happens when the file itself is wrong.",
    standard="A file says how 200 servers should be, not what to do to them. Running it brings the odd ones into line. Running it again changes nothing. A mistake in the file reaches all 200 just as "
             "surely.",
    expert="Desired state over 200 PowerEdge hosts: idempotent rerun, immediate reboots by default, and a bad value converges too.")

#: Servers as the file asks, different, and out of reach.
Fleet = tuple[int, int, int]


def run(fleet: Fleet, trial: bool = False, now: bool = True) -> tuple[Fleet, int]:
    """The fleet after a run, and how many servers restarted in it."""
    asked, different, away = fleet
    if trial or not now:
        return fleet, 0
    return (asked + different, 0, away), different


def return_of(fleet: Fleet) -> Fleet:
    """The unreachable servers are back. They missed the run, so they still differ."""
    asked, different, away = fleet
    return asked, different + away, 0


def rewrite(fleet: Fleet) -> Fleet:
    """One line of the file now says something else, so no server is as asked."""
    asked, different, away = fleet
    return 0, asked + different, away


def rounds(servers: int) -> int:
    return -(-servers // AT_ONCE)


def book(fleet: Fleet):
    asked, different, away = fleet
    return ledger("Where the 200 servers stand", "servers", [("As the file asks", asked), ("Different", different), ("Not reached", away)],
                  "Every server on the list", "arithmetic")


START: Fleet = (SERVERS - DIFFERENT - AWAY, DIFFERENT, AWAY)


def _step(label: str, when: str, fleet: Fleet, restarted: int, prose: dict[str, str], *, trial: bool = False, wrong: bool = False, later: bool = False, hold: int = 3) -> dict:
    asked, different, away = fleet
    changed = restarted > 0
    looks = [
        look("profile", "wrong word" if wrong else "full speed", "warn" if wrong else "on"),
        look("moment", "next restart" if later else "now", "good" if later else "on"),
        look("looking", "all " + str(asked + different), "second"),
        look("changing", "off: a trial" if trial else (str(restarted) if changed else "nothing"), "on" if changed else "off"),
        look("fleet", cells=[("good", asked - restarted), ("on", restarted), ("warn", different), ("off", away)],
             text=f"{different} differ" if different else (f"{restarted} changed" if changed else "nothing to do"), tone="warn" if different else ("on" if changed else "good")),
        look("count-asked", str(asked), "good" if asked else "off"),
        look("count-different", str(different), "warn" if different else "off"),
        look("count-away", str(away), "off"),
        look("restarts", str(restarted), "warn" if changed else "good"),
        look("five", f"{rounds(restarted)} round" + ("" if rounds(restarted) == 1 else "s") if changed else "no rounds", "on" if changed else "off"),
    ]
    lines = [line("file", "computer", tone="on", weight=0.3), line("looking", "fleet", tone="second", weight=0.4)]
    if changed:
        lines.append(line("changing", "fleet", tone="on", weight=max(0.25, restarted / SERVERS)))
    lit = ["file", "looking", "fleet", "count-asked", *(["changing", "restarts"] if changed else []), *(["count-different"] if different else []), *(["moment"] if later else []),
           *(["profile"] if wrong else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(fleet),
                readouts=[readout("restarted in this run", str(restarted)), readout("servers that differ", str(different))])


def simulate() -> list[IdeaState]:
    first, first_restarts = run(START)
    second, second_restarts = run(first)
    late, late_restarts = run(return_of(second))
    bad, bad_restarts = run(rewrite(late))
    mended, _ = run(rewrite(bad), trial=True, now=False)
    return number([
        step(L, SETUP, "A file, a computer and 200 servers", dict(
            novice="On the left is a short file. In the middle is an ordinary computer with a free program on it, called Ansible, and Dell's add-on for its servers. On the right are 200 servers, one square each. "
                   "Nothing has to be installed on the servers.",
            standard="The file is on the left, the computer that runs Ansible with Dell's modules is in the middle, and 200 servers are on the right. The modules talk to the small management computer inside "
                     "each server, so nothing is installed on it.",
            expert="Playbook, control node with dellemc.openmanage, 200 hosts via iDRAC. Agentless."),
             when="Monday, 09:00", lit=["file", "computer", "fleet"],
             looks=[look("fleet", "200 servers", "second", cells=[("second", SERVERS)])],
             lines=[line("file", "computer", weight=0.3)]),
        step(L, SETUP, "The file says how, not what to do", dict(
            novice="Each line names one thing and how it should be: start up this way, run at full speed, have this account. No line says \"change it\" or \"do it again\". The last line says when a change may "
                   "take hold. Nobody has written anything there, so the program will do it at once.",
            standard="Five lines, each a setting and its value. None is an instruction to do something. The last one, when a change takes hold, was left at what the BIOS module does by itself: now, with a "
                     "restart.",
            expert="Declarative attributes. apply_time is unset, so Immediate: reboot now."),
             when="Monday, 09:30", lit=["boot", "profile", "clock", "account", "moment"],
             looks=[look("boot", "UEFI"), look("profile", "full speed"), look("clock", "time.local"), look("account", "present"), look("moment", "now")]),
        _step("A trial run touches nothing", "Monday, 10:00", START, 0, dict(
            novice=f"First a trial. The program looks at every server and writes down what it would do. {START[0]} are already right, in green. {DIFFERENT} differ, in orange. {AWAY} do not answer, in grey. Nothing "
                   "was changed, and nobody noticed.",
            standard=f"A trial run looks and changes nothing: {START[0]} servers are as the file asks, {DIFFERENT} differ and {AWAY} cannot be reached.",
            expert=f"--check: {START[0]} ok, {DIFFERENT} would change, {AWAY} unreachable."), trial=True),
        _step("The real run, in the middle of the day", "Monday, 11:00", first, first_restarts, dict(
            novice=f"Now for real. The {DIFFERENT} odd servers, in yellow, are set right. That takes a restart, and the file does not say when, so they restart now, at eleven in the morning, with people working on "
                   f"them. The program takes {AT_ONCE} at a time, so it goes through them in {rounds(first_restarts)} rounds.",
            standard=f"The {DIFFERENT} servers that differed are changed, and because the file does not say when, they restart at eleven in the morning. Ansible takes {AT_ONCE} at a time: {rounds(first_restarts)} "
                     f"rounds, each of up to {WAIT_MINUTES} minutes.",
            expert=f"{DIFFERENT} changed, {DIFFERENT} reboots in business hours. forks=5: {rounds(first_restarts)} batches."), hold=4),
        _step("The same run again changes nothing", "Monday, 14:00", second, second_restarts, dict(
            novice="Somebody runs the same file again, because they are not sure whether it was done. The program looks at every server and finds each one as it should be. So it does nothing. No restart, no harm, and no "
                   "need to remember. The five grey ones still do not answer.",
            standard=f"The same file by mistake, or because nobody is sure. It looks at the {second[0]} servers it can reach, finds each as asked, and changes none. Nobody has to keep a list of what was done.",
            expert=f"Second pass: {second[0]} ok, 0 changed. Idempotent."), hold=5),
        _step("Five come back, and the file is run once more", "Tuesday, 08:00", late, late_restarts, dict(
            novice="The five grey servers are back on the network. Nobody looks up which ones they were. The same file is run a third time. It passes over the 195 that are right and sets the other five.",
            standard=f"The {AWAY} missing servers are back. The same file, once more: 195 are left alone and {late_restarts} are changed. All {SERVERS} are as asked.",
            expert=f"Rerun after recovery: 195 ok, {late_restarts} changed, 0 unreachable.")),
        _step("One wrong word reaches everybody", "Wednesday, 10:00", bad, bad_restarts, dict(
            novice=f"Somebody changes one word in the file, and it is the wrong one: a slow setting in place of the fast one. The program can't know that. It sets all {SERVERS} servers to exactly what the file says and "
                   f"restarts every one, {AT_ONCE} at a time. The counters look perfect. Only the first few rounds are a chance to notice and stop it.",
            standard=f"One word in the file is wrong, though it is a setting that exists. Every server becomes just what it says, with {bad_restarts} restarts in {rounds(bad_restarts)} rounds. The counters show {SERVERS} "
                     "as asked. The rounds are the only brake.",
            expert=f"Valid but wrong value: {bad_restarts} changed, {bad_restarts} reboots, 0 failed. Batches of {AT_ONCE} are the only brake."), wrong=True, hold=4),
        _step("Try it first, and say when", "Wednesday, 18:00", mended, 0, dict(
            novice=f"The word is put right. This time there is a trial first, and it says that {SERVERS} servers would change. That number would have been the warning in the morning. The last line now says to wait for the "
                   "next restart, so each server changes when it is restarted anyway. Until then it stays wrong. That is the price of not being disturbed.",
            standard=f"The word is put right and tried out first. The trial says {SERVERS} would change, which is what it would have said in the morning. The file now waits for each server's next restart, and until then "
                     "every one of them counts as different.",
            expert=f"--check: {mended[1]} would change. apply_time=OnReset: no forced reboot, drift stays until each host resets."), trial=True, later=True, hold=4),
    ])


def _answer(how: str, now: bool, odd: int):
    fleet: Fleet = (SERVERS - AWAY - odd, odd, AWAY)
    after, restarted = run(fleet, trial=how == "trial", now=now)
    again = 0
    if how == "twice":
        after, again = run(after, now=now)
    if odd == 0:
        said, tone = f"All {after[0]} servers in reach are already as asked, so this run does nothing at all.", "good"
    elif how == "trial":
        said, tone = f"The trial names {odd} servers that would change. None is touched.", "second"
    elif not now:
        said, tone = f"Nobody restarts today. {odd} servers stay different until each is restarted, " + ("however often the file is run." if how == "twice" else "tonight or in a month."), "on"
    elif how == "twice":
        said, tone = f"The first run restarts {restarted} servers and the second restarts {'none' if again == 0 else again}. Twice is the same as once.", "good"
    else:
        said, tone = f"{restarted} servers restart now, in {rounds(restarted)} rounds of {AT_ONCE}, and end as asked.", "warn"
    return book(after), said, tone


WHAT_IF = what_if(
    "Run it your way",
    L(novice="Choose what to run, when a change may take hold, and how many of the 195 servers in reach differ from the file. Compare running it once with running it twice.",
      standard="Choose the kind of run, when changes take hold, and how many of the 195 servers in reach differ. Look for what a second run adds. Then see what waiting for the next restart leaves undone.",
      expert="check, apply_time and drift count. A second pass adds no change; OnReset leaves drift."),
    [("how", "What you run", [("A trial", "trial"), ("The real thing", "once"), ("The real thing, twice", "twice")], 2),
     ("moment", "When a change takes hold", [("Now", True), ("At the next restart", False)], 0),
     ("odd", "Servers that differ", [(str(n), n) for n in (0, 5, DIFFERENT, 100, SERVERS - AWAY)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A line of the file, or changed in this run",
    second="Looking, or servers not yet looked at",
    good="As the file asks",
    warn="Different, wrong or restarted",
    off="Not reached, or nothing done",
    ledger={"As the file asks": "good", "Different": "warn", "Not reached": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
