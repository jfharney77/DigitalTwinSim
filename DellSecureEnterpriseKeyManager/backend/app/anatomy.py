"""One server drawn twice, in its rack and in a thief's garage, and the office that has its key.

A yellow square is a drive that is open, a dark one is locked. The frame around
the drives says whether that is good for the owner: green yes, orange no.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import DRIVES, FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _server(prefix: str, y: float, where: str) -> list[IdeaRegion]:
    parent = "garage" if prefix else "server"
    return [
        _r(f"{prefix}drives", "drive", "Its 8 drives", (3.5, y + 3.8, 25, 19.7), dict(
            novice=f"The eight drives, {where}. They scramble what they store. Yellow means open, dark means locked. They lock by themselves when the power goes.",
            standard=f"Eight self-encrypting drives, {where}. Yellow is open, dark is locked. They lock each time they lose power.", expert=f"8 SEDs, {where}."),
           grid=[DRIVES, 1], parent=parent),
        _r(f"{prefix}raid", "raid", "RAID card", (32.5, y + 3.8, 11.5, 19.7), dict(
            novice=f"The card the drives are plugged into, {where}. It hands them the key. In the older way it also kept the key, and here it doesn't.",
            standard=f"The storage controller, {where}. It unlocks the drives with the key it is given. Each controller has a key of its own.", expert=f"PERC in SEKM mode, {where}."), parent=parent),
        _r(f"{prefix}idrac", "idrac", "iDRAC", (48, y + 3.8, 11.5, 19.7), dict(
            novice=f"A small computer inside the server, {where}, that looks after it. At every start it calls the key server and asks.",
            standard=f"The server's management chip, {where}. At every start it asks the key server for the card's key.", expert=f"iDRAC as KMIP client, {where}."), parent=parent),
    ]


REGIONS = [
    _r("server", "server", "Your server, in its rack", (2, 2, 59, 25), dict(
        novice="The server where it belongs. It has a network cable to the office where its key is kept.", standard="The server at its place of work, with a line to head office.",
        expert="In service, KMS reachable.")),
    *_server("", 2, "in your rack"),
    _r("office", "building", "Head office, in another building", (67, 2, 31, 25), dict(
        novice="Another building, with the machine that keeps the keys. A thief would have to break in here as well.", standard="A different place, with the key servers. Taking the server does not get you in here.",
        expert="KMS site, separate failure and theft domain.")),
    _r("key-server", "vault", "Key server", (68.5, 5.8, 28, 9), dict(
        novice="A machine that does nothing but look after keys. It has one for each storage card and gives it only to servers it knows. Dell doesn't make it, other firms do.",
        standard="It makes and keeps a key for each storage controller, and answers servers it can identify. A product of another firm, spoken to in KMIP.", expert="Third-party KMIP server, one key per controller."),
       parent="office"),
    _r("spare", "vault", "Spare key server", (68.5, 17, 28, 8.5), dict(
        novice="A second one with copies of the same keys, for the day the first is out of order. You can name up to eight. It helps most in a different place.",
        standard="A second key server with the same keys. Up to eight spare addresses can be entered.", expert="Redundant KMS, up to 8 addresses."), parent="office"),
    _r("garage", "server", "The same server, in a thief's garage", (2, 31, 59, 25), dict(
        novice="The very same server after it was stolen. All of its parts are there. There is no cable to the head office. The garage is drawn here and is not a part of anything you buy.",
        standard="The same server after a theft, complete, with no line to anywhere. Drawn here for the story.", expert="Stolen chassis, off-net.")),
    *_server("garage-", 31, "in the garage"),
    _r("start", "power", "How it was started", (67, 31, 31, 10.5), dict(
        novice="Whether the power was off before the start. If it was, that is called a cold start, and the drives have locked. In a warm start the power never went away.",
        standard="Cold means the power was off and the drives have locked. Warm means a restart with the power on, and they stay open. A state, not a part.", expert="Boot type: cold locks SEDs, warm does not.")),
    _r("whereabouts", "ledger", "Where the key is", (67, 45.5, 31, 10.5), dict(
        novice="A note on where the key can be found at this moment. It's drawn here so that you can compare the steps.", standard="Where the key can be found on this step. A note, not a part.",
        expert="Key location, annotation only.")),
]

ANATOMY = IdeaAnatomy(
    id="sekm", name="OpenManage Secure Enterprise Key Manager", tagline="Keeps the key to a server's drives in another building",
    height=58, left_caption="The server, in two places", right_caption="The key",
    kind_labels={"server": "the server", "drive": "drives", "raid": "RAID card", "idrac": "management chip", "building": "another building", "vault": "key servers",
                 "power": "kind of start, not a part", "ledger": "a note, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Some drives scramble everything they store and need a key to open. If the key is kept in the same server, a thief who takes the whole server gets the key too. This product keeps the keys "
               "on a separate machine in another building. Each time the server is switched on, it has to ask for its key. A stolen server asks, and nobody answers. But the "
               "rule doesn't know who is honest. If the power fails while the key machine is out of order, your own server can't open its drives either.",
        plain="The key to a server's drives is kept on another machine, somewhere else. A stolen server can't get at it. Your own can't either if that machine is down when the power comes back, so have a "
              "spare.",
        standard="OpenManage Secure Enterprise Key Manager, SEKM for short, keeps the keys of self-encrypting drives on a separate key server. The iDRAC fetches them at every start. A server that is "
                 "stolen whole stays locked, because there is nobody to ask. The same holds for an honest server that starts from cold while no key server can be reached.",
        technical="The iDRAC acts as a KMIP client and fetches one key per storage controller at each host boot. No key is stored on the server, which extends SED protection from drive theft to server "
                  "theft. SEDs stay unlocked through a warm reboot and lock on power loss, so cold boots depend on a reachable KMS. Up to eight redundant addresses.",
        expert="KMIP-fetched controller keys, not persisted. Server theft covered. Cold boot requires KMS reachability."),
    stats=[Stat(label="Keeps the key", value="on another firm's key server"), Stat(label="Asked for", value="at every start"), Stat(label="Spare key servers", value="up to 8"),
           Stat(label="Drives lock", value="when they lose power"), Stat(label="Licence", value="in iDRAC10 Enterprise and Datacenter"), Stat(label="In this story", value=f"{DRIVES} drives, one RAID card")],
)
