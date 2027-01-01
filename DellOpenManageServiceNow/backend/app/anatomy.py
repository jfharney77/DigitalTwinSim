"""Three lists on three walls, and the program between them.

The product is an app inside another firm's website, so nothing here is a picture
of it. The squares of the console's list and of the help desk's stand in the same
order: the same place is the same fault.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("server", "machine", "A server in the hall", (2, 2, 26, 11), dict(
        novice="One of the firm's servers, with a disk that is failing. It reports this to the console by itself.",
        standard="One of the monitored servers. It reports a failing part to the console.",
        expert="A PowerEdge that raises the alert through its iDRAC.")),
    _r("console", "list", "The console's list", (2, 19, 26, 33), dict(
        novice="The first list. It belongs to the people who look after the servers. A program called OpenManage Enterprise keeps it, and each yellow square is one fault of this month.",
        standard="Alerts in OpenManage Enterprise, Dell's console for servers. A square is one of the month's faults.",
        expert="OpenManage Enterprise alert log, 40 critical or warning alerts."), grid=[8, 5]),
    _r("dell-cases", "list", "Dell's list of cases", (37, 2, 26, 14), dict(
        novice="The second list, kept by Dell. It has a square for each fault for which Dell has been asked for help or for a new part.",
        standard="Dell's own support cases. They exist for some of the faults, here for 12 of 40.",
        expert="Dell support cases, reached through Services Connection."), grid=[6, 2]),
    _r("link", "program", "The link, this program", (37, 21.5, 26, 13), dict(
        novice="The program this page is about. It runs inside the help desk's website. It fetches what is new from the console and from Dell and writes it into the tickets. It doesn't repair anything.",
        standard="The OpenManage Integration, an app inside ServiceNow. It fetches alerts and cases and turns them into tickets.",
        expert="The OMISNOW scoped app: connection profiles, sync schedules, incident rules.")),
    _r("password", "setting", "Password", (38, 25, 11.5, 8.5), dict(
        novice="The link has to sign in to the console, as a person would. This is the password it uses.",
        standard="The account and password with which the link signs in to the console.",
        expert="Credential of the OME connection profile."), parent="link"),
    _r("clock", "setting", "Clock", (50.5, 25, 11.5, 8.5), dict(
        novice="How often the link looks for something new. Fifteen minutes is what it is set to when it is installed.",
        standard="The interval between two looks at the lists, 15 minutes by default.",
        expert="Collection schedule, default 15 minutes."), parent="link"),
    _r("typist", "person", "Somebody who types", (37, 45.5, 26, 6.5), dict(
        novice="A person who reads the console and types a ticket into the help desk's list, when they think of it. Not a part of the product.",
        standard="A person copying from one list to the other. Drawn here, not a part.",
        expert="Manual incident entry. Not part of the product.")),
    _r("way-back", "missing", "Way back to the console", (37, 37.5, 26, 6), dict(
        novice="A connection that would tell the console when a ticket is closed. Dell's guide doesn't describe one, so it is only drawn as a dotted line.",
        standard="What would carry a closed ticket back to the console. The guide doesn't describe it. The link only marks an alert as seen when its ticket is opened.",
        expert="Write-back on closure: not documented. Only the acknowledgment on creation is.")),
    _r("technician", "person", "Who is sent to repair it", (72, 2, 26, 11), dict(
        novice="The person who walks into the hall with a new disk. They go where the ticket sends them, even when the ticket is wrong.",
        standard="Whoever does the repair, working from the ticket. Drawn here, not a part.",
        expert="Field technician, working from the incident. Not part of the product.")),
    _r("help-desk", "list", "The help desk's tickets", (72, 19, 26, 33), dict(
        novice="The third list, and the one that people are sent out by. A green square is a ticket that says the same as the other lists. An orange one says something else. A dark one is a fault without a ticket.",
        standard="Tickets in ServiceNow, in the same order as the console's faults. Green agrees with the other lists, orange doesn't, dark has no ticket.",
        expert="ServiceNow incidents by consistency with OME and Dell: green yes, orange no, dark none."), grid=[8, 5]),
]

ANATOMY = IdeaAnatomy(
    id="omisnow", name="OpenManage Integration with ServiceNow", tagline="A link that writes a server's faults into the help desk's tickets",
    height=54, left_caption="Those who watch the servers", right_caption="Those who send somebody out",
    kind_labels={"machine": "server", "list": "lists, one square for each fault", "program": "the link", "setting": "settings of the link", "person": "people, not parts",
                 "missing": "not described by Dell"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="When something breaks in a server, several people write it down. The people who look after servers see it in their console. The help desk needs a ticket, which is a note that says what to repair. Dell "
               "keeps a note of its own when it sends a new part. After a week these notes no longer agree, and somebody goes looking for a disk that was changed days ago. This program copies the console's "
               "faults and Dell's cases into the help desk's tickets, every 15 minutes. It repairs nothing. It keeps people from repairing the wrong thing.",
        plain="A program inside the help desk's website. It turns faults from the server console, and cases from Dell, into tickets by itself. Without it, 10 of 40 faults read the same on all lists. With it, all 40 do. "
              "Somebody has to check that it is still connected.",
        standard="The OpenManage Integration with ServiceNow is an app inside the help desk system ServiceNow. Every 15 minutes it fetches alerts from OpenManage Enterprise and cases from Dell, and opens a ticket for each. "
                 "In this example 10 of 40 faults agree on all lists without it and 40 with it. People still close the tickets, and if the link's password runs out, new faults get none.",
        technical="A scoped ServiceNow app with connection profiles for OpenManage Enterprise and Services Connection. It creates incidents for critical and warning alerts, can acknowledge the alert, and syncs every 15 "
                  "minutes by default. Closing an incident is manual, and write-back to the console isn't documented.",
        expert="OME alerts and Dell cases to ServiceNow incidents, 15-minute sync, acknowledgment on creation, manual closure. Watch the credential."),
    stats=[Stat(label="Runs in", value="ServiceNow"), Stat(label="Reads from", value="OpenManage Enterprise, and Dell's cases"), Stat(label="Opens a ticket for", value="critical alerts and warnings"),
           Stat(label="Looks again", value="every 15 minutes by default"), Stat(label="Closes tickets", value="no, people do"), Stat(label="Guide read", value="version 2.3.0")],
)
