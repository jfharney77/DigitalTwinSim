"""A road with two lanes, above and below, and one way out between them for the doubles of both."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, LANES, LINE_GBPS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("office", "end", "The office", (2, 2, 13, 50), dict(
        novice="The people at one end of the line. They ask the servers for things and get answers. They notice nothing of the copying.",
        standard="One end of the line that is being watched. The copying doesn't touch what it sends and gets.",
        expert="Source-side hosts.")),
    _r("lane-in", "lane", "To the servers (incoming), one square for each Gb/s", (21, 2, 58, 11), dict(
        novice="One half of the road. Everything the office sends to the servers runs here, up to 10 gigabits a second. The switch calls it incoming.",
        standard="The direction from the office to the servers, up to 10 Gb/s. On the watched port it is the incoming traffic, rx.",
        expert="rx of the mirrored port, 10G."), grid=[LINE_GBPS, 1]),
    _r("lane-out", "lane", "Back to the office (outgoing), one square for each Gb/s", (21, 41, 58, 11), dict(
        novice="The other half of the road. The servers' answers run here at the same time, up to 10 gigabits a second.",
        standard="The direction back to the office, up to 10 Gb/s at the same time. On the watched port it is the outgoing traffic, tx.",
        expert="tx of the mirrored port, 10G."), grid=[LINE_GBPS, 1]),
    _r("servers", "end", "The servers", (85, 2, 13, 50), dict(
        novice="The computers at the other end of the line. They get every packet, whatever happens to the copies.",
        standard="The other end of the line. Every packet arrives here, whatever becomes of its copy.",
        expert="Far-side hosts.")),
    _r("direction", "setting", "What is copied", (21, 18, 11, 18), dict(
        novice="A setting of the switch with three choices: both lanes, only what comes in, or only what goes out.",
        standard="The direction set for the copy: both, incoming or outgoing.",
        expert="Session source direction: both, rx, tx.")),
    _r("copy-port", "port", "The one way out for the copies", (37, 18, 13, 18), dict(
        novice="The socket of the switch where the doubles leave. They come from both lanes, and here they all go the same way, to the writer. What doesn't fit falls off.",
        standard="The destination port. The copies from both directions leave here, in one direction. It carries nothing else, and no address may be set on it.",
        expert="Mirror destination port, egress only."), gauge="up"),
    _r("recording", "book", "The recording", (56, 18, 23, 10.5), dict(
        novice="What the listening computer has written down. Yellow is there. Orange is a hole. A hole looks exactly like a packet that the network lost, and the reader can't tell one from the other.",
        standard="What the recorder received, in squares of 1 Gb/s: yellow for what is there, orange for what was dropped on the way. In the file a dropped copy looks like a lost packet.",
        expert="Capture: received, missing. Mirror drops are indistinguishable from link loss."), grid=[LINE_GBPS * LANES, 1]),
    _r("dropped", "basket", "Copies that fell off", (56, 31, 23, 5), dict(
        novice="A count, not a part. It says how much of the copy found no room in the socket and was thrown away.",
        standard="Drawn here, not a part: copies for which the port had no room. They are thrown away.",
        expert="Mirror drops at the destination port.")),
]

ANATOMY = IdeaAnatomy(
    id="port-mirroring", name="PowerSwitch port mirroring", tagline="A setting that sends a double of everything on one line to a second socket",
    height=54, left_caption="One end of the line", right_caption="The other end",
    kind_labels={"end": "the two ends of the line", "lane": "the line, one lane each way", "setting": "a setting of the switch", "port": "the port for the copies", "book": "the recording", "basket": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A switch is the box that connects computers. It can send a double of everything that passes one socket out of another, where a computer writes it down. People use this to look for trouble. There is a catch. A line works like a road with two "
               "lanes, one there and one back, and the doubles of both lanes have to leave by one lane. As long as the road is less than half full, that works. When it gets busy, doubles are thrown away. The recording then has holes, and they look like a fault in the "
               "network, which is fine.",
        plain="A switch can copy everything on one line to a second socket. But a line has two directions and the copy has one way out. Above half load the copy has holes, and the line itself has none.",
        standard="Port mirroring sends a copy of all traffic on one port out of another. A line of 10 Gb/s carries 10 in each direction, so its copy can need 20. A port of the same speed is enough only up to half load. Beyond that copies are dropped, and the recording "
                 "shows losses that never happened on the line. The ways out are to copy one direction or to keep a faster port free.",
        technical="A local monitor session copies rx, tx or both of its sources to one destination port. Both directions of a full-duplex link need twice the line rate. Excess copies are discarded at the destination, and the original packets are switched as usual.",
        expert="SPAN both on a full-duplex link oversubscribes an equal-speed destination above 50% load. Drops hit the capture only."),
    stats=[Stat(label="Can be copied", value="incoming, outgoing or both"), Stat(label="Port for the copies", value="one for each session, used for nothing else"), Stat(label="A line of 10 Gb/s needs", value="20 Gb/s for a full copy"),
           Stat(label="Same speed is enough", value="up to half load"), Stat(label="Take care", value="S4100 models in a VLT pair")],
)
