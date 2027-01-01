"""Twenty cables on two servers, and how many come off when a part has to be changed.

One server has the folding arm behind it and the other hasn't. The ledger counts
where the cables are; the panel asks the same question for any job on the two.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ARM_DEPTH, CABLES, PIECES_LEFT, PIECES_RIGHT, POWER_CORDS
from .leveling import L

ACT_PHASE = "pull"
ACT_TITLE = "One fan and one power supply, on two servers"
INTRO = L(
    novice="Behind a server in a rack hang many cables. To change a part under the lid, the server has to be drawn out like a drawer, and the cables hold it back. This product is a folding arm that the cables "
           "lie in. When the server comes out, the arm unfolds and the cables come along. Watch two equal servers, one with the arm and one without, when a fan breaks in each.",
    standard="A cable management arm folds up behind a server on sliding rails and carries its cables. A server with the arm comes out running, with every cable on. One without it has to be switched off and "
             "freed first. The price comes later, when something behind the arm needs changing.",
    expert="CMA: in-aisle service with cables attached, at 129 mm of depth and in front of the rear FRUs.")


def cables_off(back: str, job: str, cables: int = CABLES) -> int:
    """How many cables come off one server for a job. ``back`` is left, right, none or fixed."""
    arm = back in ("left", "right")
    if job == "drive":
        return 0
    if job == "supply":
        return 1
    if job == "fan-running":
        return 0 if arm else cables
    return POWER_CORDS if arm else cables


def keeps_running(back: str, job: str) -> bool:
    return job in ("drive", "supply") or (job == "fan-running" and back in ("left", "right"))


def pieces(back: str, job: str) -> int:
    """Pieces of the arm that have to come off to reach the outer power supply."""
    return {"left": PIECES_LEFT, "right": PIECES_RIGHT}.get(back, 0) if job == "supply" else 0


def moves(off: int) -> int:
    """Every cable that comes off goes back on."""
    return 2 * off


def book(a: int, b: int):
    return ledger("Where the twenty cables are", "cables", [("Plugged in at server A, with the arm", a), ("Plugged in at server B, without", b), ("Unplugged", 2 * CABLES - a - b)],
                  "Cables on the two servers", "illustrative")


def _server(name: str, plugged: int, cables_say: str, place: str, says: str, tone: str, supply: str = "") -> tuple[list, list, list]:
    """One server on the map. ``place`` is rack or aisle, ``says`` its reading there, ``supply`` what its outer supply reads."""
    loose = CABLES - plugged
    own = "on" if name == "a" else "second"
    here = place == "aisle"
    dark = tone == "off" or here
    looks = [
        look(f"cables-{name}", cables_say, tone="warn" if loose else own, cells=[(own, plugged), ("warn", loose)]),
        look(f"rack-{name}", "pulled out" if here else says, tone="off" if here else tone),
        look(f"aisle-{name}", says if here else "", tone=tone if here else "off"),
        look(f"supply-{name}", supply, tone="warn" if supply else "off" if dark else "good"),
    ]
    lit = [f"cables-{name}", f"rack-{name}", *([f"aisle-{name}"] if here else []), *([f"supply-{name}"] if supply else [])]
    if not plugged:
        return looks, [line(f"strip-{name}", f"cables-{name}", tone="off", moving=False)], lit
    weight = 0.8 * plugged / CABLES
    path = [f"strip-{name}", f"cables-{name}", f"rack-{name}", *([f"aisle-{name}"] if here else [])]
    return looks, [line(x, y, tone=own, weight=weight) for x, y in zip(path, path[1:])], lit


def _step(label: str, when: str, prose: dict[str, str], *, a: tuple, b: tuple, up: int = 2, moved: tuple[int, int] = (0, 0), off_pieces: int = 0, hold: int = 3) -> dict:
    looks_a, lines_a, lit_a = _server("a", *a)
    looks_b, lines_b, lit_b = _server("b", *b)
    counters = [look("running", f"{up} of 2", tone="good" if up == 2 else "warn"), look("moves-a", str(moved[0])), look("moves-b", str(moved[1]), tone="second"),
                look("pieces", str(off_pieces), tone="warn" if off_pieces else "good")]
    return step(L, ACT_PHASE, label, prose, when=when, lit=[*lit_a, *lit_b, "running", "moves-a", "moves-b", "pieces"], looks=[*looks_a, *looks_b, *counters], lines=[*lines_a, *lines_b],
                hold=hold, book=book(a[0], b[0]), readouts=[readout("servers running", f"{up} of 2"), readout("cable moves for this job", f"{moved[0]} at A, {moved[1]} at B")])


_FINE_A = (CABLES, "all plugged in", "rack", "running", "good")
_FINE_B = (CABLES, "all plugged in", "rack", "running", "good")


def simulate() -> list[IdeaState]:
    off_a, off_b = cables_off("right", "fan-running"), cables_off("none", "fan-running")
    one_a, one_b = cables_off("right", "supply"), cables_off("none", "supply")
    return number([
        step(L, SETUP, "Two servers and their cables", dict(
            novice="You are looking down on a rack from above. At the bottom is the aisle where people stand. At the top is the back of the rack, with the sockets. Two equal servers lie side by side. Each has ten "
                   "cables at its back: two for power and eight for data.",
            standard="A rack seen from above, front at the bottom. Servers A and B are the same, on the same sliding rails, with ten cables each. In a real rack one would lie above the other.",
            expert="Two identical 2U hosts on sliding rails, 10 cables each, plan view."),
             when="the day they were fitted", lit=["strip-a", "strip-b", "rack-a", "rack-b", "cables-b"],
             looks=[look("cables-b", "all plugged in", tone="second", cells=[("second", CABLES)]), look("rack-a", "running", tone="good"), look("rack-b", "running", tone="good")]),
        step(L, SETUP, "The arm goes on one of them", dict(
            novice=f"Server A gets the arm. It is made of long flat pieces with joints, like the arm of a desk lamp, and the cables lie in it. While the server is in the rack the arm is folded up behind it. There it "
                   f"takes {ARM_DEPTH} millimeters, about the length of a pen.",
            standard=f"The arm clips to the rails behind server A, and its ten cables are laid into it. Folded, it takes {ARM_DEPTH} mm behind the server, by Dell's figures for an R760. In some racks the rear door no "
                     "longer closes over it.",
            expert=f"CMA on host A: {ARM_DEPTH} mm (895 less 766, R760). Check rear door and PDU clearance."),
             when="ten minutes later", lit=["cables-a", "rack-a", "strip-a"], looks=[look("cables-a", f"{ARM_DEPTH} mm deep", cells=[("on", CABLES)]), look("rack-a", "running", tone="good")],
             lines=[line("strip-a", "cables-a", weight=0.8), line("cables-a", "rack-a", weight=0.8)]),
        _step("In each a fan has failed", "a Tuesday, 10:00", dict(
            novice="A year on, one fan has stopped in each server. The other fans turn faster, so both keep working. But the fan is under the lid, and to open the lid the server has to come out of the rack.",
            standard="One fan has failed in A and one in B. Both still run on the rest. The fans sit under the lid, so both servers have to come out to the front.",
            expert="One failed fan each, degraded but up. Lid access required."),
              a=(CABLES, "all plugged in", "rack", "a fan failed", "warn"), b=(CABLES, "all plugged in", "rack", "a fan failed", "warn")),
        _step("Server A comes out and goes on working", "10:10", dict(
            novice="Somebody pulls server A toward them. Behind it the arm unfolds, and all ten cables come along. The server stands open in the aisle and is still doing its work. The old fan comes out, a new one goes "
                   "in, the lid closes. Not one cable was touched.",
            standard="Server A is drawn out on its rails, the arm opens behind it, and all ten cables stay plugged in. It is open and running, and the fan is changed. Cables moved: none. An older Dell manual allows "
                     "five minutes with the lid off. For some models Dell's steps have you switch off first, so look yours up.",
            expert="A extended to service position under load, 0 of 10 cables off. Hot-swap fan, lid-off time limited. Check the model's own fan procedure."),
              a=(CABLES - off_a, "all 10 come along", "aisle", "open and running", "good"), b=(CABLES, "all plugged in", "rack", "a fan failed", "warn"), hold=5),
        _step("Server B has to stop first", "10:30", dict(
            novice="Server B has no arm. Its cables are too short to follow it, so all ten have to come off, and the power cables are among them. Whatever the server was doing stops. Only then can it be pulled out.",
            standard="Without the arm the ten cables hold server B back. Dell's paper says to switch it off and unplug them all before it moves. It stands open in the aisle, dark, and its work has "
                     "stopped or moved elsewhere.",
            expert="B: shutdown, 10 of 10 cables off, then extend."),
              a=_FINE_A, b=(CABLES - off_b, "all 10 are off", "aisle", "open, and off", "warn"), up=1, moved=(moves(off_a), off_b)),
        _step("Ten cables back into ten holes", "11:15", dict(
            novice="The new fan is in, and server B slides back. Now each cable has to find the hole it came out of. Two in the wrong order, and part of the network is gone. Twenty moves of the hand for one fan, against "
                   "none at server A.",
            standard="All ten cables go back, each into its own port, and server B starts again. One fan took 20 moves of the hand here and none at A. Labels on the cables are what saves the day.",
            expert="B recabled and booted: 20 cable moves against 0."), a=_FINE_A, b=_FINE_B, moved=(moves(off_a), moves(off_b))),
        _step("Now the arm is in the way", "a year later", dict(
            novice="A power supply fails in each server, the outer one, reached from behind. At server B somebody walks to the back, pulls one cord and changes it. At server A the arm hangs right in front of it. A tray, "
                   "both halves of the arm and a bracket have to come off before a hand gets there. Both servers go on running on their other supply.",
            standard="The outer power supply has failed in both, and it comes out at the back. At B that is one cord and one handle. At A the arm was fitted on the right, in front of that supply. The tray, both halves of "
                     "the arm and a bracket come off first: four pieces. Dell's paper recommends the side away from the supplies.",
            expert="Rear FRU: outer PSU. B: 1 cord. A, right-mounted: tray, both housings, inner bracket off first. Mount opposite the PSUs."),
              a=(CABLES - one_a, f"1 cord, {PIECES_RIGHT} pieces off", "rack", "running", "good", "failed"), b=(CABLES - one_b, "1 cord is off", "rack", "running", "good", "failed"), moved=(moves(one_a), moves(one_b)),
              off_pieces=pieces("right", "supply"), hold=4),
    ])


_JOBS = {"fan-running": "the fan", "fan-off": "the fan", "supply": "the outer power supply", "drive": "the drive"}


def _answer(side: str, rails: str, job: str):
    """Both servers of the story while the part is being changed: A with its arm, B without."""
    off_a, off_b = cables_off(side, job), cables_off(rails, job)
    page, part, n = book(CABLES - off_a, CABLES - off_b), _JOBS[job], pieces(side, job)
    if job == "drive":
        return page, "A drive comes out at the front, so no cable is touched and the arm makes no difference.", "good"
    if job == "supply":
        return page, (f"One cord comes off at each server, and both run on. At A {n} {'piece' if n == 1 else 'pieces'} of the arm {'has' if n == 1 else 'have'} to be out of the way first, "
                      f"and at B nothing is."), "warn" if n > 1 else "on"
    at_a = f"A comes out running with all {CABLES} cables on" if not off_a else f"A is switched off, and only its {off_a} power cords come off"
    at_b = ("B doesn't slide on fixed rails, so it is switched off, freed of all its cables and lifted out" if rails == "fixed"
            else f"B stops and all {off_b} cables come off, which makes {moves(off_b)} moves of the hand for {part}")
    return page, f"{at_a}. {at_b}.", "on" if off_a else "good"


WHAT_IF = what_if(
    "Two servers, another repair",
    L(novice="Choose the side on which the arm of server A hangs, the rails under server B, and what has to be changed in both. Look for a job at which the arm helps a great deal, and for one at which you would rather not have it.",
      standard="Server A has the arm and server B hasn't, with ten cables each. Choose the arm's side, B's rails and the job. The arm wins whenever the lid has to come off. It loses when the job is at the back.",
      expert="Cables off and downtime by CMA side, rail type and FRU location."),
    [("arm", "The arm at server A", [("on the left", "left"), ("on the right", "right")], 1),
     ("rails", "The rails under server B", [("sliding rails", "none"), ("fixed rails", "fixed")], 0),
     ("job", "What is changed in both", [("a fan, while it runs if it can", "fan-running"), ("a fan, switched off first", "fan-off"), ("the outer power supply", "supply"), ("a drive at the front", "drive")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The arm, and the cables of server A",
    second="The cables of server B",
    good="Running, or nothing in the way",
    warn="Failed, off, or a cable unplugged",
    off="Nothing there, or no power",
    ledger={"Plugged in at server A, with the arm": "on", "Plugged in at server B, without": "second", "Unplugged": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert ARM_DEPTH == 129
