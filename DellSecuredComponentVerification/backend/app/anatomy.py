"""A server as its 33 listed parts, the list from the factory, and the list read today.

The lines of both lists run in the order the parts are drawn: drives, memory,
processors, cards, supplies, board. Yellow is what Dell wrote down, green agrees
with it, orange does not.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, PARTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("factory", "facility", "The factory", (2, 2, 13, 15), dict(
        novice="Where Dell puts the server together. The list is written and signed here, once.", standard="Where the server is built, and the only place where the list is written.",
        expert="Build site and point of certificate issue.")),
    _r("road", "logistics", "The road", (2, 21.5, 13, 15), dict(
        novice="Trucks and warehouses between the factory and you. Nobody you know is watching the crate here.",
        standard="Trucks, depots and warehouses. This is the stretch the check was made for.", expert="Transit. The threat model.")),
    _r("rack", "rack", "Your rack", (2, 41, 13, 15), dict(
        novice="Where the server ends up, and where it will be repaired from time to time over the years.", standard="The server's home, for years, repairs included.",
        expert="Point of receipt, then service life.")),
    _r("server", "server", "The server and its 33 listed parts", (19, 2, 40, 54), dict(
        novice="One server, drawn as its parts. The list knows the number of each of them.", standard="The server in this story. Every small square is a part with an identity on the "
        "list.", expert="Example build, 33 inventoried FRUs.")),
    _r("drives", "drive", "8 drives", (20.5, 5.8, 37, 9.4), dict(
        novice="Where the data is kept. They slide in from the front, which makes them the easiest part to swap.",
        standard="Eight drives. They slide out at the front, so they are the easiest thing to exchange, for a thief and for a technician.", expert="8 hot-swap drives."),
       grid=[PARTS["drives"], 1], parent="server"),
    _r("memory", "memory", "16 memory modules", (20.5, 17.7, 37, 10.4), dict(
        novice="Small boards that hold what the server is working on. Lift the lid and each comes out in seconds.",
        standard="Sixteen memory modules under the lid. If two of them only trade places, the check mentions it when it is told to mind the order.", expert="16 DIMMs, slot order optional."),
       grid=[PARTS["memory"], 1], parent="server"),
    _r("processors", "cpu", "2 processors", (20.5, 30.6, 16, 10.4), dict(
        novice="The two chips that do the computing, under large metal coolers.", standard="Two processors, each with an identity that can be read.", expert="2 CPUs."),
       grid=[PARTS["processors"], 1], parent="server"),
    _r("cards", "network", "2 network cards", (39, 30.6, 18.5, 10.4), dict(
        novice="The cards the network cables plug into. All that the server says and hears passes through them.",
        standard="Two network cards. A changed one could listen to all of the server's traffic.", expert="2 NICs."), grid=[PARTS["cards"], 1], parent="server"),
    _r("supplies", "power", "2 power supplies", (20.5, 43.5, 16, 10.4), dict(
        novice="They turn mains power into what the server needs. They have serial numbers too.", standard="Two power supplies, listed like everything else.", expert="2 PSUs."),
       grid=[PARTS["supplies"], 1], parent="server"),
    _r("board", "board", "Board, iDRAC, TPM", (39, 43.5, 18.5, 10.4), dict(
        novice="The main board and two chips on it. The first, called iDRAC, looks after the server and keeps the signed list. The second, the TPM, proves which machine this is.",
        standard="The mainboard, the iDRAC, which stores the signed list, and the TPM, which ties the list to this machine and has to be switched on.",
        expert="Planar, iDRAC (certificate store), TPM 2.0."), grid=[PARTS["board"], 1], parent="server"),
    _r("signed-list", "certificate", "The signed list from the factory", (63, 2, 35, 20), dict(
        novice="What Dell wrote down, one line to a part. It is signed, so nobody can change a line without being noticed. Not even Dell changes it later.",
        standard="Dell's certificate, one line to a part. It is kept inside the server and drawn beside it here. It never changes after the factory.",
        expert="Signed platform certificate. Never reissued."), grid=[3, 11]),
    _r("check", "verifier", "The comparison", (63, 26, 20, 8), dict(
        novice="A small program from Dell that lays the two lists side by side and says which lines differ. It can't say why.",
        standard="Dell's program. It checks the signature and then compares line by line. It names the parts that differ, and nothing about who or why.",
        expert="SCV app: signature, root of trust, key possession, inventory diff.")),
    _r("log", "record", "Your repair log", (87, 26, 11, 8), dict(
        novice="Your own notes on what was repaired, when, and the number of the new part. It isn't part of Dell's product, and it's drawn here because the report is hard to read without it.",
        standard="Your record of planned changes. Drawn here, and not part of the product.", expert="Your CMDB. Outside SCV.")),
    _r("today-list", "inventory", "The parts found in the server now", (63, 38, 35, 18), dict(
        novice="What the program finds when it looks in the server today. A green line agrees with the list above it. An orange one doesn't.",
        standard="The list the program reads from the machine now. Green lines agree with the signed list, orange ones do not.", expert="Live inventory, diffed."), grid=[3, 11]),
]

ANATOMY = IdeaAnatomy(
    id="scv", name="Secured Component Verification", tagline="Proof that the server that arrived is the one that was built",
    height=58, left_caption="From the factory to you", right_caption="Two lists of the same server",
    kind_labels={"facility": "factory", "logistics": "transport", "rack": "your rack", "server": "the server", "drive": "drives", "memory": "memory", "cpu": "processors",
                 "network": "network cards", "power": "power supplies", "board": "board and its chips", "certificate": "the signed list", "verifier": "Dell's program",
                 "record": "your notes, not a part", "inventory": "what is there now"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A server spends weeks on trucks and in warehouses before you get it. Someone could swap a part on the way. So Dell writes down the number of every part when the "
               "server is built, signs the list and puts it in the machine. You run a small program when the crate arrives, and it tells you whether everything is still the same. "
               "That works very well once. A year later some parts will have been replaced, by perfectly honest people, and the same program reports them just as it would report a "
               "thief.",
        plain="Dell signs a list of every part in a server when it is built. On arrival you check the server against it. Later repairs show up as differences too, so you need your own "
              "notes of what was repaired.",
        standard="Secured Component Verification is an option for PowerEdge servers. The identity of every part is recorded at the factory in a signed certificate, which is stored in "
                 "the server. A program compares it with what is there on arrival. A match settles the journey. After that every replaced part is a mismatch, whoever replaced "
                 "it, because no new list is issued.",
        technical="Factory-issued platform certificate over the component inventory, stored in iDRAC and bound to the TPM. The SCV app validates signature, root of trust and "
                  "inventory on receipt. Component changes are unsupported afterwards, so RMA parts report as mismatches indefinitely.",
        expert="Signed as-built inventory, point-in-time acceptance test. No reissue after RMA, no attribution of changes."),
    stats=[Stat(label="Kind of product", value="a licence for one server"), Stat(label="The list", value="signed by Dell, kept in the iDRAC"), Stat(label="Needs", value="TPM 2.0, switched on"),
           Stat(label="Bought", value="with the server"), Stat(label="Meant for", value="the day of delivery"), Stat(label="In this story", value="33 parts")],
)
