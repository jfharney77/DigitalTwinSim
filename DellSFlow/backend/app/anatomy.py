"""sFlow drawn: a broad stream of packets, a hand that takes one of 32,768, and the answer that grows from it."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import COLUMNS, ROWS
from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("full-copy", "copy", "If everything were copied", (2, 2, 15, 27), dict(
        novice="The other way to know everything: a second line as thick as the first. It is drawn here to compare.",
        standard="Drawn to compare. A copy of the whole line needs another port of the same speed and a computer that keeps up with it.",
        expert="Port mirror for comparison: full line rate.")),
    _r("counter", "count", "Packets that went by", (21, 2, 33, 12), dict(
        novice="How many packets have passed since sFlow was turned on. Drawn here and not a part.",
        standard="A count of what passed the switch in the meantime. Drawn here to compare with the number of samples.",
        expert="Total packets in the window.")),
    _r("taker", "sampler", "The switch takes", (21, 18, 15, 11), dict(
        novice="Inside the switch, one packet in 32,768 is picked. Nothing is held up: the packet is read in passing and goes on.",
        standard="The sampler in the switch. It lets 32,767 packets pass on average and notes the next. No packet is delayed or dropped for it.",
        expert="Sampler, 1:32,768 by default on OS10, 4,096 to 65,535.")),
    _r("strip", "sampler", "It cuts off", (40, 18, 14, 11), dict(
        novice="Only the front of the packet is sent on. It says who sent it, to whom, and for what service, as the outside of an envelope does.",
        standard="The first 128 bytes: the addresses and the kind of service, with a little of the content behind them.",
        expert="Header truncation, 128 bytes by default, 64 to 256.")),
    _r("collector", "computer", "Collecting computer", (58, 2, 14, 27), dict(
        novice="A computer somewhere in the network that receives the strips and adds them up. Without it the switch talks to nobody.",
        standard="The collector. It counts the samples and works out the shares. A switch can send to two of them. The program for it isn't part of the switch.",
        expert="sFlow collector, up to two, UDP 6343.")),
    _r("answer", "result", "The answer", (76, 2, 22, 27), dict(
        novice="A hundred squares for all the traffic. Yellow is surely backup, blue is surely something else. The dark ones could be either.",
        standard="100 squares, one for each percent. Yellow: backup for certain. Blue: something else for certain. Dark: inside the error.",
        expert="Share with its 95% interval."), grid=[10, 10]),
    _r("senders", "ends", "Servers that send", (2, 32, 13, 11), dict(
        novice="The computers whose packets fill the line. One of them does the nightly backup.",
        standard="Everybody who sends over this line, the backup server among them.", expert="Traffic sources.")),
    _r("stranger", "ends", "A stranger", (2, 46, 13, 9), dict(
        novice="Somebody who sends very little, and only once.",
        standard="A visitor with 20 packets. On most steps there is nobody.", expert="20-packet flow.")),
    _r("stream", "traffic", "Packets passing through the switch", (20, 33, 61, 21), dict(
        novice="A small piece of the stream, 320 packets. Yellow is backup, blue is the rest. The green one is being looked at. To draw the true number that goes by for each green one, the picture would need to be a hundred times as large.",
        standard="A cut-out of 320 packets, seven in ten of them backup. Green is the one that is taken. In truth there is one in 32,768, about one in every hundred such pictures.",
        expert="320-packet excerpt, not to scale with 1:32,768."), grid=[COLUMNS, ROWS]),
    _r("receivers", "ends", "Where it goes", (86, 33, 12, 21), dict(
        novice="Every packet arrives, whether it was looked at or not.",
        standard="The far side of the switch. It gets everything, sampled or not.", expert="Egress, unaffected.")),
]

ANATOMY = IdeaAnatomy(
    id="sflow", name="sFlow on a Dell PowerSwitch", tagline="A switch that looks at one packet in 32,768 and says who fills the line",
    height=57, left_caption="Yellow: backup. Blue: everything else. Green: looked at. Orange: the stranger", right_caption="Above: what is learned from it",
    kind_labels={"copy": "a full copy, to compare", "count": "a count, not a part", "sampler": "in the switch", "computer": "collecting computer", "result": "the answer", "ends": "computers on the line", "traffic": "packets"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A switch is the box that passes packets between computers, more than a million each second on a fast line. If the line is full, you want to know who fills it. The switch can't write everything down, so it looks at one "
               "packet in 32,768 and sends the front of it to a computer that counts. It works like a poll before an election. After half a minute the answer is good to within 3 points. But somebody who sent only a few packets is "
               "almost never in the poll.",
        plain="The switch looks at one packet in 32,768 and sends a strip of it to a counting computer. That soon shows who fills a busy line. It almost never shows somebody who sent only a few packets.",
        standard="sFlow samples traffic. On Dell's OS10 a switch takes one packet in 32,768, sends its first 128 bytes to a collector and passes the packet on. The error depends on the number of samples: 1,000 of them, 26 seconds on a full 10 "
                 "Gb/s line, give a share of 70% to within 2.8 points. A flow of 20 packets has a chance of 0.06% of being seen.",
        technical="OS10 default 1:32,768, 128-byte header, two collectors. 95% error is 1.96·√(p(1−p)/n). SONiC defaults scale with port speed: 1:10,000 at 10G, 1:100,000 at 100G. Statistical accounting, unfit for forensics.",
        expert="1:32,768 sampling, ±2.8 points at n = 1,000. Good for top talkers, blind to mice."),
    stats=[Stat(label="Looks at", value="1 packet in 32,768 (OS10)"), Stat(label="With SONiC", value="1 in 10,000 at 10G, 1 in 100,000 at 100G"), Stat(label="Sends on", value="the first 128 bytes"),
           Stat(label="Collectors", value="2 at most"), Stat(label="Error after 1,000 samples", value="2.8 points"), Stat(label="From the factory", value="turned off")],
)
