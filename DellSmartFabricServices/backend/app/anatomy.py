"""One rack, its two switches, and the settings between them and a person.

The product is a part of the switches' software, so the settings, the mode and the
lever are drawings of things one can't see.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, SERVERS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_SWITCH = dict(novice="One of two switches at the top of the rack. Servers are plugged into it, and it passes their data on. The two back each other up, and in the new mode they tell each other what they see.",
               standard="One of the two Dell switches of the rack, running Dell's OS10. In SmartFabric mode the pair finds and configures itself.",
               expert="PowerSwitch leaf on OS10, half of the VLT pair.")

REGIONS = [
    _r("person", "person", "A person at the keyboard", (2, 2, 17, 15), dict(
        novice="Whoever looks after the network. The number is how many settings they type on this day.",
        standard="The network administrator. The reading is what they type on the day of the step. Drawn here, not a part.",
        expert="Administrator, settings typed on this step's day.")),
    _r("commands", "rule", "Commands that work", (2, 22, 17, 12), dict(
        novice="What a person may type. In ordinary mode that is everything. In the new mode it is a short list: names, clocks, users, looking things up. For what Dell has foreseen the switches also have a web page.",
        standard="The commands the switch accepts. SmartFabric mode leaves a published list of them, mostly for names, clocks, users, logs and looking things up. Networks and ports are changed on a web page.",
        expert="CLI scope: full, or the SmartFabric subset. The rest is in the SFS UI, as far as it goes.")),
    _r("lever", "rule", "Back to ordinary mode", (2, 40, 17, 12.5), dict(
        novice="A command, drawn as a lever. It gives you back all commands, and it deletes all the settings that have been made.",
        standard="The command that ends SmartFabric mode. It deletes the configuration and restarts the switch.",
        expert="no smartfabric l3fabric, on each switch. Configuration lost, reload.")),
    _r("settings", "settings", "The rack's 500 settings, five to a square", (25, 2, 50, 21), dict(
        novice="Everything that has to be set before the rack works. Yellow squares were made by the switches, blue ones were typed by a person, and an orange one is wanted but can't be made.",
        standard="All settings of the rack, five to a square. Yellow is made by the switches, blue is typed, orange is wanted and not possible.",
        expert="500 settings, 5 per cell: yellow automated, blue typed, orange unsupported."), grid=[20, 5]),
    _r("switch-1", "net-box", "Switch 1", (25, 29, 21, 8.5), _SWITCH),
    _r("switch-2", "net-box", "Switch 2", (54, 29, 21, 8.5), _SWITCH),
    _r("servers", "machine", "Eight servers", (25, 43.5, 50, 9), dict(
        novice="The computers in the rack. They are VxRail machines, a kind that these switches know.",
        standard="Eight VxRail servers, which the switches recognise when they are plugged in.",
        expert="8 VxRail nodes, auto-discovered over LLDP."), grid=[SERVERS, 1]),
    _r("mode", "rule", "How they are set up", (81, 2, 17, 15), dict(
        novice="A switch can work in one of two ways. Either a person sets everything, or the switches do it themselves.",
        standard="The mode both switches run in: ordinary, which Dell calls Full Switch mode, or SmartFabric mode.",
        expert="Full Switch mode or SmartFabric mode (L3 fabric).")),
    _r("own-switch", "net-box", "A small switch of its own", (81, 29, 17, 8.5), dict(
        novice="A simple extra switch for the old device alone. A person can set everything on it. It isn't there at the start.",
        standard="A small ordinary switch between the old device and the rack, set up by hand.",
        expert="Small switch in ordinary mode, isolating the legacy device.")),
    _r("old-device", "old", "An old telephone system", (81, 43.5, 17, 9), dict(
        novice="A machine from 2009 that wants to be connected in its own way. The switches have never heard of it.",
        standard="A telephone system from 2009 that needs five settings unlike the others.",
        expert="Legacy PBX needing 5 port settings outside the SFS model.")),
]

ANATOMY = IdeaAnatomy(
    id="sfs", name="SmartFabric Services", tagline="Software in Dell's switches that sets up a rack's network by itself",
    height=54.5, left_caption="What a person can do", right_caption="What the switches don't know",
    kind_labels={"person": "a person, not a part", "rule": "modes and commands", "settings": "settings", "net-box": "switches", "machine": "servers", "old": "an old device"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Computers in a rack are plugged into network switches, and the switches have to be told hundreds of small things before the network works. Usually a person types them. SmartFabric Services is software in Dell's "
               "switches that does it for you. The switches find each other, see which servers are there and set themselves. When a server is replaced, nobody has to do anything. In return you can no longer type most commands. If you "
               "need something Dell hasn't thought of, you either switch it all off and start again, or keep that thing outside.",
        plain="Dell's switches can set up a rack's network by themselves, 495 of 500 settings in this example. In return most commands are switched off. For something unusual, give it a small switch of its own.",
        standard="SmartFabric Services runs in Dell switches with OS10. By Dell's claim for VxRail it does over 99% of the steps, and one step per switch is left. A replaced server is recognised and set up without typing. "
                 "The price is that only a short list of commands still works. Turning the mode off brings the others back and deletes all settings.",
        technical="OS10 personality for leaf and spine fabrics, up to 20 switches and 8 racks. LLDP discovery, automatic onboarding of VxRail and PowerStore, static onboarding for others. CLI restricted to global management "
                  "and monitoring; exit deletes the configuration and reloads.",
        expert="SFS L3 fabric on OS10: over 99% automated, CLI subset, destructive exit. Isolate what doesn't fit."),
    stats=[Stat(label="Runs in", value="Dell switches with OS10"), Stat(label="Made by itself", value="over 99% of the steps, by Dell's claim"), Stat(label="Left to do", value="one step for each switch"),
           Stat(label="Commands left", value="a published short list"), Stat(label="Largest fabric", value="20 switches, 8 racks"), Stat(label="Turning it off", value="deletes the settings")],
)
