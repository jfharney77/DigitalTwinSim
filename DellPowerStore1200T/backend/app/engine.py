"""Two arrays that hold one volume, and what each does when it hears nothing from the other.

The ledger is 100 virtual machines: running at A, running at B, stopped. The
rule that decides is ``who_goes_on``, and it never lets both sides write while
they cannot hear each other.
"""

from __future__ import annotations

from typing import Iterable

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import GLASS_KM_PER_MS, KM_BETWEEN, MACHINES
from .leveling import L

ACT_PHASE = "metro"
ACT_TITLE = "The two buildings stop hearing each other"
INTRO = L(
    novice="A company keeps the same data in two buildings at once, so that a fire can't take it. The hard question is not the fire. It is the moment when each building hears nothing from the "
           "other and doesn't know why. If both carried on there would soon be two different versions. So it was settled beforehand which one gives way. Watch what that rule does on a bad day.",
    standard="Two PowerStore arrays hold one volume and both take writes. When they stop hearing each other, only one may go on, and which one is settled beforehand. The rule is safe, and it has a "
             "hole: if the side that was to go on has burned down, the other has stopped too, with all the data in its hands.",
    expert="Metro Volume, polarization to the preferred side, and why the witness exists.")

SITES = ("a", "b")


def round_trip_ms(km: float) -> float:
    return 2 * km / GLASS_KM_PER_MS


def who_goes_on(events: Iterable[str], preferred: str = "a", witness: str = "none") -> set[str]:
    """The sites whose array takes writes after ``events``: "line" breaks, "a", "b" or "witness" is lost.

    ``witness`` is where it stands: "none", "third" for a place of its own, or "a"/"b".
    """
    other = "b" if preferred == "a" else "a"
    up = {"a", "b"}
    writing = {"a", "b"}
    parted = False
    asked = witness != "none"
    for e in events:
        if e == "witness":
            asked = False
            continue
        if e in up:
            up.discard(e)
            if witness == e:
                asked = False
        if not parted:
            parted = True
            if preferred in up:
                writing = {preferred}
            else:
                writing = {other} if asked and other in up else set()
            asked = False
        writing &= up
    return writing


def machines(writing: set[str], up: set[str], restarted: bool) -> tuple[int, int, int]:
    """Virtual machines running at A, at B, and stopped. Half start at each site."""
    half = MACHINES // 2
    run = {s: half if s in writing and s in up else 0 for s in SITES}
    stopped = MACHINES - sum(run.values())
    if restarted and writing & up:
        run[sorted(writing & up)[0]] += stopped
        stopped = 0
    return run["a"], run["b"], stopped


def book(a: int, b: int, stopped: int):
    return ledger("Where the virtual machines are", "machines", [("Running in building A", a), ("Running in building B", b), ("Stopped", stopped)], "All of them", "arithmetic")


def _step(label: str, when: str, events: list[str], witness: str, restarted: bool, prose: dict[str, str], lit: list[str], waiting: str = "", hold: int = 3) -> dict:
    writing = who_goes_on(events, "a", witness)
    up = {s for s in SITES if s not in events}
    a, b, stopped = machines(writing, up, restarted)
    cut, burnt = "line" in events, "a" in events
    parted = cut or burnt

    def grid(site: str, run: int):
        dead = MACHINES // 2 if run == 0 and stopped else 0
        return look(f"machines-{site}", f"{run} running" if run else f"{dead} stopped" if dead else "none here", tone="good" if run else "warn" if dead else "off",
                    cells=[("good", run), ("warn", dead)])

    def array(site: str):
        if site not in up:
            return look(f"array-{site}", "burnt", tone="warn")
        return look(f"array-{site}", "takes writes" if site in writing else "has stopped", tone="good" if site in writing else "off")

    # A shut copy stays whole while nobody writes, and falls behind when the other side does.
    half = {s: "warn" if s not in up else "good" if s in writing else "off" if writing else "second" for s in SITES}
    whole = sum(t in ("good", "second") for t in half.values())
    overruled = "b" in writing and burnt
    looks = [look("running", f"{a + b} of {MACHINES}", tone="warn" if stopped else "good", fill=(a + b) / MACHINES), look("copies", str(whole), tone="second"),
             grid("a", a), grid("b", b), array("a"), array("b"),
             look("flag-a", "burnt" if burnt else "goes on", tone="off" if burnt else "second"), look("flag-b", "may go on" if overruled else "gives way", tone="on" if overruled else "off"),
             look("link", "broken" if cut else "silence" if burnt else f"{KM_BETWEEN} km", tone="warn" if parted else "good"),
             look("volume", "complete, and nobody may use it" if not writing else "the same on both sides" if len(writing) == 2 else f"only {sorted(writing)[0].upper()} may write",
                  tone="warn" if not writing else "good", cells=[(half["a"], 1), (half["b"], 1)]),
             look("witness", "none" if witness == "none" else "tells B to go on" if burnt else "listens to both", tone="off" if witness == "none" else "on" if burnt else "second"),
             look("restart", "starts 50" if restarted else "waits" if stopped else "nothing to do", tone="on" if restarted else "off")]
    lines = []
    if not parted:
        lines += [line("array-a", "link", tone="good", weight=0.4), line("link", "array-b", tone="good", weight=0.4)]
    elif cut:
        lines += [line("array-a", "link", tone="warn", weight=0.2, moving=False), line("link", "array-b", tone="warn", weight=0.2, moving=False)]
    else:
        lines.append(line("link", "array-b", tone="warn", weight=0.2, moving=False))
    for s, run in (("a", a), ("b", b)):
        if run:
            lines.append(line(f"machines-{s}", f"array-{s}", tone="good", weight=run / 160))
    if witness != "none":
        lines.append(line("witness", "array-b", tone="on" if burnt else "second", weight=0.3 if burnt else 0.1))
        if not burnt:
            lines.append(line("witness", "array-a", tone="second", weight=0.1))
    who = " and ".join(s.upper() for s in sorted(writing)) or "nobody"
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(a, b, stopped),
                readouts=[readout("who may write", who), readout(*(("each write waits", waiting) if waiting else ("data lost", "none")))])


def simulate() -> list[IdeaState]:
    wait = f"{round_trip_ms(KM_BETWEEN):g} ms or more"
    return number([
        step(L, SETUP, "Two buildings, each with an array", dict(
            novice="A company has two buildings, A on the left and B on the right. In each stands a PowerStore, a machine full of drives that holds the company's data. Beside it run 50 virtual machines, "
                   "which are computers made of software: the mail, the web shop, the payroll.",
            standard="Two sites, each with a PowerStore 1200T and servers that run 50 virtual machines. The machines keep their disks on the array beside them.",
            expert="Two sites, one 1200T and 50 VMs each, non-uniform host access."),
             when="day 1", lit=["site-a", "site-b", "array-a", "array-b", "machines-a", "machines-b"],
             looks=[look("machines-a", "50 running", tone="good", cells=[("good", 50)]), look("machines-b", "50 running", tone="good", cells=[("good", 50)])]),
        step(L, SETUP, "One volume in both places", dict(
            novice="The bar at the bottom is the data. Its left half is the copy in A and its right half is the copy in B, and they are the same at every moment. When a machine saves something, the answer "
                   "\"saved\" comes only after both buildings have it.",
            standard="A Metro Volume lies on both arrays. Either side takes writes, and a write counts only when both have it.",
            expert="Metro Volume: active/active, synchronous. Ack after both sides persist."),
             when="day 1", lit=["volume", "link", "array-a", "array-b"],
             looks=[look("volume", "the same on both sides", tone="good", cells=[("good", 2)]), look("link", f"{KM_BETWEEN} km", tone="good")],
             lines=[line("array-a", "link", tone="good"), line("link", "array-b", tone="good")]),
        step(L, SETUP, "Settled beforehand", dict(
            novice="On the first day the company also settles something that sounds rude. If the two ever stop hearing each other, A goes on and B gives way. A is called the preferred side.",
            standard="One side is made preferred when the volume is set up, here A. If the two lose each other, the preferred side goes on and the other stops.",
            expert="Role: A preferred, B non-preferred."),
             when="day 1", lit=["flag-a", "flag-b"], looks=[look("flag-a", "goes on", tone="second"), look("flag-b", "gives way", tone="off")]),
        _step("An ordinary day", "day 200", [], "none", False, dict(
            novice="50 machines run in each building. Everything they save goes to both. Green means that it works and may write.",
            standard="50 machines at each site, both arrays taking writes, in green.",
            expert="Operating normally: 50/50."), ["machines-a", "machines-b", "volume"]),
        _step("A digger cuts the line", "day 201, 10:00", ["line"], "none", False, dict(
            novice="The cable between the buildings is cut. Both buildings are fine, but each hears only silence. If both went on, the web shop would sell the same chair twice. So the rule is applied: A goes "
                   "on and B stops. The 50 machines in B have lost their disk and stop too.",
            standard="The line breaks and each side hears silence. By the rule A goes on and B stops taking reads and writes. The 50 machines at B lose their disks.",
            expert="Link loss: polarization to A. B's paths go unavailable, 50 VMs down."), ["link", "array-a", "array-b", "flag-b", "machines-b"]),
        _step("Started again in A", "day 201, a little later", ["line"], "none", True, dict(
            novice="VMware, the program that runs the machines, sees that 50 have stopped and starts them again in building A, where the data is. All 100 run there now. The rule has worked.",
            standard="VMware starts the 50 machines again at A, where the volume is still in use. All 100 run there. This is the case the rule was made for.",
            expert="vSphere HA restarts 50 VMs at A: 100/0/0."), ["restart", "machines-a"]),
        _step("The preferred building burns", "day 300", ["a"], "none", False, dict(
            novice="The line was mended long ago and all was as before. Now building A burns down. B has every byte. But B only hears silence, just as it did when the cable was cut, and it can't tell the "
                   "difference. So it does what was agreed, and gives way. A complete copy of the data stands there, and not one machine is running.",
            standard="A burns down. B holds a complete copy, and all B hears is silence, the same as with a cut line. By the rule it stops. Nothing is lost and nothing runs, until a person who knows that "
                     "A is gone tells B to go on.",
            expert="Preferred site lost, no witness: B stays unavailable, 0/0/100, RPO 0. Manual promote needed."), ["array-a", "array-b", "flag-b", "volume", "link", "running", "copies"], hold=5),
        _step("The same fire, with a witness", "another day 300", ["a"], "third", True, dict(
            novice="Run the fire again, with one thing added: a small server in a third place, called the witness. It holds no data and only listens to both. When A falls silent, B asks the "
                   "witness. The witness can't hear A either, so it tells B to go on. The 50 machines there keep running, and the 50 from A are started beside them.",
            standard="The same fire with a witness, a small server at a third site that listens to both. It can't reach A either, so B goes on, and the 50 machines from A are started there too. It has to have been in "
                     "touch with both beforehand.",
            expert="Witness engaged: B stays online, HA restarts A's 50 there: 0/100/0."), ["witness", "array-b", "machines-b", "restart"], hold=4),
        _step("What it costs on every other day", "day 400", [], "third", False, dict(
            novice=f"Building A stands again. The price of all this is paid on ordinary days. Each time a machine saves something, it has to wait until the other building has it as well. Over {KM_BETWEEN} km "
                   "and back that is half a thousandth of a second at the very least. It sounds like nothing, and a busy program saves thousands of times one after the other.",
            standard=f"Back to normal, now with a witness. Each write waits for the other site: at least {round_trip_ms(KM_BETWEEN):g} ms for {KM_BETWEEN} km there and back. Dell allows at most 5 ms, "
                     "so the second building can't be just anywhere.",
            expert=f"Steady state: ≥ {round_trip_ms(KM_BETWEEN):g} ms added per write at {KM_BETWEEN} km. Limit 5 ms RTT."), ["link", "volume", "witness"], waiting=wait),
    ])


_EVENTS = {"line": ["line"], "a": ["a"], "b": ["b"], "line-a": ["line", "a"]}


def _answer(happens: str, witness: str, preferred: str):
    events = _EVENTS[happens]
    writing = who_goes_on(events, preferred, witness)
    up = {s for s in SITES if s not in events}
    a, b, stopped = machines(writing, up, True)
    if writing:
        site = sorted(writing)[0].upper()
        how = " The witness told it to." if site.lower() != preferred else ""
        return book(a, b, stopped), f"Building {site} goes on, and all {MACHINES} machines run there in the end.{how}", "good"
    left = sorted(up)[0].upper()
    if witness == "none":
        why = "and there is no witness to tell it more"
    elif happens == "line-a":
        why = "because it stopped when the line broke, and after that the witness is no longer asked"
    else:
        why = f"because the witness burned with building {witness.upper()}"
    return book(a, b, stopped), f"Everything stops. Building {left} stands there with the data and keeps still, {why}.", "warn"


WHAT_IF = what_if(
    "Choose a bad day",
    L(novice="Choose what goes wrong, where the witness stands, and which building is preferred. VMware then starts again whatever it can. Look for the days when everything stops although the data is "
             "safe.",
      standard="Choose the failure, the place of the witness and the preferred side. The ledger shows the end of the day, after VMware has started what it can. Two of the bad days are bad even with a "
               "witness.",
      expert="Failure, witness placement, preferred role: end state after HA restart."),
    [("happens", "What goes wrong", [("the line breaks", "line"), ("A burns down", "a"), ("B burns down", "b"), ("the line breaks, then A burns", "line-a")], 1),
     ("witness", "The witness stands", [("nowhere, there is none", "none"), ("in a third place", "third"), ("in building A", "a")], 0),
     ("preferred", "Preferred side", [("A", "a"), ("B", "b")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A step somebody takes",
    second="Settled beforehand, or a whole copy",
    good="Running, and may write",
    warn="Stopped, broken or burnt",
    ledger={"Running in building A": "good", "Running in building B": "good", "Stopped": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
