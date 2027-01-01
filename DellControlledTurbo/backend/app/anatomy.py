"""Three settings, sixteen cores, a bar of forty steps and two time lines of answers."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import SLOTS
from .facts import FACTS, TOP
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("turbo", "setting", "Turbo", (2, 2, 20, 6.4), dict(
        novice="A feature of the processor. When there is room, cores run faster than the speed on the label. It is on when the server is delivered.",
        standard="Lets cores run above the base speed as far as the number of busy cores, power and heat allow. On as delivered, and Controlled Turbo needs it on.",
        expert="Intel Turbo Boost. Prerequisite for Controlled Turbo.")),
    _r("controlled", "setting", "Controlled Turbo", (2, 9.8, 20, 6.4), dict(
        novice="The setting this twin is about. It holds all cores at the speed that they can keep up together. It is off when the server is delivered.",
        standard="Dell's setting in the BIOS. It helps to hold the clock at the highest speed for all cores. Off as delivered.",
        expert="BIOS, Processor Settings. Caps turbo at the all-core ratio.")),
    _r("licence", "setting", "Licence key", (2, 17.6, 20, 6.4), dict(
        novice="A key that is bought for one server. It allows the speed to be held one, two or three steps lower still.",
        standard="A licence tied to one server. It adds limits of one, two and three steps below the all-core speed. The setting itself doesn't need it.",
        expert="DPAT licence, perpetual, per service tag: limit minus 1 to 3 bins.")),
    _r("cores", "processor", "Sixteen cores", (28, 2, 34, 22), dict(
        novice="One square is one core. A yellow one has work to do. The more of them work at once, the less speed there is for each.",
        standard="The processor's 16 cores. Yellow ones are busy.",
        expert="16 cores; yellow is active."), grid=[8, 2]),
    _r("speed", "reading", "Speed of a busy core", (68, 2, 30, 10), dict(
        novice="How fast a core with work is running just now. The unit is gigahertz, which means a billion turns a second.",
        standard="The clock of a busy core. Orange means that it changes with the load, green that it doesn't.",
        expert="Active-core frequency.")),
    _r("heat", "limit", "Heat and power", (68, 14, 30, 10), dict(
        novice="A processor that gets too hot or draws too much power slows down by itself. No setting can prevent that.",
        standard="Turbo is limited by temperature and power as well as by the number of busy cores. On a hot day this can still move the clock.",
        expert="Thermal and power limits; these still override.")),
    _r("bar", "reading", f"The top speed in {TOP} steps of 0.1 GHz", (2, 28, 96, 9), dict(
        novice="The top speed cut into forty steps. Green steps are always there. Orange ones come and go with the load. Dark ones aren't used.",
        standard="Forty steps of 0.1 GHz. Green can be relied on, orange depends on how many cores are busy, dark is given up.",
        expert="100 MHz bins: green guaranteed, orange opportunistic, dark forgone."), grid=[TOP, 1]),
    _r("before", "answers", "When answers arrive, as delivered (early on the left, late on the right)", (2, 40.5, 96, 8.2), dict(
        novice="A line for time. Each blue mark is a moment at which answers arrive when the server is as delivered. The three on the right had to wait while the speed changed. It stays here so that you can compare.",
        standard="A time line from 3.3 to 5.2 microseconds. Blue marks are the moments at which answers arrive with turbo running free. The three late ones waited for a change of clock.",
        expert="Service-time support, turbo free. Three stalled samples."), grid=[SLOTS, 1]),
    _r("now", "answers", "When answers arrive, as it is set now", (2, 51, 96, 8.2), dict(
        novice="The same line for the way the server is set at the moment. One single mark means that every answer takes the same time.",
        standard="The same time line for the present setting. One mark means that all answers take equally long.",
        expert="Service-time support, current mode."), grid=[SLOTS, 1]),
]

ANATOMY = IdeaAnatomy(
    id="controlledturbo", name="Dell Controlled Turbo", tagline="A server setting that gives up the top speed to keep the speed even",
    height=60, left_caption="Settings, and the early end of the time lines", right_caption="What comes of them, and the late end",
    kind_labels={"setting": "what is set in the BIOS", "processor": "the processor", "limit": "what can still slow it down", "reading": "a reading", "answers": "time lines of answers"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A modern processor changes its speed all the time. If few of its cores have work, they run fast. If many have work, all run a little slower. For most people that is a gift. But some work has to take the same time every time. In a "
               "trading firm the average doesn't count, because an order that comes late is an order lost. This setting gives up the fastest speed, which can't be relied on, and stays at the one that can. The best answers get slower. The "
               "late ones go away.",
        plain="A setting in a server that stops the processor from using its very top speed. It then runs at one speed however much work there is. Answers are a little slower and all take the same time.",
        standard="Dell Controlled Turbo is a setting in a PowerEdge server's BIOS. It holds the processor at the highest speed that all cores can keep up together, and gives up the extra speed that a few busy cores would get. In the example 6 of 40 "
                 "steps are lost, and the clock no longer changes with the load. That helps work that needs even answers and costs a single long calculation up to 18%.",
        technical="Caps turbo at the all-core ratio so that frequency no longer follows the number of active cores. Needs maximum performance and turbo enabled. A licence adds limits of 1 to 3 bins lower. Off by default.",
        expert="Pins the clock at all-core turbo to cut jitter. Costs the few-core bins; heat and power limits still apply."),
    stats=[Stat(label="As delivered", value="off"), Stat(label="Holds the clock at", value="the all-core turbo speed"), Stat(label="Needs", value="turbo on, maximum performance"),
           Stat(label="With a licence", value="1, 2 or 3 steps lower"), Stat(label="Dell advises it for", value="low latency, and for AI work"), Stat(label="How much more even", value="Dell gives no figure"),
           Stat(label="In this example", value="6 of 40 steps given up")],
)
