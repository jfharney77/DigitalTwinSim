"""Twelve servers, one of them opened, and the safe with the keys.

The squares of the safe stand in the same order as those of the servers, so an
empty place belongs to the server at the same spot above.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, KEYS_SAVED, SERVERS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("fleet", "fleet", "Twelve servers", (1, 1, 21, 27), dict(
        novice="All the servers of the firm. Green ones start by themselves, a blue one waits for its key, and an orange one has to be installed again from the beginning.",
        standard="The twelve servers. Green: starts by itself. Blue: asks for its key. Orange: must be installed anew.", expert="Hosts. Green unattended, blue recovery key, orange reinstall."), grid=[4, 3]),
    _r("safe", "keys", "The safe with the keys", (1, 33, 21, 20), dict(
        novice="A safe for the numbers that were written down. Each square belongs to the server at the same place above. A dark square means that nobody has written this one down.",
        standard="The recovery keys that were written down, one square for each server at the same place above. Dark means that there is none. Drawn here, and not a part of the server.",
        expert="Escrowed recovery keys, same order as the hosts."), grid=[4, 3]),
    _r("server", "server", "One of the servers, opened", (29, 1, 43, 52), dict(
        novice="The server that the story is about, with its lid off.", standard="The server that the step is about, drawn open.", expert="The host in question.")),
    _r("card", "keycard", "TPM card", (31, 5, 15, 14), dict(
        novice="A card as small as a thumbnail that keeps a secret. It gives it out only on the board it was first plugged into, and only if the machine is as it was.",
        standard="The TPM 2.0 plug-in module. It is bound to one board and keeps the key to the sealed settings.", expert="TPM 2.0 plug-in module."), parent="server"),
    _r("board", "board", "Main board", (55, 5, 15, 14), dict(
        novice="The large circuit board on which everything in the server sits. When it breaks, it is changed as a whole, and the card with it.",
        standard="The system board. Dell's manual for the R760 says that the TPM is to be replaced only when a new board goes in.", expert="System board; TPM replaced only with it."), parent="server"),
    _r("settings", "sealed", "Settings of the system", (31, 24, 15, 13), dict(
        novice="What the system needs to know about itself: names, networks, passwords. They are locked, and the card has the key.",
        standard="The configuration of ESXi, locked with a key that the TPM holds.", expert="ESXi configuration, sealed to the TPM."), parent="server"),
    _r("disks", "disk", "Disks", (55, 24, 15, 13), dict(
        novice="The server's disks. They have nothing wrong with them in this story, and that is what makes it so annoying.", standard="The disks are whole in every step. The board is what breaks.",
        expert="Boot media, intact throughout."), parent="server"),
    _r("screen", "screen", "What the server does when it is switched on", (31, 42, 39, 9.5), dict(
        novice="What you see on the screen after pressing the button.", standard="What the server does at its next start: it starts, it asks for the recovery key, or it can't be helped.",
        expert="Boot outcome."), parent="server"),
    _r("taken-out", "gone", "Old card, taken out", (79, 1, 20, 14), dict(
        novice="A card that has been pulled out. The bond is broken, and it will never work again, on the old board or on any other.",
        standard="A card that was removed. By Dell's manuals it can be used on no board any more, the old one included.", expert="Removed TPM, permanently unusable.")),
    _r("seen-from-inside", "view", "How it looks from inside", (79, 19.5, 20, 14), dict(
        novice="Not a part. It says what the server must think, going only by what it finds when it wakes up. It can't tell a technician from a thief.",
        standard="Drawn here, not a part: what the change looks like to the server. A repair and a theft look the same.", expert="The attestation's view: repair equals tamper.")),
    _r("storage", "shelf", "Shared storage", (79, 38, 20, 15), dict(
        novice="Another box, in which the virtual machines lie. They are the actual work of the firm, and they aren't in the broken server.",
        standard="Storage outside the server, with the virtual machines on it. A new installation of ESXi doesn't touch them, if they lie here and not on the server's own disks.",
        expert="Shared datastore. Survives a host reinstall.")),
]

ANATOMY = IdeaAnatomy(
    id="tpm-module", name="PowerEdge TPM 2.0 module", tagline="A small card that ties a server's secret to one board",
    height=54, left_caption="All servers, and their keys", right_caption="Outside the server",
    kind_labels={"fleet": "all servers", "keys": "written keys", "server": "one server", "keycard": "the card", "board": "main board", "sealed": "locked settings", "disk": "disks", "screen": "what happens",
                 "gone": "taken out", "view": "a view, not a part", "shelf": "storage"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A TPM is a small chip that keeps a secret and gives it out only if everything around it is as it was yesterday. In many Dell servers it is a little card. Once it has been plugged into a board, it works "
               "with that board and no other. A thief who takes it has nothing. But boards also break, and then a technician puts in a new board with a new card. To the server that looks exactly like a theft, "
               "and it asks for a number with 96 digits. Somebody should have written it down while the server was still working.",
        plain="A small card that ties a server's locked settings to one main board. It keeps thieves out. After an honest repair the server doesn't know itself and asks for a recovery key. If nobody wrote the key "
              "down, the system has to be installed anew.",
        standard="PowerEdge servers can have a TPM 2.0 as a plug-in card that binds itself to the first board it is plugged into. Systems like VMware's ESXi lock their settings with it, so nobody can carry them "
                 "off. After a new board, the server asks for a recovery key. It can be read out beforehand in a minute. Without it, Dell says, only a new installation is left. So the card is worth having, and "
                 "the note in the safe belongs to it.",
        technical="Plug-in TPM 2.0, cryptographically bound to one system board and unusable after removal. ESXi 7.0 U2 and later seals its configuration to it. After a board swap: boot with the recovery key and "
                  "save the configuration, or reinstall. BitLocker behaves likewise.",
        expert="Board-bound TPM; sealed ESXi configuration. Escrow the recovery keys before the board swap, or reinstall."),
    stats=[Stat(label="Bound to", value="one main board, for good"), Stat(label="Taken out", value="unusable on any board"), Stat(label="Recovery key", value="16 groups of 6 digits"),
           Stat(label="Without the key", value="a new installation of ESXi"), Stat(label="Listed for", value="R660, R760, R7625, T560 and others"), Stat(label="In this story", value=f"{KEYS_SAVED} of {SERVERS} keys written down")],
)
