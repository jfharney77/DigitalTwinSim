"""One server, the file it writes, and twenty servers drawn twice: their settings and their data."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("model", "machine", "The model server", (2, 2, 21, 50), dict(
        novice="The one server that somebody sets up with care. All the others are to become like it.",
        standard="The server that is set by hand. Its iDRAC then writes the file.",
        expert="Golden server; exports its SCP through the iDRAC.")),
    _r("model-bios", "group", "BIOS", (4, 6, 17, 6), dict(
        novice="How the server starts and how it uses power.",
        standard="Settings for starting up, for power and for the processor.",
        expert="BIOS.Setup attributes."), parent="model"),
    _r("model-network", "group", "Network cards", (4, 14, 17, 6), dict(
        novice="How the server's network sockets work, and how fast they talk to the switch.",
        standard="Settings of the network cards. In a clone their addresses are left out, because no two servers may have the same.",
        expert="NIC attributes; I/O identity excluded in clone mode."), parent="model"),
    _r("model-idrac", "group", "iDRAC and alerts", (4, 22, 17, 6), dict(
        novice="A small computer inside the server that lets people manage it from their desk. It is also the part that writes and reads the file.",
        standard="The management computer in every server. It writes the file, reads it and applies it.",
        expert="BMC; runs export, preview and import jobs."), parent="model"),
    _r("model-disks", "group", "Disks: the RAID", (4, 34, 17, 16), dict(
        novice="How several disks are joined into one, so that one of them may break without harm.",
        standard="How the disks are joined into virtual disks. To join them anew is to erase them.",
        expert="Controller and virtual disk layout."), parent="model"),
    _r("file", "document", "The configuration profile", (30, 2, 23, 50), dict(
        novice="A file with all the settings in it. One server writes it and others read it. You can open it and cut parts out.",
        standard="The Server Configuration Profile, an XML or JSON file. Any part can be edited, taken out or left unused.",
        expert="SCP, XML or JSON.")),
    _r("part-bios", "document", "BIOS", (32, 6, 19, 6), dict(
        novice="The page of the file that says how the server starts.",
        standard="The part for the BIOS. A change here takes effect after a restart.",
        expert="BIOS section; needs a reboot."), parent="file"),
    _r("part-network", "document", "Network cards", (32, 14, 19, 6), dict(
        novice="The page about the network sockets, without the addresses.",
        standard="The part for the network cards, without their addresses in a clone.",
        expert="NIC section, identity commented out."), parent="file"),
    _r("part-idrac", "document", "iDRAC and alerts", (32, 22, 19, 6), dict(
        novice="The page about managing the server from afar.",
        standard="The part for the management computer. It takes effect without a restart.",
        expert="iDRAC and event filter section; no reboot."), parent="file"),
    _r("part-disks", "document", "Disks: the RAID", (32, 34, 19, 16), dict(
        novice="The page about the disks. It says: wipe them, then put them together like this. In orange it has just wiped somebody's data.",
        standard="The part for the disks. In a clone file it first resets the controller, which erases everything on it, and then builds the disks as on the model.",
        expert="RAID section. Clone mode: RAIDresetConfig=True, RAIDaction=CreateAuto."), parent="file"),
    _r("settings", "fleet", "Settings of the 20 servers", (60, 2, 23, 24), dict(
        novice="One square for each server. Green means its settings are like the model's, blue means they are different.",
        standard="The twenty servers and their settings. Green: like the model. Blue: different.",
        expert="Config state per server. Green compliant, blue drifted."), grid=[5, 4]),
    _r("data", "fleet", "Data on their disks", (60, 30, 23, 22), dict(
        novice="The same twenty servers once more, in the same order. Green means their data are there, dark means nothing was ever on them, and orange means the data are gone.",
        standard="The same twenty servers and what is on their disks. Green: data. Dark: still empty. Orange: erased.",
        expert="Data state per server. Green intact, dark never written, orange wiped."), grid=[5, 4]),
    _r("preview", "around", "Preview", (87, 2, 11, 11), dict(
        novice="A trial run. It checks whether the file suits a server and changes nothing. No page read for this twin says that it warns of lost data.",
        standard="Checks the file against a server without applying it and without a restart. Whether it warns that data would be lost wasn't found.",
        expert="SCP import preview: validation only, no reboot.")),
    _r("restart", "around", "Servers restarted", (87, 15, 11, 11), dict(
        novice="How many servers had to be switched off and on for this step.",
        standard="Not a part: how many servers restart in this step. Most settings need a restart.",
        expert="Count of host reboots in this step.")),
    _r("backup", "copy", "Backup of the data", (87, 30, 11, 22), dict(
        novice="A copy of the data, kept somewhere else. The configuration file is no backup. It holds settings and not one of your files.",
        standard="A copy of the data in another place. The profile holds settings only and brings no data back.",
        expert="Data backup, external to SCP.")),
]

ANATOMY = IdeaAnatomy(
    id="scp", name="iDRAC Server Configuration Profile", tagline="A file with all the settings of a server, for making others like it",
    height=54, left_caption="One server writes the file", right_caption="Twenty servers, drawn twice",
    kind_labels={"machine": "the model", "group": "its groups of settings", "document": "the file and its parts", "fleet": "the twenty servers", "around": "what goes with an import", "copy": "the backup"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A company often has many servers that should all be set the same way. Doing that by hand is slow, and they never come out quite equal. A Server Configuration Profile is a file in which one server writes down all of its settings. Other servers "
               "read it and become the same. For new servers that is wonderful. But the file also says how the disks are to be put together, and that starts with wiping them. On a new server nothing is lost. On one that has been working "
               "for months, everything on it is gone. The file can't tell the two apart. You have to.",
        plain="A file with all the settings of one server, for making others like it. It also says how the disks are put together, and applying that part wipes them. Good for new servers. For servers at work, cut that part out.",
        standard="A Server Configuration Profile holds a PowerEdge server's settings for BIOS, network cards, iDRAC and RAID. Written as a clone, it makes nineteen new servers like the first in one go. Applied in full to a server at work, it does the same and "
                 "erases the disks on the way, because the RAID part begins with a reset. For servers at work there should be a second file without that part.",
        technical="SCP export and import through the iDRAC, XML or JSON. Clone and replace exports set RAIDresetConfig=True and RAIDaction=CreateAuto. Import on a populated controller deletes its virtual disks. Use a component filter or a RAID-free template for "
                  "drift. Preview validates without applying.",
        expert="Declarative for config, destructive for RAID in clone mode. Scope the import on in-service hosts."),
    stats=[Stat(label="What is in it", value="BIOS, network cards, iDRAC, RAID, alerts"), Stat(label="Kinds", value="basic, clone, replacement"), Stat(label="Those that can erase", value="clone and replacement"),
           Stat(label="Form", value="XML or JSON, open to editing"), Stat(label="Passwords", value="only on request, as hashes"), Stat(label="Trial run", value="yes, changes nothing")],
)
