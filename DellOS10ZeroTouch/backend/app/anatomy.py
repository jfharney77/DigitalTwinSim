"""Forty switches on the left, the network in the middle, and everybody who may answer on the right."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("switches", "switches", "40 new switches", (2, 2, 40, 35), dict(
        novice="The boxes that all the computers in the hall will be plugged into. One square is one switch. Yellow is asking, green is set up as it should be, and orange is not: "
               "it has wrong settings, or it has given up and has none.",
        standard="Forty PowerSwitch units with OS10 from the factory, one to a square. Yellow asks, green is as planned, orange is not, because it is set up wrongly or has given up.",
        expert="40 OS10 switches. Yellow in ZTD, green provisioned, orange misprovisioned or exited."), grid=[8, 5]),
    _r("five-minutes", "clock", "Five minutes to get an answer", (2, 41, 18.5, 13), dict(
        novice="A new switch does not ask for ever. If nobody has told it within five minutes where its instructions are, it stops and waits for a person. The level is the time that has "
               "gone by.",
        standard="The time limit in the switch. Without an answer that names a script it gives up after five minutes. The level shows the time gone by.",
        expert="ZTD exits 5 min after boot without option 240."), gauge="right"),
    _r("person", "person", "Somebody with a cable", (23.5, 41, 18.5, 13), dict(
        novice="The person who used to go from switch to switch with a laptop and type for a quarter of an hour at each. Drawn here to show when they are needed.",
        standard="The usual way: a laptop, a console cable, and 15 minutes at each switch. Not a part of the feature.",
        expert="Console provisioning, 15 min a switch. Shown for comparison.")),
    _r("network", "network", "The network", (49, 2, 9, 52), dict(
        novice="The cables between the switches and everything else. A question goes to everybody who is connected, and anybody who is connected can answer.",
        standard="The network that the question goes out on. It reaches every device on it, and any of them can reply.",
        expert="The broadcast domain. Any host on it can offer.")),
    _r("address-server", "server", "Address server (DHCP)", (65, 2, 33, 11), dict(
        novice="The computer that gives an address to everything that is plugged in. Most networks have one already. For this purpose it needs one line more, which says where the "
               "instructions are.",
        standard="The DHCP server. Besides an address it must give option 240, the place of the script. Without that line nothing happens.",
        expert="DHCPv4 with option 240 = script URL.")),
    _r("file-server", "server", "File server: the script and its files", (65, 17, 33, 20), dict(
        novice="The computer with the sheet of instructions, called a script, and with the things the sheet mentions. Every switch gets the same ones.",
        standard="Holds the script and up to three files that it names. The script must name at least one, or the run fails.",
        expert="HTTP for the script; HTTP, FTP, SFTP or TFTP for the files.")),
    _r("system-file", "file", "System", (66.2, 21, 9.6, 14.8), dict(
        novice="A newer version of the software that runs the switch. It can be left out if the switch already has the right one.",
        standard="An OS10 version to install, if the switch should have another than the one it came with.",
        expert="IMG_FILE."), parent="file-server"),
    _r("settings-file", "file", "Settings", (76.7, 21, 9.6, 14.8), dict(
        novice="The list of settings, written by a person. This is where a wrong digit does its damage, because every switch reads the same list.",
        standard="A list of settings as one would type them. All switches that are given this file get the same ones, right or wrong.",
        expert="CLI_CONFIG_FILE."), parent="file-server"),
    _r("last-program", "file", "Last program", (87.2, 21, 9.6, 14.8), dict(
        novice="A small program that the switch runs when everything else is finished, for example to report that it is ready.",
        standard="A program that runs at the end, for instance to report to the network's keeper.",
        expert="POST_SCRIPT_FILE."), parent="file-server"),
    _r("laptop", "stranger", "Somebody's laptop", (65, 41, 33, 13), dict(
        novice="A computer that does not belong here. It answers the switches' question as the real servers do, and the switches can't tell the difference.",
        standard="A device on the same network that also gives out addresses and names a script of its own. Not a part of the feature, and what makes it risky.",
        expert="Rogue DHCP server with its own option 240.")),
]

ANATOMY = IdeaAnatomy(
    id="os10-ztd", name="SmartFabric OS10 Zero-Touch Deployment", tagline="A way for new network switches to set themselves up",
    height=56, left_caption="Those who ask", right_caption="Those who answer",
    kind_labels={"switches": "switches", "clock": "a time limit", "person": "a person, not a part", "network": "network", "server": "servers", "file": "files",
                 "stranger": "not invited"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A network switch is a box that computers are plugged into. A new one has to be told what to do, and normally a person types that in, switch by switch. With Dell's "
               "zero-touch deployment the new switch asks the network by itself. A server answers with a sheet of instructions, and the switch follows it. That saves days when there are "
               "many switches. It also means that a mistake on the sheet lands in all of them, and that a switch will follow a stranger's sheet just as willingly.",
        plain="New switches ask the network for their settings and follow the answer. Forty can do it at once with nobody there. A mistake in the answer reaches all forty, and a stranger "
              "can answer too.",
        standard="A new switch with Dell's OS10 asks the network for an address and a script on its first start, and sets itself up from the files the script names. Forty switches do it at "
                 "once, where typing takes ten hours. All get the same file, right or wrong. No check of who is answering was found in the guide pages read, and a government rule wants it off "
                 "in a network that is in use.",
        technical="On first boot OS10 runs a DHCPv4 client on all ports and expects option 240 with a script URL within five minutes. The script names an image, a CLI batch file and a "
                  "post-script. One reboot at most. reload ztd wipes the startup configuration and repeats it. STIG V-269885 requires it disabled in operation.",
        expert="ZTD: DHCP option 240, script, image + CLI batch + post-script, 5 min timeout, IPv4 only. Unauthenticated as far as documented; disable in production."),
    stats=[Stat(label="Starts", value="by itself, on a new switch's first start"), Stat(label="Needs", value="option 240 in the address server"), Stat(label="Gives up", value="after 5 minutes"),
           Stat(label="Restarts", value="1 at most"), Stat(label="Network", value="IPv4 only"), Stat(label="By hand", value="10 hours for 40 switches")],
)
