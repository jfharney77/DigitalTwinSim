"""A company with two groups of PCs drawn as blocks: updates on the left, desks on the right."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("update", "parcel", "An update from Dell", (2, 2, 14, 17), dict(
        novice="A new version of the software that runs a part of the PC, such as the screen or the network. Most are fine. The one in this story has a fault that shows on "
               "twelve PCs in a hundred.",
        standard="A driver or firmware update as it comes from Dell. The first one in this story has a fault that hits 12% of the PCs.",
        expert="Driver, BIOS or firmware release. Assumed fault rate 12%.")),
    _r("urgent-repair", "parcel", "An urgent security repair", (2, 22, 14, 30), dict(
        novice="An update of another sort. It closes a hole that burglars are already using, so every day without it is a risk. It has to pass the same two rules.",
        standard="An update that closes a hole already in use by attackers. Its age is counted like that of any other update.",
        expert="Fix for an exploited CVE, subject to the same delay.")),
    _r("first-rule", "rule", "Rule for the first group", (22, 2, 18, 17), dict(
        novice="A setting on the fifty PCs of the first group. It says that an update may be shown on the day it comes out.",
        standard="The waiting rule on the first group's PCs, set to 0 days.",
        expert="Delay Days = 0, pilot ring.")),
    _r("large-rule", "rule", "Rule for the others", (22, 23, 18, 20), dict(
        novice="The same setting on the other 950 PCs, with the number fourteen. An update stays invisible to them until it is that many days old. The level shows how much "
               "of the waiting time is over.",
        standard="The waiting rule on the other 950 PCs, set to 14 days. Dell allows 0 to 45. The level shows how much of the wait is over.",
        expert="Delay Days = 14, broad ring. Range 0 to 45."), gauge="right"),
    _r("block-list", "block", "Blocked updates", (22, 45.5, 18, 6.5), dict(
        novice="A list that IT keeps. An update on it is not offered to any PC and not installed, however old it gets. It is not taken off PCs that already have it.",
        standard="Updates that IT has blocked. They are skipped when a PC looks for updates and when it installs, and that is logged. PCs that already have one keep it.",
        expert="Block list: skipped at scan and install, logged. No uninstall.")),
    _r("first-group", "pcs", "First group: 50 PCs", (46, 2, 24, 17), dict(
        novice="Fifty PCs that take every update on its first day. One square is one PC. They should come from all departments, so that every kind of PC and every important "
               "program is among them.",
        standard="The 50 PCs that go first, one to a square. The group is only useful if it holds some of each model and of each program the company relies on.",
        expert="Pilot ring, 50 clients, one per cell. Must mirror the fleet mix."), grid=[10, 5]),
    _r("help-desk", "desk", "IT help desk", (76, 2, 22, 17), dict(
        novice="The people one calls when a PC stops working. They are part of the idea: somebody has to notice that several calls have the same cause. Drawn here, and not "
               "a part of the program.",
        standard="Where the calls arrive. Without somebody who links six calls to one update, the waiting time protects nobody. Drawn here; not a part of the program.",
        expert="Detection. Not a DCDM component.")),
    _r("large-group", "pcs", "The other 950 PCs, five to a square", (46, 23, 52, 29), dict(
        novice="All the other PCs in the company. One square stands for five PCs, and it turns orange as soon as one of the five is broken. Dark squares are PCs without the "
               "update.",
        standard="The 950 PCs that wait. A square is five PCs and is orange if at least one of them is broken. Dark means without the update.",
        expert="Broad ring, 950 clients, five per cell. Orange: any of five down."), grid=[19, 10]),
]

ANATOMY = IdeaAnatomy(
    id="client-device-manager", name="Dell Client Device Manager", tagline="A program that brings Dell's updates to a company's PCs, to some of them first",
    height=54, left_caption="Updates come in", right_caption="Green: well with the update. Orange: broken. Dark: without it",
    kind_labels={"parcel": "updates", "rule": "waiting rules", "block": "blocked updates", "pcs": "PCs", "desk": "people, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a program for companies that own many Dell PCs. It keeps the software up to date that runs the parts inside the PC. Now and then an update breaks "
               "something. So the program can be told to show new updates to a few PCs at once and to all the others only after some days. If the few have trouble, IT "
               "stops the update and the many never see it. The waiting has a price: an urgent repair is held back in the same way.",
        plain="A program that updates a company's Dell PCs. A small group gets each update at once and the rest wait some days. A bad update then breaks a few PCs and not "
              "many. An urgent repair waits just as long.",
        standard="Dell Client Device Manager brings drivers and firmware to a company's Dell PCs. A rule can hide updates that are younger than a set number of days, from 0 "
                 "to 45. With 0 days for fifty PCs and 14 for the other 950, a fault that hits 12% breaks 6 PCs instead of 120, if IT blocks the update in time. The "
                 "same rule holds back a security repair for the same 14 days.",
        technical="DCDM replaces Dell Command Update and Dell Trusted Device. Delay Days (0 to 45) and a block list make a pilot ring and a broad ring. At a 12% fault rate a "
                  "pilot of 50 takes 6 failures, not 120 across 1,000. No per-severity exemption from the delay is documented.",
        expert="DCDM = DCU + DTD. Delay Days 0/14 as rings, block on day 2: 6 down, not 120. Same delay applies to CVE fixes."),
    stats=[Stat(label="PCs in the story", value="1,000, of which 50 go first"), Stat(label="Waiting days", value="0 to 45, here 14"),
           Stat(label="Broken with groups", value="6"), Stat(label="Broken without", value="120"),
           Stat(label="Price of waiting", value="13,300 PC days for each update"), Stat(label="Chips", value="Intel and AMD, not Qualcomm")],
)
