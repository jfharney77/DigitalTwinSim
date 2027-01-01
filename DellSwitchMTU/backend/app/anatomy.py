"""A server, two switches drawn as bridges, a storage box, and two bells to ring."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_SWITCH = dict(novice="A box that passes on what comes through the network. The line across the bar is the largest packet that it lets through, like the height of a bridge. The bar is the packet that comes along. If the bar is taller than the "
                      "line, it turns orange, and the packet is gone. The switch doesn't cut it and doesn't send it back.",
               standard="One of the two switches, drawn as a bridge. The line is the largest packet its ports let through, in bytes, and the bar is the packet that comes along. Orange means that it is too tall and gets dropped.",
               expert="ToR switch, port MTU against frame size. No fragmentation.")

REGIONS = [
    _r("server", "sender", "The server", (2, 2, 13, 54), dict(
        novice="It wants to write a file into the storage box. Somebody has set how large its packets are, and it has no way of knowing how much the switches let through.",
        standard="The server that writes the file. Its packet size is a setting of its own, made without asking the switches.",
        expert="iSCSI initiator, host-side MTU.")),
    _r("switch-1", "bridge", "Switch 1", (21, 2, 25, 26), _SWITCH),
    _r("switch-2", "bridge", "Switch 2", (21, 30, 25, 26), _SWITCH),
    _r("array", "target", "The storage box, 20 MB a square", (52, 2, 28, 54), dict(
        novice="This is where the file should end up. Each square stands for 20 MB of it. Yellow came in large packets, blue in small ones. Orange should be there and never came.",
        standard="The storage array, as fifty squares of 20 MB. Yellow arrived in large packets, blue in small ones, and orange never arrived.",
        expert="iSCSI target: 50 × 20 MB."), grid=[5, 10]),
    _r("small-ping", "test", "Small ping", (85, 2, 13, 16.5), dict(
        novice="A ping is a tiny packet that says: please answer. Anybody can send one, and it's the first thing that everybody tries. It is so small that it passes under every bridge. So its answer says nothing about large packets.",
        standard="The test that everybody tries first. At 60 bytes in this story it passes every switch, whatever is set there, so it says that the way exists and nothing about its height.",
        expert="Default-size ICMP echo.")),
    _r("large-ping", "test", "Large ping", (85, 21, 13, 16), dict(
        novice="A ping as large as the packets of the file, with the order that nobody may cut it. If it comes back, large packets get through. Hardly anybody thinks of it before the second day.",
        standard="A ping of 8,972 bytes that must not be cut, 9,000 with its heads. Only this one tests what the file needs.",
        expert="ICMP echo with DF set, payload 8,972.")),
    _r("packets", "count", "Packets for the file", (85, 39.5, 13, 16.5), dict(
        novice="A count, not a part. It says how many parcels the file is cut into. Each of them has to be packed at one end and unpacked at the other.",
        standard="Drawn here, not a part: how many packets the 1,000 MB take at the size the server uses.",
        expert="Packet count at the current MSS.")),
]

ANATOMY = IdeaAnatomy(
    id="switch-mtu", name="PowerSwitch MTU", tagline="The setting for the largest packet that a switch lets through",
    height=58, left_caption="Sends the file", right_caption="What somebody can test and count",
    kind_labels={"sender": "the server", "bridge": "the switches", "target": "the storage box", "test": "tests that somebody can make", "count": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="What goes through a network is cut into packets, and every switch has a largest size that it lets through. Storage uses packets six times as large as usual, which saves much work. But then every switch on the way has to allow it. "
               "If one is forgotten, it drops the large packets and lets the small ones pass, and it tells nobody. The server finds its storage, signs in and sees its disk, because all of that is small. Only a file gets stuck. Whoever "
               "tests with an ordinary ping is told that all is well, for a ping is small too.",
        plain="A switch lets packets through up to a certain size and drops larger ones without telling the sender. If one switch on the way is set too low, every small test works and every large file gets stuck. A large ping finds it.",
        standard="The MTU of a switch port is the largest packet it lets through. On Dell's OS10 that was 1,532 bytes unless somebody set it, and since release 10.5.4.4 it is 9,216. Storage likes packets of 9,000, which takes only a sixth as "
                 "many. One older switch that nobody set is then enough: it drops them, and everything small still works. The test that finds it is a ping of 8,972 bytes that must not be cut.",
        technical="OS10 port MTU defaults to 9,216 from 10.5.4.4 and to 1,532 before. Oversized frames are dropped, and most PowerSwitch models don't fragment. A VLAN takes the lowest MTU among itself and its members. Path MTU is the minimum "
                  "along the way and has to be verified with a DF ping of MTU minus 28.",
        expert="Layer 2 MTU blackhole. Check with DF and 8,972, set 9,216 on every hop, and recheck after each swap."),
    stats=[Stat(label="OS10 before 10.5.4.4", value="1,532 bytes, unless set"), Stat(label="Since 10.5.4.4", value="9,216 bytes, unless set"), Stat(label="Larger packets", value="are dropped"),
           Stat(label="Cutting into pieces", value="not on most of these switches"), Stat(label="Ping that tests 9,000", value="8,972 bytes, must not be cut"), Stat(label="Packets for 1,000 MB", value="111,608 or 684,932")],
)
