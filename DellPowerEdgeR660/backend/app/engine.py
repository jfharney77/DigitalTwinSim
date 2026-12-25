"""The R660 from AC to a running system, then it is loaded until both processors are flat out.

The ledger splits the server's power by part, and its total *is* the step's power: the two are
computed once. Per-part watts are typical values. Fan power follows the cube of fan speed, the
fan affinity law, which is why the fans' row grows faster than any other.
"""

from __future__ import annotations

from twinkit.poweredge import act_step, ledger, poweron, stamp

from .leveling import L
from .machine import CPU_W, DRIVES, SUPPLY_W, C
from .models import PowerOnState

ACT_PHASE = "load"
ACT_TITLE = "Both processors flat out"
INTRO = L(
    novice="Watch the server start and then work harder and harder. The ledger shows where every watt goes. One line grows faster than all the others, and it is "
           "not the processors.",
    standard="The R660 starts and is then loaded in steps. The ledger splits its power by part and always adds to the total. Watch the fans' row.",
    expert="AC to OS, then load steps. Per-part power closes; watch fan power.")

#: All eight fans at full speed, a typical figure for high-performance 1U fans.
FANS_FULL_W = 180


def fan_watts(percent: int) -> int:
    return round(FANS_FULL_W * (percent / 100) ** 3)


def watts(load: float, fan: int) -> list[tuple[str, int]]:
    """Typical watts by part at a load from 0 to 1."""
    return [
        ("Two processors", round(2 * (60 + (CPU_W - 60) * load))),
        (f"{C.dimms} memory modules", round(C.dimms * (2 + 4 * load))),
        (f"{DRIVES} flash drives", round(DRIVES * (4 + 8 * load))),
        ("Board and network", round(60 + 30 * load)),
        ("Fans", fan_watts(fan)),
    ]


def _step(label: str, seconds: int, load: float, fan: int, lit: list[str], prose: dict[str, str]):
    book = ledger("Where the watts go", "W", watts(load, fan), "Server power", "illustrative")
    return act_step(L, ACT_PHASE, label, seconds, lit, int(book.total), fan, prose, book)


def _act() -> list:
    fans = [f"fan-{i}" for i in range(4)]
    full = sum(w for _, w in watts(1.0, 90))
    return [
        _step("Hardly working", 60, 0.0, 30, ["cpu1", "cpu2"], dict(
            novice="The server is on and almost idle. The processors sip power, the fans barely turn, and their line in the ledger is tiny.",
            standard="Idle. The processors rest at about 60 W each and the fans turn at the lowest speed the sensors allow. The fans' row is almost nothing.",
            expert="Idle: CPUs near floor, fan row negligible.")),
        _step("Half load", 180, 0.5, 55, ["cpu1", "cpu2", "dimm-a1", "dimm-b1", *fans], dict(
            novice="Now it has real work. The processors use far more power, so the fans speed up to carry the heat away. The fans were turning at about a third "
                   "of full speed and now at just over half, but they use about six times the power. Moving air faster gets expensive quickly.",
            standard="At half load the fans go from 30% to 55%. Not quite double the speed, about six times the power, because fan power follows the cube of "
                     "speed.",
            expert="30 → 55% fan speed, about 6× fan power (cube law).")),
        _step("Both processors flat out", 300, 1.0, 90, ["cpu1", "cpu2", "shroud", *fans], dict(
            novice=f"Everything at once. The two processors alone make {2 * CPU_W} watts of heat, in a box one shelf tall. The tall metal fins on top of them and "
                   "eight small screaming fans are what stand between that heat and a shutdown. The fans' line, which was almost nothing, is now bigger than the "
                   "line for all the drives.",
            standard=f"Both sockets run at {CPU_W} W: {2 * CPU_W} W of heat in one rack unit, before memory, drives or the fans themselves. The fans are at 90% "
                     "and use more than the ten drives do. Builds like this need Dell's high-performance fans, and Dell also sells liquid cooling for them.",
            expert=f"{2 * CPU_W} W CPU heat in 1U; fans 90%, over the drives' row. HPR fans or DLC territory.")),
        _step("One supply carries it", 120, 1.0, 90, ["psu1", "cpu1", "cpu2", *fans], dict(
            novice=f"Someone unplugs one of the two power supplies. The other takes the whole load, {full:,} watts, and it is rated for {SUPPLY_W:,}. Nothing "
                   "stops. But look how little room is left.",
            standard=f"One supply is pulled. The other carries all {full:,} W against its {SUPPLY_W:,} W rating, so the server stays up. Choosing supplies for a build "
                     "like this means checking that sum with one of them missing.",
            expert=f"1+1 holds: {full:,} W on a {SUPPLY_W:,} W supply.")),
    ]


def simulate() -> list[PowerOnState]:
    return stamp([*poweron(L, C), *_act()])
