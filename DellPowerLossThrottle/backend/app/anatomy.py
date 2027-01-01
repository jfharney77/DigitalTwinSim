"""Two outlets and two supplies on the left, the server in the middle, the alarm below and what people see on the right."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _side(name: str, y: float, more: str) -> list[IdeaRegion]:
    low, other = name.lower(), "B" if name == "A" else "A"
    return [
        _r(f"outlet-{low}", "cordend", f"Cord {name}", (2, y, 14, 14), dict(
            novice=f"The cord from an outlet to supply {name}. It hangs on another circuit than cord {other}. {more}",
            standard=f"The cord and circuit of supply {name}, apart from those of supply {other}.",
            expert=f"Grid {name} feed.")),
        _r(f"supply-{low}", "psu", f"Supply {name}", (22, y, 18, 14), dict(
            novice=f"Power supply {name}. It can give 800 watts in this example. The bar shows how much of that it is giving.",
            standard=f"Power supply {name}, 800 W at most in this example. The bar shows its load.",
            expert=f"PSU {name}, 800 W rated, with load."), gauge="right"),
    ]


def _light(name: str, x: float) -> IdeaRegion:
    return _r(f"light-{name.lower()}", "sight", f"Light {name}", (x, 2, 10.5, 14), dict(
        novice=f"The small light on supply {name}. Green means that the supply has power. It knows nothing about the brake.",
        standard=f"The light on supply {name}. It shows whether the supply has power, and nothing about the processors.",
        expert=f"PSU {name} status LED. No throttle indication."))


REGIONS = [
    *_side("A", 2, "Nobody touches it in this story."),
    *_side("B", 20, "This is the one that somebody pulls out."),
    _r("server", "machine", "What the server gets", (46, 2, 24, 32), dict(
        novice="The server's processors and everything around them, drawn as a bar of watts. Yellow comes from supply A, blue from supply B. A dashed box is what the server wants and doesn't get. The upper mark is what it wants. While something is held back, "
               "a lower mark shows what a single supply can give.",
        standard="The power that reaches the server, stacked: yellow from A, blue from B. The dashed box is held back. The marks are the 1,000 W it wants and the 800 W of one supply.",
        expert="Delivered power by PSU against demand and single-PSU rating; outlined: shed load.")),
    _r("idrac", "signal", "iDRAC, the small computer inside", (2, 40, 18, 12), dict(
        novice="A small computer inside the server that watches over it, even when the server is off. When a supply comes back, it is the one that has to say that all is clear.",
        standard="Dell's management controller. Taking the alarm back is its task, and the earlier firmware missed it.",
        expert="iDRAC10: owner of the alert clear.")),
    _r("alarm", "signal", "The alarm wire", (26, 40, 18, 12), dict(
        novice="A wire on which a lost supply calls out. It doesn't know how long the trouble lasts. It stays raised until somebody takes it back.",
        standard="The signal that a lost supply raises. It stays up until it is cleared.",
        expert="SMB alert, latched until cleared.")),
    _r("brake", "signal", "The brake on the processors", (50, 40, 20, 12), dict(
        novice="Drawn here as a brake. When the alarm is raised, the processors slow down at once and use less power. It lets go when the alarm is gone, and not before.",
        standard="The processors' throttle. It follows the alarm, and it keeps what the server draws within what one supply can give.",
        expert="CPU throttle on alert.")),
    _light("A", 76),
    _light("B", 87.5),
    _r("work", "sight", "Work getting done", (76, 20, 22, 14), dict(
        novice="How much the server gets done, compared with an ordinary day. Drawn here, not a part. No light on the server shows it. People notice it as slowness.",
        standard="Drawn here, not a part: work done as a share of an ordinary day, taken to follow the watts.",
        expert="Relative throughput, assumed proportional to power."), gauge="right"),
    _r("firmware", "signal", "iDRAC10 firmware", (76, 40, 22, 12), dict(
        novice="The program inside iDRAC. From version 1.10.17.00 on it takes the alarm back when the supply returns. Earlier ones didn't.",
        standard="The version of iDRAC's software. 1.10.17.00 clears the alarm, earlier ones left it up.",
        expert="Fixed in 1.10.17.00.")),
]

ANATOMY = IdeaAnatomy(
    id="power-loss-throttle", name="PowerEdge power-loss throttle", tagline="A brake on the processors for the moment in which a power supply is lost",
    height=54, left_caption="Power comes in", right_caption="What people see",
    kind_labels={"cordend": "cords and circuits", "psu": "power supplies", "machine": "the server", "signal": "alarm, brake and who controls them", "sight": "what can be seen"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A server with two power supplies goes on running when one of them loses its cord. If the other is too small for everything, an alarm makes the processors slow down at once, and that is a good thing. When the cord is back, somebody "
               "has to take the alarm back. On some of the newest Dell servers an early version of the firmware forgot to. The cord had been out for a minute, both lights were green again, and the server stayed slow until all its power had "
               "been off once.",
        plain="When one of two power supplies is lost, the server's processors slow down so that the other can carry the load. With an early firmware they stayed slow after the supply was back. A newer version, 1.10.17.00, cures it.",
        standard="Losing a supply raises an alarm that slows a PowerEdge's processors, so that the remaining supply isn't overloaded. That lets people buy supplies which are too small alone. On 17th-generation servers with two supplies and the "
                 "policy A/B Grid Redundant, iDRAC10 firmware before 1.10.17.00 didn't take the alarm back, and the server stayed slow until it had been off the mains.",
        technical="PSU loss asserts an SMB alert and throttles the CPUs. Before iDRAC10 1.10.17.00 the alert wasn't cleared on reinsertion, in two-PSU A/B Grid Redundant configurations of 17G. Workaround: AC or virtual AC cycle.",
        expert="17G, 2 PSUs, A/B grid: SMB alert latched after reseat until 1.10.17.00. Clear by AC cycle."),
    stats=[Stat(label="Servers named", value="R570, R670, R770, R6715, R6725, R7715, R7725, R7725xd"), Stat(label="Needs", value="two supplies, A/B Grid Redundant"), Stat(label="Cured by", value="iDRAC10 firmware 1.10.17.00"),
           Stat(label="Until then", value="off the mains once, or a virtual AC cycle"), Stat(label="Slow while a supply is missing", value="expected, says Dell")],
)
