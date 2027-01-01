"""One plan on top, a program in the middle and the servers below. The product is a program, so nothing here is a picture of a box."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, ODD
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("plan", "file", "The plan: how every server should be", (2, 2, 96, 14), dict(
        novice="A written description of one server. It is the only thing the program believes. Drawn here with four lines; a real one has very many.",
        standard="The declared state, kept in one place. Every server is measured against it. Four lines are drawn; a real plan has many more.",
        expert="Source of truth: approved profile or blueprint, usually in Git.")),
    _r("software", "setting", "Software version", (3.2, 5.6, 21, 9.2), dict(
        novice="Which programs a server runs, and in which edition.",
        standard="The version of the server's own software and of its operating system.",
        expert="Firmware and OS level."), parent="plan"),
    _r("accounts", "setting", "Accounts", (26, 5.6, 17, 9.2), dict(
        novice="Who may sign in to a server.",
        standard="The accounts a server should have, and no others.",
        expert="Local users, roles."), parent="plan"),
    _r("speed", "setting", "Way of working", (44.8, 5.6, 19, 9.2), dict(
        novice="Whether a server should be fast or save power.",
        standard="How the server divides itself between speed and thrift.",
        expert="BIOS profile."), parent="plan"),
    _r("wait", "setting", "Waiting time for an answer", (65.6, 5.6, 31.2, 9.2), dict(
        novice="How long a server waits for an answer over the line before it gives up. This is the line of the plan that doesn't suit the valley.",
        standard="How long a server waits for an answer before it gives up. The value is made up for this story. It suits nearly every mast.",
        expert="Illustrative timeout. The one attribute that changes."), parent="plan"),
    _r("compare", "tool", "1. Compare with the plan", (2, 21, 19, 10), dict(
        novice="The program reads how each server is set up and holds it against the plan. It notices every difference. It can't tell a repair from a mistake.",
        standard="Finds every server that is not as planned. It reports that a value differs, and has no field for the reason.",
        expert="Drift detection against the golden configuration.")),
    _r("put-back", "tool", "2. Put back what differs", (26, 21, 36.5, 10), dict(
        novice="The program writes the plan's value back into the server. This half can be switched off, and then it only reports.",
        standard="Writes the planned value back. A paper published by Dell says that this can run by itself when the suite is joined with Argo CD, where it is a switch.",
        expert="Remediation via Argo CD sync; self-heal is opt-in.")),
    _r("night-shift", "person", "Night shift", (67, 21, 16, 10), dict(
        novice="The person who is woken up when a mast goes dark. Drawn here; not a part of the product.",
        standard="Whoever is on duty at night. They can sign in to one server. Whether they may also change the plan is for the network to decide.",
        expert="On-call engineer. Drawn, not a component.")),
    _r("others", "server", "The other servers", (2, 36.5, 22, 15.5), dict(
        novice="The 9,960 servers that nothing special happens to. They are drawn as one block, because 9,960 squares would be too small to see.",
        standard="9,960 servers in one block. They are as planned on every step, and in the fifth they follow the plan to its new value.",
        expert="9,960 compliant hosts, collapsed.")),
    _r("odd", "server", f"{ODD} servers, one by one", (28, 36.5, 34, 15.5), dict(
        novice="One square is one server at the foot of its own mast. Orange means that it is not as the plan says. Green means that it is.",
        standard="Servers that people have changed by hand at some time. Orange differs from the plan, green matches it. Their masts work either way.",
        expert="Drift candidates: orange drifted, green compliant."), grid=[13, 3]),
    _r("night-server", "server", "Server in the valley", (67, 36.5, 16, 15.5), dict(
        novice="The server at the one mast this story is about. It shows how long it waits for an answer. Orange means that this is not what the plan says.",
        standard="The server at the mast in the valley, with its own waiting time. Green matches the plan and orange doesn't, whether or not the mast works.",
        expert="The affected host and its live value.")),
    _r("mast", "mast", "Its mast", (88, 36.5, 10, 15.5), dict(
        novice="The mast that gives the valley its telephone network. It works or it is dark. The program doesn't look at it.",
        standard="The radio mast in the valley. Whether it works is not something the program compares.",
        expert="Service state. Outside the compliance check.")),
]

ANATOMY = IdeaAnatomy(
    id="dtias", name="Telecom Infrastructure Automation Suite", tagline="A program that keeps the servers of a mobile network as one plan says",
    height=54, left_caption="Servers that are looked after together", right_caption="The one that was mended by hand",
    kind_labels={"file": "the plan", "setting": "a line of it", "tool": "what the program does", "person": "a person", "server": "servers", "mast": "a radio mast"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A mobile phone network has thousands of masts, and each has a server that needs the same settings. This product keeps them alike. Somebody writes down once how a server should be. The program compares every server "
               "with that and can put back whatever is different. It never asks why something is different. If you repair a server in the night and tell nobody, the program takes your repair for a mistake and undoes it. The repair "
               "has to be written into the plan too.",
        plain="A program that keeps thousands of servers as one written plan says. It puts back anything that is different, repairs included. So a repair has to be made in the plan too.",
        standard="Dell's suite for telephone companies keeps servers at thousands of sites as a written plan describes them. It finds what differs and, joined with Argo CD, can put it back by itself. It doesn't see why a server "
                 "differs. A repair made on the server alone looks like an accident, and the next round undoes it. Changing the plan makes it last.",
        technical="Declarative lifecycle automation with TOSCA blueprints and golden configurations. Drift detection, and remediation through Argo CD where self-heal is on. Out-of-band fixes are reverted unless the source changes.",
        expert="Declared state, drift remediation via GitOps. Fix the source, not the host."),
    stats=[Stat(label="What it is", value="a program; nothing is fitted"), Stat(label="Plans are written in", value="TOSCA, an open format"), Stat(label="Newest edition seen", value="2.4, November 2025"),
           Stat(label="Its forerunner's limit", value="75,000 servers"), Stat(label="Puts back by itself", value="if joined with Argo CD and switched on"),
           Stat(label="In this story", value="10,000 servers, one round a month")],
)
