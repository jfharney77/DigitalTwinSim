"""One file, one computer and 200 servers, drawn from left to right. The product is a program, so nothing here is a picture of a box."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _line(i: int, id: str, label: str, desc: dict[str, str]) -> IdeaRegion:
    return _r(id, "setting", label, (3.2, 5.6 + 6.5 * i, 17.6, 5.7), desc, parent="file")


REGIONS = [
    _r("file", "file", "The file", (2, 2, 20, 36.8), dict(
        novice="A short text that a person writes. It says how a server should be. It says nothing about how to get there. The same text serves one server or 200.",
        standard="A short text, called a playbook, that names settings and the values they should have. Drawn here with five lines; a real one has more around them.",
        expert="Playbook: declared attributes per host group.")),
    _line(0, "boot", "Way of starting", dict(
        novice="Which of two ways the server uses to start up. UEFI is the newer one.",
        standard="The boot mode, UEFI here. It is a setting of the BIOS, so changing it takes a restart.",
        expert="BootMode. Pending until reset.")),
    _line(1, "profile", "Power profile", dict(
        novice="Whether the server should be fast or save power. This is the line that somebody gets wrong on Wednesday.",
        standard="The power profile, another BIOS setting. On Wednesday the wrong word is written here. It is a real setting, so nothing refuses it.",
        expert="SysProfile. A valid wrong value is accepted.")),
    _line(2, "clock", "Time server", dict(
        novice="Where the server asks for the right time.",
        standard="Which computer the management controller takes its time from. It is no setting of the BIOS, and the module's page names no restart for it.",
        expert="NTP on the iDRAC.")),
    _line(3, "account", "Watch account", dict(
        novice="An account that can look at the server's health and change nothing. The line says that it should exist, not that it should be made. If it is there, there is nothing to do.",
        standard="A read-only account. The line says \"present\", so running it twice does not make two.",
        expert="idrac_user, state: present, read-only role.")),
    _line(4, "moment", "When it takes hold", dict(
        novice="When a change may restart the server: now, at its next restart, or in a time window. If nobody writes this line, it is now.",
        standard="When a BIOS change is applied. Left out, it means at once, with a restart. The other choices are the next restart or a maintenance window.",
        expert="apply_time: Immediate by default; OnReset or a maintenance window.")),
    _r("computer", "computer", "The computer", (28, 2, 18, 36.8), dict(
        novice="An ordinary computer. It reads the file and speaks with every server over the network. The servers need no extra program.",
        standard="The control computer: Ansible with Dell's modules. It talks to the iDRAC, the small management computer inside each server, or to OpenManage Enterprise.",
        expert="Control node: ansible-core plus dellemc.openmanage.")),
    _r("looking", "tool", "1. Look", (29.2, 6, 15.6, 18), dict(
        novice="The program always looks first. It reads how the server is set and compares that with the file.",
        standard="Before anything else the module reads the present setting and compares it with the wanted one. This is why a second run is harmless.",
        expert="Read current state, diff against desired."), parent="computer"),
    _r("changing", "tool", "2. Change what differs", (29.2, 25.4, 15.6, 12.2), dict(
        novice="Only where something differs does the program change it. If nothing differs, this half has nothing to do.",
        standard="Only the difference is written. With no difference, or in a trial run, this half stays idle.",
        expert="Apply the delta only; skipped in check mode."), parent="computer"),
    _r("fleet", "server", "200 servers", (52, 2, 46, 36.8), dict(
        novice="One square is one server. Green is as the file asks. Yellow was changed in this run and is now as asked. Orange differs. Grey does not answer.",
        standard="A square for each server: green as asked, yellow changed in this run and now as asked, orange different, grey out of reach.",
        expert="Hosts: green ok, yellow changed, orange drifted, grey unreachable."), grid=[20, 10]),
    _r("five", "count", "Taken five at a time", (2, 42.8, 20, 9.7), dict(
        novice="The program does not do all servers at once. It takes five, waits for them, and goes on with the next five. A larger number can be set.",
        standard="Not a part: how many rounds the changes take. Ansible works on five servers at a time unless told otherwise, and waits up to 20 minutes for a BIOS change.",
        expert="forks=5 by default; job_wait up to 1,200 s.")),
    _r("restarts", "count", "Restarted in this run", (28, 42.8, 18, 9.7), dict(
        novice="A count drawn here. Each restart is a few minutes in which that server does no work.",
        standard="Not a part: servers that restarted in this run. This is what a run costs the people who use them.",
        expert="Reboots triggered by this run.")),
    _r("count-asked", "count", "As the file asks", (52, 42.8, 14, 9.7), dict(
        novice="How many servers are the way the file says. The program prints counts like these at the end.",
        standard="Servers that match the file after the run. Ansible prints its own counts when it is done.",
        expert="ok plus changed in the recap.")),
    _r("count-different", "count", "Different", (68, 42.8, 14, 9.7), dict(
        novice="How many servers were reached and are not yet the way the file says.",
        standard="Servers that were reached and do not match: after a trial, or when a change waits for a restart.",
        expert="Drift left after the run.")),
    _r("count-away", "count", "Not reached", (84, 42.8, 14, 9.7), dict(
        novice="How many servers did not answer. They are still on the list and get their turn when the file is run again.",
        standard="Servers that did not answer. They are counted apart, and a later run picks them up.",
        expert="unreachable in the recap.")),
]

ANATOMY = IdeaAnatomy(
    id="omansible", name="OpenManage Ansible Modules", tagline="Free add-ons that set up Dell servers from a text file",
    height=54.5, left_caption="What is wanted", right_caption="What is there",
    kind_labels={"file": "the file", "setting": "a line of it", "computer": "the computer that runs it", "tool": "what it does", "server": "servers", "count": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Some firms have hundreds of servers, and all of them should be set up the same way. One way is to write down a list of steps and carry them out on each. If you are interrupted, you have to remember where "
               "you were. This product works the other way round. You write down how a server should be. The program looks at each one and changes only what is different. You can run it as often as you like. But it "
               "believes the file. If the file is wrong, every server becomes wrong.",
        plain="A program that reads from a file how servers should be set up, looks at each server, and changes only what does not fit. Running it twice does no harm. A mistake in the file reaches every server.",
        standard="Dell's modules for Ansible set up PowerEdge servers from a text file that describes a state and not a list of steps. Each module looks first and changes only what differs, so a second run changes "
                 "nothing. Two things follow. A BIOS change restarts the server at once unless the file says when. And a mistake in the file is a state too, which all 200 will reach.",
        technical="dellemc.openmanage: declarative modules over iDRAC and OpenManage Enterprise. Idempotent for most modules, with check mode. BIOS attributes apply immediately, with a reboot, unless apply_time says otherwise.",
        expert="Declarative, agentless, mostly idempotent. Mind apply_time and a valid wrong value."),
    stats=[Stat(label="Price", value="free, GPL v3"), Stat(label="Installed on the server", value="nothing"), Stat(label="Newest version seen", value="11.0.1, 14 December"),
           Stat(label="Servers", value="iDRAC9 and iDRAC10"), Stat(label="At a time", value="5, unless told otherwise"), Stat(label="Longest wait for one change", value="20 minutes"),
           Stat(label="A BIOS change applies", value="at once, unless told otherwise")],
)
