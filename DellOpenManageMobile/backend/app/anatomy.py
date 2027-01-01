"""Twenty servers, one of them close up, and the three ways to its small computer.

The aisle is on the left with the phone and the trolley; the network and the desk
far away are on the right. All ways end at the small computer inside the server.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("rack", "rack", "Row of 20 servers", (2, 2, 17, 50), dict(
        novice="Twenty servers, one above the other, one strip each. The colour says how a person can reach the small computer inside: blue over the network, yellow with a phone "
               "in front of it, grey only with a cable.",
        standard="One strip for each server, coloured by the easiest way left to reach it. Blue: over the network. Yellow: by phone from the aisle. Grey: only with a cable.",
        expert="20 hosts by access path. Blue OOB, yellow Quick Sync, grey crash cart."), grid=[1, 20]),
    _r("phone", "phone", "Phone with the app", (24, 6, 17, 14), dict(
        novice="An ordinary phone with Dell's app OpenManage Mobile on it. It has to be held close to the server, and whoever holds it needs the server's password to change "
               "anything.",
        standard="An ordinary phone or tablet with OpenManage Mobile. At the server it can set the address and password, read the log, work the power button and show the screen. "
                 "The same app can also reach servers over the network.",
        expert="OpenManage Mobile on Android or iOS, over Quick Sync 2 here.")),
    _r("reach", "distance", "How far the radio carries", (24, 23, 17, 12), dict(
        novice="A scale drawn for this page, not a part. Empty means the radio is asleep. A little yellow means one metre, about an arm's length. Full means ten metres.",
        standard="A scale from 0 to 10 metres, drawn here and not a part. Asleep it carries nowhere, awake about one metre, and about ten after someone has signed in.",
        expert="BLE range scale: 0 asleep, about 1 m before and 10 m after authentication."), gauge="right"),
    _r("trolley", "trolley", "Trolley with a screen", (24, 38, 17, 14), dict(
        novice="A small cart with a screen and a keyboard on it. It is rolled to a server and plugged in. It always works, and it is always in another room.",
        standard="The old way: a screen and a keyboard on wheels, or a laptop with a cable. It needs no radio and no network, and it serves one server at a time.",
        expert="Crash cart, or a laptop on the front service port.")),
    _r("server", "server", "One of the servers, close up", (48, 2, 34, 50), dict(
        novice="One server drawn large. On its left is the front, where a person stands in the aisle. On its right is the back, where the network cable goes in.",
        standard="One server from the row, front on the left and back on the right. All three ways lead to the same small computer inside.",
        expert="One host, front left, rear right.")),
    _r("radio", "radio", "Radio", (50, 6, 13, 14), dict(
        novice="A small radio in the server's front panel, called Quick Sync 2. It is asleep nearly all of its life. It is an extra: whoever does not order it does not have it.",
        standard="The Quick Sync 2 module in the front panel. Bluetooth for small things, and Wi-Fi started only for large ones such as the screen. It is chosen when the server is "
                 "ordered.",
        expert="Quick Sync 2 module: BLE, on-demand Wi-Fi. Order-time option."), parent="server"),
    _r("button", "button", "Button with a lamp", (50, 23, 13, 12), dict(
        novice="The button that wakes the radio. Someone has to stand there and press it. The lamp in it turns white when the radio is ready.",
        standard="Wakes the radio and puts it to sleep again. Steady white means ready. Five blinks and dark means the owner has disabled it.",
        expert="Activation button with status LED."), parent="server"),
    _r("sockets", "socket", "Sockets at the front", (50, 38, 13, 13), dict(
        novice="Sockets for a screen, a keyboard and a service cable. This is where the trolley is plugged in.",
        standard="Video, USB and the service port, for a screen and keyboard or a laptop with a cable. Which ones sit at the front differs by server.",
        expert="VGA or Mini-DisplayPort, USB, iDRAC Direct."), parent="server"),
    _r("small-computer", "idrac", "Small computer, iDRAC", (68, 6, 12, 45), dict(
        novice="A little computer inside the server that looks after it. It runs as long as the server has electricity, even when the server is switched off. Whoever reaches it can "
               "look after the server.",
        standard="The iDRAC. It runs on standby power, keeps the log and controls the server. The network, the radio and the sockets are three ways to the same thing.",
        expert="iDRAC9 or iDRAC10. Common endpoint of every path here."), parent="server"),
    _r("network-box", "switch", "Network box", (87, 6, 11, 14), dict(
        novice="The box that joins all the small computers to the desk far away. When it breaks, the servers go on working, but nobody at the desk can see them.",
        standard="The switch of the management network, separate from the one that carries the servers' work.",
        expert="OOB management switch.")),
    _r("desk", "desk", "Desk far away", (87, 25, 11, 11), dict(
        novice="A person at a desk, perhaps in another city, who looks after the servers over the network.",
        standard="Where the servers are looked after on every ordinary day.",
        expert="Remote admin, NOC.")),
    _r("setting", "lock", "Phone may", (87, 40, 11, 12), dict(
        novice="What the owner lets a phone do at this server: read and change things, only read, or nothing at all.",
        standard="The owner's setting for the radio: read and write, read only, or disabled. A second setting decides whether reading needs a password as well.",
        expert="Quick Sync access: read-write, read-only, disabled; plus read authentication.")),
]

ANATOMY = IdeaAnatomy(
    id="openmanage-mobile", name="OpenManage Mobile", tagline="A phone app that speaks to a server through a short-range radio in its front",
    height=54, left_caption="In the aisle", right_caption="Far away",
    kind_labels={"rack": "all the servers", "phone": "the phone", "distance": "a scale, not a part", "trolley": "the old way", "server": "a server", "radio": "radio",
                 "button": "button and lamp", "socket": "sockets", "idrac": "small computer inside", "switch": "management network", "desk": "the person far away",
                 "lock": "the owner's setting"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A server can be looked after from far away, because it has a small second computer inside that answers over the network. A brand-new server is on no network yet, so "
               "somebody has to walk up to it, usually with a screen and a keyboard on a trolley. Dell sells a small radio for the front of the server instead. It sleeps until "
               "somebody presses a button, and then a phone held about a metre away can give the server its address. The radio also helps when the network breaks. It has to be "
               "ordered with the server.",
        plain="An app and a small radio in the server's front. Press a button, hold a phone about a metre away, and you can give a new server its address or read what is wrong, "
              "with no network and no trolley. The radio is an extra that has to be ordered.",
        standard="OpenManage Mobile speaks to a server's iDRAC through Quick Sync 2, a radio in the front panel. A button wakes it, and it carries about one metre until someone "
                 "signs in. That reaches servers that have no address yet, and servers whose management network has failed. It is ordered with the server, and it is one more door "
                 "for the owner to guard.",
        technical="Quick Sync 2 module: button-activated BLE, about 1 m before and 10 m after authentication, Wi-Fi on demand. Read-write, read-only or disabled. OpenManage Mobile "
                  "5.0 and later supports iDRAC9 and iDRAC10.",
        expert="OMM over Quick Sync 2: iDRAC access at the rack with no OOB network. Presence-gated, order-time option, policy-lockable."),
    stats=[Stat(label="Radio carries, before signing in", value="About 1 m"), Stat(label="After signing in", value="About 10 m"),
           Stat(label="Falls asleep", value="After 2 to 60 minutes unused"), Stat(label="Woken by", value="A button on the server"),
           Stat(label="Ordered", value="With the server, as an extra"), Stat(label="App works with", value="iDRAC9 and iDRAC10, from version 5.0")],
)
