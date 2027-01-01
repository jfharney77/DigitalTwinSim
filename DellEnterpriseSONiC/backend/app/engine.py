"""Ten parts of a switch's software: which are away, and do the packets go on?

A restart can take another part along. The packets stop only when one of the
parts that write the chip's table is among those that restart. A route that
changes while the part for routes is away stays wrong in the chip.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FAST_GAP_S, NEIGHBOURS, PARTS, PLACES, TAKES_ALONG, WRITES_THE_CHIP
from .leveling import L

ACT_PHASE = "parts"
ACT_TITLE = "Restart one part, and watch the packets"
INTRO = L(
    novice="A network switch passes parcels of data, called packets, from cable to cable. A chip does that alone, from a table. Beside it runs software that keeps the table right. In older switches this software was one piece, and to mend anything the whole switch had to stop. Here "
           "it is made of ten separate parts. Watch what happens to the packets as one part after another is restarted.",
    standard="SONiC is switch software made of separate containers around a small database. A part can be restarted while the chip goes on forwarding from its table. Three of the ten parts are different, because the chip's table depends on them.",
    expert="SONiC containers around Redis. Restart impact by container: none for seven, ASIC reprogramming for database, syncd and swss.")


class Effect(NamedTuple):
    away: tuple[str, ...]   # parts that restart
    packets: bool           # the chip goes on forwarding
    wrong: int              # places the chip still sends to although they are gone


def restart(*chosen: str, neighbour_leaves: bool = False) -> Effect:
    """What a restart of ``chosen`` does. ``neighbour_leaves``: one neighbour goes away in the same minute."""
    away = tuple(p for p in PARTS if p in chosen or any(p in TAKES_ALONG.get(c, ()) for c in chosen))
    packets = not any(p in WRITES_THE_CHIP for p in away)
    wrong = PLACES // NEIGHBOURS if neighbour_leaves and "bgp" in away and packets else 0
    return Effect(away, packets, wrong)


def everything() -> Effect:
    """The whole switch starts again."""
    return restart(*PARTS)


def book(away: int):
    return ledger("The parts of the software", "parts", [("Running", len(PARTS) - away), ("Restarting", away)], "Parts in Dell's edition", "arithmetic")


def _step(label: str, when: str, e: Effect, prose: dict[str, str], hold: int = 3, whole: bool = False) -> dict:
    talk = tuple(p for p in PARTS if p != "database")
    looks = [look(p, "restarting", tone="off") for p in e.away]
    looks += [look(p, "running", tone="second") for p in talk if p not in e.away]
    if "database" not in e.away:
        looks.append(look("database", "running", tone="second"))
    good = PLACES - e.wrong
    if e.packets:
        looks += [look("table", f"{e.wrong} of {PLACES} are out of date" if e.wrong else f"{PLACES} places known", tone="warn" if e.wrong else "good", cells=[("good", good), ("warn", e.wrong)]),
                  look("packets-in", "arriving", tone="on"), look("packets-out", f"{e.wrong} of {PLACES} lost" if e.wrong else "all sent on", tone="warn" if e.wrong else "on")]
        lines = [line("packets-in", "table", tone="on", weight=0.7), line("table", "packets-out", tone="on", weight=0.7 * good / PLACES)]
    else:
        looks += [look("table", "empty, starting" if whole else "written anew", tone="warn", cells=[("off", PLACES)]), look("packets-in", "dropped", tone="warn"), look("packets-out", "nothing", tone="warn")]
        lines = [line("packets-in", "table", tone="warn", weight=0.3, moving=False)]
    lines += [line(p, "database", tone="second", weight=0.2) for p in talk if p not in e.away and "database" not in e.away]
    packets = f"no, for {FAST_GAP_S[0]} to {FAST_GAP_S[1]} seconds" if whole else "yes" if e.packets and not e.wrong else f"yes, {e.wrong} places in {PLACES} lost" if e.packets else "no"
    return step(L, ACT_PHASE, label, prose, when=when, lit=["table", "packets-in", "packets-out", "database", *(p for p in e.away if p != "database"), *(p for p in talk if p not in e.away)],
                looks=looks, lines=lines, book=book(len(e.away)), hold=hold, readouts=[readout("packets go through", packets), readout("parts away", ", ".join(e.away) if 0 < len(e.away) < 4 else "all" if e.away else "none")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A chip that needs nobody", dict(
            novice="The strip at the bottom is the part of the switch that works. Packets come in at the left. The chip looks in its table for the place they want to go to, and sends them out at the right. It does this billions of times a second and asks nobody.",
            standard="The lower strip is the hardware. The chip looks up each packet's destination in its own table and sends it on. No software is involved for a single packet.",
            expert="Data plane: ASIC forwards from its own FIB, no CPU per packet."),
             when="any second", lit=["hardware", "table", "packets-in", "packets-out"], lines=[line("packets-in", "table", weight=0.7), line("table", "packets-out", weight=0.7)],
             looks=[look("table", f"{PLACES} places known", tone="good", cells=[("good", PLACES)]), look("packets-in", "arriving"), look("packets-out", "all sent on")]),
        step(L, SETUP, "How a place gets into the table", dict(
            novice="Above it is the software, ten parts in separate rooms. They don't speak to each other. The part for routes hears from a neighbour that a new place exists and writes it into the database. The part that gives the chip its orders reads it there. A third part, the only one with stairs to "
                   "the floor below, writes it into the chip.",
            standard="The software is ten parts that exchange everything through a database. A new route goes from bgp into the database, from there to swss and to syncd, and syncd alone writes it into the chip.",
            expert="bgp to APPL_DB, swss (orchagent) to ASIC_DB, syncd through SAI to the ASIC."),
             when="when something changes", lit=["software", "bgp", "database", "swss", "syncd", "table"],
             lines=[line("bgp", "database", tone="second"), line("database", "swss", tone="second"), line("database", "syncd", tone="second"), line("syncd", "table", tone="second")],
             looks=[look("bgp", "hears of it", tone="second"), look("database", "keeps it for everybody", tone="second"), look("swss", "gives the order", tone="second"), look("syncd", "carries it out", tone="second"),
                    look("table", "one more place", tone="second", cells=[("good", PLACES - 1), ("second", 1)])]),
        _step("A normal day", "Tuesday, 11:50", restart(), dict(
            novice="All ten parts are running and writing into the database what they know. Below, the packets go through.",
            standard="Ten parts running, 40 places in the chip's table, all packets sent on.",
            expert="10 of 10 up, FIB in sync.")),
        _step("The part for fans and heat hangs", "12:00", restart("pmon"), dict(
            novice="The part that reads the fans and the temperature has got stuck. It is stopped and started again, like a program on a computer. For a short while nobody watches the fans. The packets notice nothing.",
            standard="Pmon, which reads fans and sensors, hangs and is restarted. Nine parts run on, and the traffic is not touched.",
            expert="pmon restarted: monitoring gap only, no data-plane impact.")),
        _step("The part for routes is replaced", "12:10", restart("bgp"), dict(
            novice="Now a part that seems more important. The one that learns the routes has a fault, and a corrected version takes its place. While it is away nobody learns anything new. But the chip still has its table, and all forty places are in it. The packets go on as before, on a Tuesday at noon.",
            standard="Bgp learns the routes. It is stopped and replaced by a corrected version. The chip keeps the 40 places it knows and goes on forwarding. The neighbours keep sending, because they have agreed to wait for such a restart.",
            expert="bgp container swapped. FIB stays in the ASIC, graceful restart holds the peers, forwarding continues."), hold=5),
        _step("In that minute, a neighbour goes away", "12:11", restart("bgp", neighbour_leaves=True), dict(
            novice="While the part for routes is away, one of the four neighbouring switches goes dark. Ten of the forty places lay behind it. Nobody tells the chip. It follows its old map and sends their packets to a neighbour that is gone. As soon as the part is back, it corrects the table.",
            standard="With bgp away, one of four neighbours fails. Its ten places stay in the chip's table, because nobody takes them out, and packets for them are lost until bgp is back. An old map is good for as long as nothing changes.",
            expert="Peer loss during the restart: 10 of 40 prefixes blackholed until bgp reconverges.")),
        _step("The part that gives the chip its orders", "Wednesday, 02:00", restart("swss"), dict(
            novice="This part is different. When it restarts, the part with the stairs to the chip restarts too, and that one empties the table and writes it anew. For that time the chip doesn't know a single place, and all packets stop. Eight parts are running, and that is no help.",
            standard="Restarting swss takes syncd with it, and syncd sets the chip up anew. The table is empty for a while and no packet gets through, although eight of ten parts are running. The same goes for the database.",
            expert="swss restart pulls syncd: ASIC re-init, full traffic loss. Same class: syncd, database.")),
        _step("The whole switch, the fast way", "Wednesday, 02:20", everything(), dict(
            novice="Everything starts again at once, as it used to be for every small repair. Even the fast way of doing it leaves the cables silent for 25 to 30 seconds. That is why it is done at night.",
            standard="A restart of the whole switch, the fast way: ten parts away, and no traffic for about 25 to 30 seconds. The slow way takes minutes. A third way, called warm, keeps the chip's table and the traffic, if the new version allows it.",
            expert="fast-reboot: 25 to 30 s of data-plane loss. Cold: minutes. Warm: none, if the image pair is supported."), hold=4, whole=True),
    ])


_CHOICES = [("Fans and heat (pmon)", "pmon"), ("Reports (snmp)", "snmp"), ("Who is next door (lldp)", "lldp"), ("Routes (bgp)", "bgp"), ("Bundled cables (teamd)", "teamd"), ("Orders for the chip (swss)", "swss"),
            ("Hand on the chip (syncd)", "syncd"), ("Database", "database"), ("The whole switch, fast", "all")]


def _answer(part: str, agreed: bool, leaves: bool):
    e = everything() if part == "all" else restart(part, neighbour_leaves=leaves)
    n = len(e.away)
    if part == "all":
        said, tone = f"The packets stop for {FAST_GAP_S[0]} to {FAST_GAP_S[1]} seconds while all {n} parts start again.", "off"
    elif not e.packets:
        said, tone = "The packets stop, because the chip's table is written anew.", "off"
    elif part == "bgp":
        said = "The chip goes on" + (f", but packets for {e.wrong} of {PLACES} places are lost until the part is back." if e.wrong else " from its table.")
        said += "" if agreed else " The neighbours have not agreed to wait, so they stop using this switch for a while."
        tone = "good" if agreed and not e.wrong else "warn"
    else:
        said = "The packets go on." + (" The part for routes is running and takes the lost neighbour out of the table." if leaves else "")
        if part == "teamd":
            said += " A neighbour may take a bundle of cables apart if this lasts too long."
        tone = "good"
    return book(n), said, tone


WHAT_IF = what_if(
    "Restart a part yourself",
    L(novice="Choose what to restart, whether the neighbouring switches have agreed to wait, and whether one of them goes away in the same minute. Look for the parts that stop the packets, and for the one part whose restart is safe only while nothing changes.",
      standard="Choose the part, the agreement with the neighbours and what happens meanwhile. The number of parts away says little about the packets. The two parts not listed, dhcp-relay and the management framework, behave like snmp.",
      expert="Restart impact by container, graceful restart on or off, peer loss during the gap."),
    [("part", "What restarts", _CHOICES, 3), ("agreed", "The neighbours", [("Have agreed to wait", True), ("Have not", False)], 0), ("leaves", "In that minute", [("Nothing changes", False), ("A neighbour goes away", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Packets on their way",
    second="A part of the software that is running",
    good="Places the chip knows, still right",
    warn="Out of date, dropped or lost",
    off="Restarting, or an empty place in the table",
    ledger={"Running": "second", "Restarting": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
