"""Who sends commands on the left, the lock in the middle, fifty servers behind it, and what goes past the lock below.

A green server is locked and up to date, an orange one locked and out of date,
a blue one has no lock on.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, SERVERS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("script", "sender", "A script at night", (2, 2, 19, 9.5), dict(
        novice="A list of commands that runs by itself. It has the administrator's password, and it was meant for another hall.", standard="An automatic job with full rights, aimed at the wrong servers.", expert="Misdirected job, admin credentials.")),
    _r("admin", "sender", "The administrator", (2, 14, 19, 9.5), dict(
        novice="The person who looks after the servers and has every right. While the lock is on, even they can only look. They are also the one who can take it off.",
        standard="The person with full rights. With the lock on they can only read. They can take the lock off, and that is a step of its own.", expert="Admin role: read-only under lockdown, can disable it.")),
    _r("update", "sender", "A security update", (2, 26, 19, 9.5), dict(
        novice="New built-in software from Dell that closes a hole for attackers. It is good for the servers, and the lock doesn't know that.", standard="New firmware that closes a security hole. To the lock it is a change like any other.",
        expert="Critical firmware release.")),
    _r("lock", "lock", "The lock", (27, 2, 11, 33.5), dict(
        novice="The product: a switch in iDRAC, the small computer inside each server. Every server has a lock of its own. When it is on, commands that would change something get an error.",
        standard="System Lockdown Mode, a switch in each server's iDRAC. The figure says on how many servers it is on. It is switched without a restart and needs an Enterprise or Datacenter licence.",
        expert="System Lockdown Mode, per iDRAC, no reboot, Enterprise or Datacenter.")),
    _r("servers", "servers", f"{SERVERS} servers", (44, 2, 36, 51), dict(
        novice="The fifty servers of the hall. Green is locked and up to date. Orange is locked and has old firmware. Blue has no lock on.", standard="The fifty servers. Green is locked and up to date, orange locked and out of date, blue not locked.",
        expert="50 hosts: green locked and current, orange locked and stale, blue unlocked."), grid=[5, 10]),
    _r("always", "door", "Restart, power limit, new parts", (2, 39, 36, 6.2), dict(
        novice="Things that are allowed even when the lock is on: switching a server off and on, limiting its power, making it blink so that it can be found, and exchanging a broken part.",
        standard="Allowed under the lock: power on, off and restart, the power limit, blinking, diagnosis, and the exchange of parts.", expert="Power ops, capping, identify, diagnostics, part replacement: permitted.")),
    _r("past", "door", "Part makers' tools on the server", (2, 46.8, 36, 6.2), dict(
        novice="Programs that run on the server itself and talk straight to a part, such as a drive. They don't pass through iDRAC, so the lock doesn't stop them.",
        standard="Tools of the part makers that run in the operating system, for RAID cards or drives. Dell lists them as still working under the lock. Some network cards refuse such changes by themselves.",
        expert="In-band vendor CLIs (PERC CLI, NVMe): not blocked. Select NICs enforce the lock natively.")),
    _r("open-locks", "ledger", "Locks open", (85, 2, 13, 15), dict(
        novice="How many of the fifty servers have no lock on at the moment.", standard="Drawn here, not a part. Servers whose lock is off.", expert="Unlocked hosts.")),
    _r("errors", "ledger", "Error messages", (85, 20, 13, 15), dict(
        novice="How many servers answered the last command with an error.", standard="Drawn here, not a part. Servers that refused the command in hand.", expert="Refusals for this command.")),
    _r("to-update", "ledger", "Still to update", (85, 38, 13, 15), dict(
        novice="How many servers still have the hole that the update would close.", standard="Drawn here, not a part. Servers whose firmware is out of date.", expert="Stale hosts.")),
]

ANATOMY = IdeaAnatomy(
    id="idrac-lockdown", name="iDRAC System Lockdown Mode", tagline="A switch that keeps a server's settings and firmware as they are, whoever asks",
    height=55, left_caption="Who wants to change something", right_caption="Fifty servers, and what is counted",
    kind_labels={"sender": "who sends commands", "lock": "the lock", "servers": "servers", "door": "what goes past the lock", "ledger": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Every Dell server has a small computer inside, called iDRAC, through which it is looked after from afar. This product is a switch in it. When the switch is on, nobody can change the server's settings or replace its built-in software, not even the "
               "head administrator. They can still look at everything and restart the server. That stops the tired mistake at night. It stops the urgent repair as well, because a lock can't tell the two apart. Somebody has to take it off, make the "
               "change and put it on again, on every server.",
        plain="A switch that freezes a server's settings and built-in software for everybody. It stops mistakes. It also stops useful updates until somebody takes it off, and afterward it has to go on again.",
        standard="System Lockdown Mode is a switch in iDRAC. While it is on, settings, firmware and user accounts can't be changed, even with full rights. Restarts and the exchange of parts still work. The lock treats a wrong command and a right one alike, so "
                 "every update begins with taking it off and ends with putting it on, and with counting whether every one is on.",
        technical="Per-iDRAC lockdown for iDRAC9 and iDRAC10, Enterprise or Datacenter licence. Refuses configuration, firmware and account changes over GUI, RACADM, Redfish and IPMI, and makes F2 read-only. Power operations, capping, part replacement and "
                  "in-band vendor tools keep working. Toggles without a reboot.",
        expert="Out-of-band write lock for config and firmware, role-independent, no reboot. In-band vendor tools are out of scope."),
    stats=[Stat(label="Stops", value="Settings, firmware, user accounts"), Stat(label="Still allowed", value="Restart, power limit, new parts"), Stat(label="For whom", value="Every account, with any rights"),
           Stat(label="Restart needed", value="No"), Stat(label="Licence", value="Enterprise or Datacenter"), Stat(label="Found in", value="iDRAC9 and iDRAC10")],
)
