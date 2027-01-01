"""A switch cut open into two floors: ten rooms of software above, the chip below.

The database is the hall in the middle; every room has a door to it and to no
other room. Only syncd has stairs to the floor below.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, PLACES
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("software", "floor", "The software: ten separate parts", (2, 2, 96, 34), dict(
        novice="The programs that look after the switch. Each runs in a room of its own, called a container, and can be stopped without the others.",
        standard="The software on the switch's small computer: ten containers on Debian Linux. Each can be stopped, replaced and started by itself.",
        expert="Control plane: ten Docker containers on Debian.")),
    _r("dhcp-relay", "part", "Address requests", (4, 5.2, 16, 8), dict(
        novice="Passes on the question of a new computer for an address, to a server that can answer it. On the switch it is called dhcp-relay.",
        standard="Dhcp-relay: hands requests for addresses to a server in another part of the network.",
        expert="dhcp-relay."), parent="software"),
    _r("pmon", "part", "Fans and heat", (23, 5.2, 16, 8), dict(
        novice="Reads the thermometers and the speed of the fans, and gives an alarm when something is wrong. On the switch it is called pmon.",
        standard="Pmon: reads sensors, fans and supplies, and raises alarms.",
        expert="pmon: platform monitoring."), parent="software"),
    _r("snmp", "part", "Reports", (42, 5.2, 16, 8), dict(
        novice="Answers the questions of the programs with which a company watches all its machines. On the switch it is called snmp.",
        standard="Snmp: answers the monitoring systems that ask the switch for its figures.",
        expert="snmp: agent and AgentX subagent."), parent="software"),
    _r("lldp", "part", "Who is next door", (61, 5.2, 16, 8), dict(
        novice="Tells the machine at the other end of each cable who this is, and hears who that is. On the switch it is called lldp.",
        standard="Lldp: exchanges names with the machine at the other end of each cable.",
        expert="lldp: neighbour discovery."), parent="software"),
    _r("mgmt-framework", "part", "Commands", (80, 5.2, 16, 8), dict(
        novice="Takes the commands of the people who run the switch. It belongs to Dell's edition and comes on top of the nine that everybody has.",
        standard="The management framework of Dell's edition: command line and programming interfaces, in a tenth container.",
        expert="sonic-mgmt-framework: CLI, REST, gNMI."), parent="software"),
    _r("database", "database", "Database", (4, 17.2, 92, 5.5), dict(
        novice="The one place where all the parts write down what they know, and where they read what others know. If it stops, everybody has lost their memory.",
        standard="A Redis database in the switch's memory. All parts exchange what they know here and nowhere else. Restarting it has the chip's table written anew.",
        expert="Redis: CONFIG_DB, APPL_DB, STATE_DB, ASIC_DB, COUNTERS_DB."), parent="software"),
    _r("bgp", "part", "Routes", (4, 26.7, 20, 8), dict(
        novice="Talks to the neighbouring switches and learns which places can be reached through whom. On the switch it is called bgp.",
        standard="Bgp: learns routes from the neighbouring switches and writes them into the database.",
        expert="bgp: FRR."), parent="software"),
    _r("teamd", "part", "Bundled cables", (28, 26.7, 20, 8), dict(
        novice="Makes several cables to the same neighbour work as one thick cable. On the switch it is called teamd.",
        standard="Teamd: keeps bundles of cables together that act as one link.",
        expert="teamd: LAG and LACP."), parent="software"),
    _r("syncd", "core", "Hand on the chip", (52, 26.7, 20, 8), dict(
        novice="The only part that touches the chip. It carries out the orders it finds in the database. When it starts, it clears the chip and sets it up from the beginning. On the switch it is called syncd.",
        standard="Syncd: the only part that writes into the chip. When it starts, it sets the chip up anew.",
        expert="syncd: ASIC_DB to SAI and SDK. Start means ASIC init."), parent="software"),
    _r("swss", "core", "Orders for the chip", (76, 26.7, 20, 8), dict(
        novice="Reads what the others have learned and turns it into orders for the chip. If it restarts, the hand on the chip restarts as well. On the switch it is called swss.",
        standard="Swss: turns what the others know into orders for the chip. Restarting it restarts syncd too.",
        expert="swss: orchagent and friends. Restart pulls syncd."), parent="software"),
    _r("hardware", "floor", "The hardware", (2, 40, 96, 17), dict(
        novice="The part of the switch that carries the traffic. It goes on working for as long as nobody touches the table in the chip.",
        standard="The hardware: ports and the switch chip. It needs the software only when something changes.",
        expert="Data plane.")),
    _r("packets-in", "traffic", "Packets in", (4, 43.5, 16, 12), dict(
        novice="Parcels of data that come in on one of the cables. Each one carries the name of the place it wants to go to.",
        standard="Packets that arrive on any port, each with its destination.",
        expert="Ingress."), parent="hardware"),
    _r("table", "chip", "The chip and its table", (28, 43.5, 44, 12), dict(
        novice=f"The chip that sends every packet on its way. One square is one place that it knows, {PLACES} in this story. Green ones are right, orange ones are out of date, black ones have been wiped.",
        standard=f"The switch chip with its own table of destinations, {PLACES} squares for {PLACES} known places. Green is right, orange is out of date, black is erased.",
        expert=f"ASIC FIB, {PLACES} prefixes. Green valid, orange stale, black flushed."), parent="hardware", grid=[20, 2]),
    _r("packets-out", "traffic", "Packets out", (80, 43.5, 16, 12), dict(
        novice="The same parcels, on the cable that brings them nearer to their place.",
        standard="Packets on their way out, towards one of four neighbouring switches.",
        expert="Egress to four peers."), parent="hardware"),
]

ANATOMY = IdeaAnatomy(
    id="enterprise-sonic", name="Enterprise SONiC Distribution by Dell", tagline="Switch software made of ten parts that can be restarted one by one",
    height=59, left_caption="Packets come in below", right_caption="Packets go out below",
    kind_labels={"floor": "the two floors", "part": "parts that can go alone", "database": "the database", "core": "parts the chip depends on", "traffic": "packets", "chip": "chip and table"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A network switch has a chip that sends packets of data on their way, and software that tells the chip where every place is. For a long time that software was one block. To mend a small fault in it, the whole switch had to start again, and the network behind it stood still. SONiC is made of separate parts. "
               "They all write into one small database and read from it. One part can be stopped and replaced while the chip works on from its table. Three parts are different, because the table depends on them.",
        plain="Software for a network switch, made of ten separate parts around a database. Most parts can be restarted while the traffic runs on. Three can't, because the chip's table is written anew when they start.",
        standard="Enterprise SONiC Distribution by Dell runs on PowerSwitch hardware. It consists of ten containers that exchange everything through a Redis database. The switch chip forwards from its own table, so seven of the ten can be restarted or replaced under traffic. Restarting database, syncd or swss writes the "
                 "table anew and stops the packets. While the part for routes is away, the chip follows an old map.",
        technical="Containerised control plane around Redis on Debian. Restarting bgp, teamd, lldp, snmp, pmon, dhcp-relay or the management framework leaves the ASIC FIB in place. database, syncd and swss (which pulls syncd) trigger reprogramming. Stale FIB during a bgp restart is the residual risk.",
        expert="Per-container restarts under a live FIB; database, syncd and swss excepted. Mind stale routes and graceful restart."),
    stats=[Stat(label="Parts", value="10 containers"), Stat(label="Can go alone", value="7 of them"), Stat(label="Whole switch, fast", value="25 to 30 seconds without traffic"), Stat(label="Whole switch, warm", value="traffic goes on, if the version allows"),
           Stat(label="Built on", value="Debian Linux, Redis"), Stat(label="Runs on", value="PowerSwitch Z, S, N and E series")],
)
