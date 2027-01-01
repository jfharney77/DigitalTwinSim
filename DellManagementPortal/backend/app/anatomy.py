"""A company's PCs on the left, the list of their passwords in the middle, and those who read it on the right.

Both grids have a square for every ten PCs, so a full list is as large as the fleet.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("fleet", "client", "1,000 PCs, ten to a square", (1, 1, 36, 37), dict(
        novice="All the PCs of the company. Yellow ones have a password of their own that is in the list. Orange ones share the old password. Blue ones have a password that the list no longer shows. Dark ones "
               "have none.",
        standard="The company's PCs. Yellow: own password, in the list. Orange: the old shared password. Blue: own password, no longer in the list. Dark: no password.",
        expert="Yellow: escrowed. Orange: shared legacy password. Blue: set, not escrowed. Dark: none."), grid=[10, 10]),
    _r("list", "list", "The list in the portal", (44, 1, 28, 37), dict(
        novice="A page in Dell's Management Portal with a line for every PC. The password in each line is covered until someone asks to see it. Yellow squares are lines that can be read, ten to a square.",
        standard="The device list of Dell's Management Portal, ten lines to a square. It shows the current and the previous BIOS password of each PC, covered until someone asks.",
        expert="Device list with current and previous BIOS password, masked."), grid=[10, 10]),
    _r("administrator", "person", "The administrator", (79, 1, 20, 10), dict(
        novice="The person who looks after the PCs. They can uncover any line of the list, so their own account must be guarded very well.",
        standard="Drawn here, not a part: whoever has the right to open the list. That account is now worth as much as all the passwords together.", expert="Intune Administrator; now the high-value target.")),
    _r("leak", "ledger", "One leaked password opens", (79, 14.5, 20, 10), dict(
        novice="Not a part. It says how many PCs a thief could open with a single password, if it is the worst one to lose.",
        standard="Drawn here, not a part: the number of PCs that the worst single password opens.", expert="Blast radius of one BIOS password.")),
    _r("copy", "spare", "A copy kept elsewhere", (79, 28, 20, 10), dict(
        novice="A second copy of the list, outside the service. Microsoft advises having one. It is as secret as the list itself.",
        standard="A copy of the passwords outside Intune, as Microsoft advises. It has to be made and guarded by the company.", expert="Offline export of the passwords.")),
    _r("sold", "gone", "PCs that were sold", (1, 44, 15.5, 11), dict(
        novice="PCs that have left the company. If nobody cleared their password first, it goes with them.",
        standard="PCs taken off the management. Their BIOS passwords stay in them unless they were cleared first.", expert="Unenrolled devices; the BIOS password persists.")),
    _r("agent", "agent", "Dell's small program", (21.5, 44, 15.5, 11), dict(
        novice="A small program from Dell that must be on every PC. It takes the password that was made up for this PC and sets it.",
        standard="Dell Command | Endpoint Configure for Microsoft Intune, installed on each PC. It sets what Intune sends.", expert="DCECMI agent on each endpoint.")),
    _r("subscription", "service", "Intune, by subscription", (44, 44, 28, 11), dict(
        novice="A service from Microsoft that companies pay for, to look after their PCs from afar. It makes up the passwords and keeps them. The list stands on it.",
        standard="Microsoft Intune, which makes up the passwords and stores them. The portal reads them from there, so the list lasts as long as the subscription.",
        expert="Intune tenant: generator and store of record.")),
    _r("support", "maker", "Dell's support", (79, 44, 20, 11), dict(
        novice="The last resort for a lost password. Dell wants proof that the PC is yours, and does this for one PC at a time.",
        standard="Dell's help for a lost BIOS password. It asks for proof of ownership, and if that fails the main board may have to be replaced.", expert="OEM recovery, proof of ownership per service tag.")),
]

ANATOMY = IdeaAnatomy(
    id="management-portal", name="Dell Management Portal", tagline="A web page that keeps the BIOS password of every Dell PC in a company",
    height=56, left_caption="The PCs", right_caption="Who reads the list, and who helps without it",
    kind_labels={"client": "PCs", "list": "the list", "person": "people", "ledger": "a count, not a part", "spare": "a copy", "gone": "PCs that have left", "agent": "program on each PC",
                 "service": "paid service", "maker": "Dell"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Every PC has deep settings below Windows, and a password can guard them. Companies often use one password for all their PCs, so one leak opens everything. Dell's Management Portal "
               "works with Microsoft's Intune to give each PC its own password, which nobody has to remember. If a technician needs one, they look it up. The secret hasn't gone away, though. It has moved "
               "into one list. If the company stops paying for the service and has no copy, the PCs keep their passwords and nobody knows them.",
        plain="Each PC gets its own BIOS password, kept in one list. A leaked password then opens one PC and not all of them. But the list has to be guarded, and if the subscription ends without a copy, "
              "nobody can look the passwords up.",
        standard="Dell Management Portal is a web page for companies that manage Dell PCs with Microsoft Intune. Intune gives every PC a BIOS password of its own, and the portal shows it when it is needed. "
                 "One leak opens one PC. The passwords live in the PCs and the knowledge of them lives in the subscription, so a copy has to exist elsewhere before that ends.",
        technical="Per-device BIOS passwords generated and stored by Intune, applied by Dell Command | Endpoint Configure, read in the portal. Rotated after use. Devices with an existing password are "
                  "skipped, and unenrolling doesn't clear one.",
        expert="Intune-escrowed unique BIOS passwords with a Dell front end. Blast radius of one; the tenant becomes the single point of loss."),
    stats=[Stat(label="Passwords", value="one for each PC"), Stat(label="Made up by", value="Microsoft Intune"), Stat(label="Changed", value="each time one has been used"),
           Stat(label="Needs on each PC", value="a small Dell program, and no BIOS password yet"), Stat(label="If the subscription ends", value="the passwords stay, the list doesn't")],
)
