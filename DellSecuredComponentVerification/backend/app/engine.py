"""A list closed at the factory, held against what is in the server now.

The ledger counts the parts on the list. It has 33 lines on every step, because
the list never changes. Only the machine does.
"""

from __future__ import annotations

from typing import Iterable

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import LISTED, PARTS
from .leveling import L

ACT_PHASE = "compare"
ACT_TITLE = "One list, and the server at three moments"
INTRO = L(
    novice="A new server travels for weeks before it reaches you. Someone could open the crate on the way and swap a part, and you would never see it. So Dell writes down every "
           "part at the factory, signs the list and puts it in the server. When it arrives, you compare. Watch what the same list says a year later.",
    standard="Dell records the identity of every part while a server is built, signs the list and stores it in the machine. On arrival a small program compares it with what is "
             "there. It settles the journey. It says nothing useful about what was changed on purpose afterwards.",
    expert="Factory-signed component inventory in iDRAC, validated on receipt. No reissue after part replacement.")

#: Places on the list, counted from 0: one module, and the three parts replaced under warranty.
CHANGED_ON_THE_ROAD = (15,)
REPAIRED = (2, 5, 18)


def compare(changed: Iterable[int], traded: int = 0, mind_order: bool = False) -> tuple[int, int]:
    """Parts that match and parts that don't. ``traded`` modules sit in each other's places."""
    bad = len(set(changed)) + (traded if mind_order else 0)
    return LISTED - bad, bad


def book(match: int, mismatch: int):
    return ledger("The parts on the list", "parts", [("Match the list", match), ("Do not match", mismatch), ("Not compared", LISTED - match - mismatch)], "Lines on the signed list",
                  "illustrative")


def _runs(tones: list[str]) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for t in tones:
        if out and out[-1][0] == t:
            out[-1] = (t, out[-1][1] + 1)
        else:
            out.append((t, 1))
    return out


def part_looks(tones: list[str]) -> list:
    """The server's own drawings, coloured from one tone per line of the list."""
    looks, at = [], 0
    for region, count in PARTS.items():
        mine = tones[at:at + count]
        at += count
        looks.append(look(region, tone="warn" if "warn" in mine else mine[0], cells=_runs(mine)))
    return looks


def _tones(ok: str, changed: Iterable[int] = ()) -> list[str]:
    bad = set(changed)
    return ["warn" if i in bad else ok for i in range(LISTED)]


_SIGNED = look("signed-list", "33 lines, signed", tone="on", cells=[("on", LISTED)])
_WHERE = ("factory", "road", "rack")


def _place(at: str) -> list:
    return [look(p, tone="on" if p == at else "off") for p in _WHERE]


def _checked(changed: Iterable[int], log: str = "") -> tuple[list, list, tuple[int, int]]:
    """Looks, lines and counts of a step on which the program has been run."""
    match, bad = compare(changed)
    looks = [_SIGNED, look("today-list", "33 found" if not bad else f"{bad} {'is' if bad == 1 else 'are'} different", tone="good" if not bad else "warn", cells=_runs(_tones("good", changed))),
             look("check", "all 33 match" if not bad else f"{bad} {'differs' if bad == 1 else 'differ'}", tone="good" if not bad else "warn"),
             look("log", log or "empty", tone="second" if log else "off"), *part_looks(_tones("good", changed)), *_place("rack")]
    lines = [line("server", "today-list", tone="second", weight=0.5), line("today-list", "check", tone="good" if not bad else "warn", weight=0.4),
             line("signed-list", "check", tone="on", weight=0.4)]
    return looks, lines, (match, bad)


def _run(label: str, when: str, changed: Iterable[int], prose: dict[str, str], *, log: str = "", hold: int = 3, extra: Iterable = ()) -> dict:
    looks, lines, (match, bad) = _checked(changed, log)
    return step(L, ACT_PHASE, label, prose, when=when, lit=["server", "signed-list", "today-list", "check", *(["log"] if log else [])], looks=looks, lines=[*lines, *extra], hold=hold,
                book=book(match, bad), readouts=[readout("parts that match", f"{match} of {LISTED}"), readout("mismatches", str(bad))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "33 parts that could be swapped", dict(
            novice="This is a server, seen as its parts: eight drives, sixteen memory modules, two processors, two cards, two power supplies and three things on the main board. Every one "
                   "of them has its own serial number, like the number on a bank note.",
            standard="One server and its 33 listed parts: 8 drives, 16 memory modules, 2 processors, 2 cards, 2 supplies, and the mainboard, iDRAC and TPM. Each carries an identity of "
                     "its own that a program can read.",
            expert="33 FRUs with readable IDs: 8 drives, 16 DIMMs, 2 CPUs, 2 NICs, 2 PSUs, board, iDRAC, TPM."),
             when="on the assembly line", lit=["server", *PARTS, "factory"], looks=[*part_looks(["second"] * LISTED), *_place("factory")]),
        step(L, SETUP, "Three weeks out of sight", dict(
            novice="After the factory it goes by truck, waits in a warehouse, and goes on another truck. Many people can get at the crate. A memory module takes a minute to swap, and "
                   "afterwards the server looks and works just as before.",
            standard="Between the factory and your rack are trucks and warehouses. A drive or a memory module can be swapped in minutes and leaves no trace that you could see.",
            expert="Transit exposure: interdiction or gray-market swap, no visible trace."),
             when="on the way", lit=list(_WHERE), looks=[look("road", "3 weeks", tone="warn")],
             lines=[line("factory", "road", tone="second", weight=0.5), line("road", "rack", tone="second", weight=0.5)]),
        step(L, ACT_PHASE, "Listed and signed at the factory", dict(
            novice="Before the crate is closed, a machine reads the number of every part and writes the list. Dell signs it, in a way nobody else can imitate, and puts it inside the "
                   "server. Right now list and server agree, of course. From here on not a line of it will change.",
            standard="Each part's identity goes into a certificate that Dell signs. It is stored in the server's own management chip, the iDRAC. At this moment all 33 lines are "
                     "true, and the list is closed.",
            expert="Platform certificate over the inventory, signed by Dell's CA, stored in iDRAC. Immutable from here."),
             when="the last hour in the factory", lit=["server", "signed-list", "factory"], book=book(LISTED, 0),
             looks=[_SIGNED, look("check", "not needed yet", tone="off"), look("today-list", "not read yet", tone="off"), look("log", "empty", tone="off"),
                    *part_looks(["on"] * LISTED), *_place("factory")],
             lines=[line("server", "signed-list", tone="on", weight=0.5)],
             readouts=[readout("parts that match", f"{LISTED} of {LISTED}"), readout("mismatches", "0")]),
        step(L, ACT_PHASE, "In your loading bay, and nobody knows", dict(
            novice="The crate is here. The tape looks fine. It may be exactly the server that left the factory, or it may not. You can't tell by looking, and so all 33 lines are open "
                   "questions.",
            standard="The server has arrived. It would start and run either way. Until someone compares, nothing is known about any of the 33 parts.",
            expert="Received, unverified: 33 unknown."),
             when="three weeks later", lit=["server", "signed-list", "check", "rack"], book=book(0, 0),
             looks=[_SIGNED, look("check", "not run yet", tone="off"), look("today-list", "not read yet", tone="off"), look("log", "empty", tone="off"),
                    *part_looks(["off"] * LISTED), *_place("rack")],
             readouts=[readout("parts that match", f"0 of {LISTED}"), readout("mismatches", "0")]),
        _run("The check is run", "the same morning", (), dict(
            novice="You start Dell's small program. It checks the signature, reads the number of every part that is in the server now, and lays the two lists side by side. All 33 agree. "
                   "Whatever happened on those trucks, nobody touched the parts.",
            standard="The program checks Dell's signature, reads the parts that are present and compares. All 33 match. The journey is settled, and that is worth a "
                     "great deal.",
            expert="Signature, root of trust and inventory all validate: 33 of 33."), hold=4),
        _run("Another story: one module was swapped", "the same morning, another crate", CHANGED_ON_THE_ROAD, dict(
            novice="Here someone did open the crate. One memory module isn't the one Dell put in. The server would have run with it for years. The program names the line that doesn't "
                   "match, and the crate goes back before it is ever connected.",
            standard="One memory module was exchanged on the road. The server starts normally, and only the comparison shows it: 32 match, one does not, and the report says which.",
            expert="Transit swap caught: 32 match, 1 DIMM mismatch."), hold=4),
        _run("A year on, after three repairs", "a year later", REPAIRED, dict(
            novice="Back to the first crate, the honest one. In its first year two drives and a memory module failed, and Dell's own technician put in new ones. Run the check again and it "
                   "reports three mismatches. That is right, because the list was closed at the factory. A thief would have left the same report.",
            standard="In the good server two drives and a module have been replaced under warranty, by Dell. The same check now shows 30 matches and three mismatches. The list knows "
                     "nothing of repairs, and the report does not say who changed a part or why.",
            expert="Post-RMA: 30 match, 3 mismatch. No reissue, no attribution."), hold=5),
        _run("Read it beside a repair log", "ten minutes later", REPAIRED, dict(
            novice="The report hasn't changed, but now there is a notebook next to it. It has three entries, with dates and serial numbers, and each explains one orange line. If there were a "
                   "fourth line without an entry, you would know what to look at. The catch is that a person has to write down every repair, for years.",
            standard="The three mismatches stay. A log of repairs with serial numbers accounts for each of them, and a fourth without an entry would stand out. Dell's check does not "
                     "keep this log. Someone on your side has to, for as long as the server runs.",
            expert="Reconcile mismatches against your own CMDB. Owner's job, not SCV's."),
             log="3 entries", extra=[line("log", "check", tone="second", weight=0.4)], hold=4),
    ])


_WHO = {"road": "a stranger on the road", "dell": "Dell's own technician", "shop": "the shop that sold it to you"}
_TRADE = {"none": (0, False), "ignored": (2, False), "minded": (2, True)}


def _answer(changed: int, who: str, trade: str):
    traded, mind = _TRADE[trade]
    match, bad = compare(range(changed), traded, mind)
    if not bad:
        said = "Two modules sit in each other's places, and the program was not asked to mind. It reports a match." if traded else f"All {LISTED} match. Nothing on the list was changed."
        return book(match, bad), said, "good"
    said = f"The report shows {bad} {'mismatch' if bad == 1 else 'mismatches'}. "
    if changed:
        said += f"It would look the same whoever changed the {'part' if changed == 1 else 'parts'}. Here it was {_WHO[who]}, and only your own notes can say so."
    else:
        said += "Nothing was replaced. Two modules traded places, and the program was told to mind the order."
    return book(match, bad), said, "warn"


WHAT_IF = what_if(
    "Change parts and run the check",
    L(novice="Choose how many parts are changed and who does it. Then see whether the report can tell the difference. You can also let two memory modules trade places.",
      standard="Choose how many parts are changed, by whom, and whether two modules trade places. The numbers depend on how many, and never on who.",
      expert="Changed FRUs, actor, --enforceorder. Actor never affects the counts."),
    [("changed", "Parts changed", [(str(n), n) for n in (0, 1, 2, 3, 5, 8)], 1),
     ("who", "Changed by", [("a stranger on the road", "road"), ("Dell's technician", "dell"), ("your reseller", "shop")], 0),
     ("trade", "Two memory modules", [("in their places", "none"), ("traded, order ignored", "ignored"), ("traded, order minded", "minded")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The signed list, and where the server is",
    second="Parts as shipped, and your repair log",
    good="Matches the list",
    warn="Does not match the list",
    ledger={"Match the list": "good", "Do not match": "warn", "Not compared": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
