"""A laptop in a bag on the left, its marked socket in the middle, and three phones on the right."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_ORDINAL = ("first", "second", "third")

REGIONS = [
    _r("battery", "jug", "The laptop's battery", (2, 2, 22, 38), dict(
        novice="The large battery in the laptop, drawn as a jug. The blue part is what is left in it. Above the line is what may still go to a phone, and below it is what the laptop keeps.",
        standard="The laptop's own battery, 54 Wh in this example. The mark is the line from the BIOS at which sharing stops.",
        expert="System battery, 54 Wh assumed, with the PowerShare threshold marked.")),
    _r("charger", "plug", "The laptop's charger", (2, 43, 22, 9), dict(
        novice="The laptop's own charger. In this story it stays at home. With it plugged in, the marked socket works in every state, also when the laptop is shut down.",
        standard="The laptop's own power adapter, left at home here. With it, the marked socket gives power in sleep, in hibernation and shut down.",
        expert="AC adapter. Required for S4 and S5 PowerShare.")),
    _r("states", "state", "What the laptop is doing", (30, 2, 38, 13), dict(
        novice="Three ways in which a laptop can be unused. They look alike from outside, and for the phone they make all the difference.",
        standard="Three ways of being unused. Only the first shares from the battery.",
        expert="ACPI states as they matter to the port.")),
    _r("state-asleep", "state", "Asleep", (31, 6, 11.2, 8), dict(
        novice="The lid is shut and the work is still in memory. The laptop wakes in seconds. In this state the marked socket gives power from the battery.",
        standard="Standby. The marked socket gives power on battery and on the charger.",
        expert="S3: battery or AC."), parent="states"),
    _r("state-hibernate", "state", "Hibernating", (43.4, 6, 11.2, 8), dict(
        novice="The work has been written to the drive and the laptop is almost off. In this state the phone gets nothing, unless the charger is in.",
        standard="Work is saved to the drive, and the machine is nearly off. The marked socket gives power only on the charger.",
        expert="S4: AC only."), parent="states"),
    _r("state-off", "state", "Shut down", (55.8, 6, 11.2, 8), dict(
        novice="Properly switched off. It saves the most, and the marked socket is dead unless the charger is in.",
        standard="Powered down. The marked socket gives power only on the charger.",
        expert="S5: AC only."), parent="states"),
    _r("tap", "control", "The tap", (30, 20, 14, 16), dict(
        novice="Drawn here as a tap. It stands for the part of the laptop that decides whether the socket gets power. It is open while the laptop sleeps and has more than its line, and shut otherwise.",
        standard="Drawn as a tap: the laptop's own decision to feed the socket or not. It needs the right state and a battery above the line.",
        expert="Port power gating by power state and battery threshold.")),
    _r("marked-socket", "socket", "Socket with the lightning bolt", (52, 20, 16, 16), dict(
        novice="The one USB socket that can feed a phone while the laptop isn't awake. You know it by the small lightning bolt or battery printed beside it.",
        standard="The USB socket marked with a lightning bolt or a battery. Only marked sockets can do this.",
        expert="PowerShare-capable USB port.")),
    _r("plain-socket", "socket", "Socket without a sign", (52, 41, 16, 11), dict(
        novice="An ordinary USB socket. It works as usual while the laptop is awake. Once the laptop sleeps, a phone in it stays empty.",
        standard="An ordinary USB socket. It gives nothing while the laptop isn't awake.",
        expert="Non-PowerShare port: no power outside S0.")),
    _r("lost", "warmth", "Lost on the way", (30, 41, 14, 11), dict(
        novice="Not a part. What leaves the laptop and never arrives in a phone, because it warms the cable and the two machines. In this example that is one part in six.",
        standard="Drawn here, not a part: the share that turns to warmth in both machines and the cable. One sixth is assumed.",
        expert="Conversion and cable loss, one sixth assumed."), gauge="right"),
    _r("phones", "phone", "The phones", (72.5, 2, 25.5, 34), dict(
        novice="Three phones that take turns on the cable. Each starts empty and holds 15 watt-hours.",
        standard="Three phones of 15 Wh, one after the other on the same cable.",
        expert="Loads: 3 × 15 Wh, sequential.")),
    *[_r(f"phone-{i + 1}", "phone", f"Phone {i + 1}", (73.6 + 8 * i, 6, 7.3, 29), dict(
        novice=f"The {o} phone. It fills from the bottom while the laptop gives.",
        standard=f"The {o} phone, 15 Wh when full.",
        expert=f"Load {i + 1}, 15 Wh."), parent="phones", gauge="up") for i, o in enumerate(_ORDINAL)],
    _r("setting", "control", "The line in the BIOS", (72.5, 41, 25.5, 11), dict(
        novice="A setting in the BIOS, the menu that lies below Windows. It says how much of the battery the laptop keeps for itself. Dell's article gives 25% as its example and says that some laptops may stop at 50%.",
        standard="The BIOS setting for how much the laptop keeps. Dell's article names 25%, and 50% for some laptops.",
        expert="BIOS PowerShare threshold: 25% in the example, 50% on some models.")),
]

ANATOMY = IdeaAnatomy(
    id="usb-powershare", name="USB PowerShare", tagline="A laptop socket that fills a phone while the laptop sleeps",
    height=54, left_caption="Laptop", right_caption="Phones",
    kind_labels={"jug": "laptop battery", "plug": "charger", "state": "states of the laptop", "control": "what decides", "socket": "USB sockets", "warmth": "a loss, not a part", "phone": "phones"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Some Dell laptops have a USB socket with a small lightning bolt beside it. Through it, a sleeping laptop can fill a phone from its own battery. So that the laptop isn't empty in the evening, there is a line in "
               "the settings: when the battery is down to it, the phone gets nothing more. There is a trap. Somebody who shuts the laptop down to save power gets no help from it at all. Shut down, the socket works only "
               "when the laptop hangs on its own charger.",
        plain="A marked USB socket lets a sleeping laptop fill a phone from its battery, down to a line that you set. If the laptop is shut down and its charger isn't in, the phone gets nothing.",
        standard="USB PowerShare feeds a phone from a laptop that isn't awake, through a socket marked with a lightning bolt or a battery. Asleep, it works on battery down to a line set in the BIOS. Hibernating or shut down, it "
                 "works only on the charger. On many newer laptops it is off until somebody turns it on.",
        technical="PowerShare by state: S3 on battery or AC, S4 and S5 on AC only. Battery sharing stops at a BIOS threshold, 25% in Dell's example and 50% on some models. Marked ports only, often disabled by default.",
        expert="Marked ports only. S3: battery to threshold or AC. S4/S5: AC only. Default often disabled."),
    stats=[Stat(label="Which socket", value="marked with a bolt or a battery"), Stat(label="Works on battery", value="asleep"), Stat(label="Works on the charger", value="asleep, hibernating, shut down"),
           Stat(label="Stops at", value="25% in Dell's example, 50% on some"), Stat(label="As it comes", value="off on many newer laptops"), Stat(label="Watts", value="not stated by Dell")],
)
