"""Three kinds of devices, the switch with its shut sockets, and the server that knows who may in."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("laptops", "thing", "70 company laptops", (2, 2, 25, 21), dict(
        novice="One square for each laptop of the company. Each has a small program and a certificate, a digital identity card, so it can say who it is.",
        standard="70 laptops with a sign-in program and a certificate. 62 answer after two seconds, and eight take 40 seconds to start, as an example.",
        expert="70 dot1x supplicants; 8 start slowly."), grid=[10, 7]),
    _r("silent", "thing", "25 printers and cameras", (2, 27, 25, 15), dict(
        novice="Printers, cameras and other things that hang on the network and have no program for this question. They aren't dangerous, and they can't answer.",
        standard="25 devices without a sign-in program. They can only be known by their address, which has been put on the server's list.",
        expert="25 headless hosts, MAB only."), grid=[5, 5]),
    _r("strangers", "thing", "5 that nobody knows", (2, 46, 25, 9), dict(
        novice="Five things that somebody has plugged in and that don't belong to the company. They don't answer, and their numbers are on no list.",
        standard="Five devices that don't belong here. They don't answer, and their addresses aren't on the list.",
        expert="5 unknown MACs."), grid=[5, 1]),
    _r("switch", "switch", "The switch", (33, 2, 31, 53), dict(
        novice="The box that all the sockets of the office lead to. It opens and shuts each socket by itself. It asks the questions and passes on the answers, but it doesn't know which ones are right.",
        standard="A PowerSwitch with 802.1X turned on. It opens a socket only when the sign-in server has said yes to the device on it.",
        expert="Authenticator, N-Series in the example.")),
    _r("door-laptops", "barrier", "Laptop sockets", (35, 6.5, 13, 12), dict(
        novice="The barriers in front of the laptops. Shut means that nothing gets through but the answer to the question.",
        standard="The sockets with laptops on them. A shut one passes the sign-in and nothing else.",
        expert="Port state, supplicant ports."), parent="switch"),
    _r("door-silent", "barrier", "Printer sockets", (35, 28.5, 13, 12), dict(
        novice="The barriers in front of the printers and cameras. They go up only when the switch has given up waiting and has found the device's number on the list.",
        standard="The sockets with printers and cameras. They open after the wait, when the address is on the list.",
        expert="Port state, MAB ports."), parent="switch"),
    _r("door-strangers", "barrier", "Other sockets", (35, 44.5, 13, 9), dict(
        novice="The barriers in front of the five strangers. They stay down.",
        standard="The sockets with strangers on them. Neither an answer nor the list opens them.",
        expert="Port state, unknown hosts."), parent="switch"),
    _r("question", "rule", "The question", (50, 6.5, 12, 12), dict(
        novice="What the switch says to every newcomer, over and over until somebody answers or the time is up.",
        standard="The switch's request for an identity. It is repeated until an answer comes or the wait is over.",
        expert="EAP-Request/Identity."), parent="switch"),
    _r("wait", "rule", "Waited so far", (50, 21, 12, 32.5), dict(
        novice="A clock in the switch. When it has run for 90 seconds, drawn here as a full column, the switch stops waiting for an answer and looks at the number of the device.",
        standard="The switch's timer for silent devices. The full height is the 90 seconds of an N3048P. Its owner could set it to 10. In the switch the setting is called guest-vlan-period.",
        expert="dot1x timeout guest-vlan-period; 90 s as found, full scale."), parent="switch", gauge="up"),
    _r("server", "cellar", "Sign-in server in the cellar", (71, 2, 27, 16), dict(
        novice="The one computer that knows who belongs here. The switch asks it about every device. If it is off, nobody can say yes.",
        standard="The RADIUS server. It checks the certificates of the laptops and says yes or no. Every new device depends on it.",
        expert="RADIUS, single point of failure for authorization.")),
    _r("addresses", "cellar", "Its list of addresses", (71, 22, 27, 13), dict(
        novice="A list with the numbers of all printers and cameras that belong to the company. Somebody has to keep it up to date whenever a new printer comes.",
        standard="The addresses of devices that can't sign in. Every new printer has to be entered here first.",
        expert="MAB allow list.")),
    _r("second-server", "cellar", "A second server", (71, 39, 27, 16), dict(
        novice="There is none in this story. If there were one, the switch would ask it whenever the first one doesn't answer.",
        standard="Not there in this story. A switch asks it when the first one is silent, if it has been set up.",
        expert="Secondary RADIUS, not configured here.")),
]

ANATOMY = IdeaAnatomy(
    id="port-sign-in", name="PowerSwitch 802.1X", tagline="A switch that lets nobody in before they have said who they are",
    height=57, left_caption="Devices in the office", right_caption="The cellar",
    kind_labels={"thing": "devices, one square each", "switch": "the switch", "barrier": "sockets of the switch", "rule": "how the switch asks", "cellar": "sign-in server"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A switch is the box behind all the network sockets of an office. It can be told to let nobody in before asking who they are. A company laptop can answer, with a digital identity card, and is in after a "
               "few seconds. A printer can't. The switch doesn't know that. It waits, a minute and a half on one of Dell's office switches, and only then looks whether the printer's number is on a list. All the right "
               "answers are kept on one computer. If that one is down, nobody new gets in at all.",
        plain="The switch asks every device who it is before it may use the network. Laptops answer at once. Printers can't, so the switch waits up to 90 seconds and then looks up their number on a list. If the "
              "server with the answers is down, everybody stays out.",
        standard="With 802.1X a socket is shut until the device on it has signed in at a RADIUS server. Devices that can't are let in by their address, but only after a wait, 90 seconds on an N3048P. A shorter wait brings "
                 "the printers in sooner and takes slow laptops for printers. And everything hangs on the server: if it doesn't answer and there is no second one, nobody gets in.",
        technical="802.1X with MAC authentication bypass on OS6. The fallback fires after dot1x timeout guest-vlan-period, 90 s as found on an N3048P and hidden from the normal running config. RADIUS only; a secondary "
                  "server is used if configured. No server-dead action on the N3048P with 6.5.4.18.",
        expert="dot1x plus MAB: guest-vlan-period of 90 s delays headless hosts; RADIUS is the single point of failure."),
    stats=[Stat(label="Before signing in", value="nothing gets through"), Stat(label="Who decides", value="a RADIUS server"), Stat(label="Wait for silent devices", value="90 seconds on an N3048P"),
           Stat(label="Setting", value="guest-vlan-period"), Stat(label="Silent devices", value="let in by their address, if it is listed"), Stat(label="First server down", value="a second is asked, if there is one")],
)
