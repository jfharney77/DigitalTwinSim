"""The back of a server with its two power supplies, and the cupboard with the spares."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import DRAW, FACTS, FITTED, SPARE
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_LIGHT = dict(novice="The small light on the handle of the supply. Steady green means that it is working. Five quick green blinks and then nothing mean that the server has refused it, because it isn't like the other one.",
              standard="The light on the supply's handle. Steady green: working. Five green blinks and then dark: it doesn't match its neighbour.",
              expert="PSU handle LED: solid green OK, five green flashes then off on mismatch.")
_CORD = dict(novice="The cord from this supply to the wall. A cord that is plugged in doesn't mean that the supply is giving anything.",
             standard="The supply's own cord to the wall. Plugged in is not the same as giving power. The two cords should also have the same voltage.",
             expert="AC feed. Both must be the same line range from 1,100 W up.")
_STRONG = dict(novice="A new supply of 1,400 watts from Dell. It fits into the slot, and it is stronger than the ones in the server. That is just what is wrong with it.",
               standard="A new supply of 1,400 W. It fits the slot and doesn't match the 1,100 W one beside it.",
               expert="1,400 W hot-plug PSU, same form factor.")

REGIONS = [
    _r("server", "consumer", "The server", (2, 2, 66, 9), dict(
        novice="The computer that needs the power: 900 watts, all day and all night. If it gets none from either side, it is dark, and whatever ran on it has stopped.",
        standard="The server, which draws 900 W in this story. It runs as long as one supply gives them.",
        expert="Host load, 900 W.")),
    _r("left-light", "light", "Light", (2, 16, 8, 16), _LIGHT),
    _r("left-supply", "box", "Left supply", (11.5, 16, 21.5, 16), dict(
        novice="The supply in the left slot, with 1,100 watts. The bar shows how much of that it is giving. After the right one has died, it is the only thing that keeps the server alive.",
        standard="The supply in the left slot, 1,100 W. The bar is its load. After the first failure the server hangs on this one alone.",
        expert="PSU 1, 1,100 W, the survivor."), gauge="up"),
    _r("right-light", "light", "Light", (35, 16, 8, 16), _LIGHT),
    _r("right-supply", "box", "Right supply", (44.5, 16, 21.5, 16), dict(
        novice="The right slot. First a supply of 1,100 watts sits here, then a dead one, then the strong spare. The bar shows how much it gives, and for the strong one that is nothing.",
        standard="The right slot. First a supply of 1,100 W, then a dead one, then the spare of 1,400 W, which is refused.",
        expert="PSU 2 bay."), gauge="up"),
    _r("left-cord", "cord", "Left cord to the wall", (2, 37, 31, 8), _CORD),
    _r("right-cord", "cord", "Right cord to the wall", (35, 37, 31, 8), _CORD),
    _r("alike", "rule", "Are the two alike?", (2, 50, 31, 9), dict(
        novice="The rule, and not a part. Alike means the same kind of supply, of the same generation, with the same number of watts, on the same voltage. Stronger isn't alike.",
        standard="Drawn here, not a part: the check that the server makes. Same type, same output, same generation, same mains voltage.",
        expert="Match criteria: type, rated output, generation, line range.")),
    _r("next", "rule", "If one more dies", (35, 50, 31, 9), dict(
        novice="A question, and not a part. What would happen if another supply died now? This is the only reason for having two, and nobody sees the answer on the server.",
        standard="Drawn here, not a part: what the next failure would do. It is what one pays the second supply for.",
        expert="Redundancy state.")),
    _r("cupboard", "shelf-room", "Cupboard with the spares", (73, 2, 25, 57), dict(
        novice="Where the spares lie. It is a good cupboard, with new things from the right maker. It only doesn't hold what this server needs.",
        standard="The spares on site. All of them are new and fit the slot, and that isn't enough.",
        expert="On-site spares.")),
    _r("spare-strong", "spare", "Spare, 1,400 W", (74.5, 7, 22, 15.5), _STRONG, parent="cupboard"),
    _r("spare-strong-2", "spare", "Second spare, 1,400 W", (74.5, 42, 22, 15.5), _STRONG, parent="cupboard"),
    _r("spare-same", "spare", "Spare, 1,100 W", (74.5, 24.5, 22, 15.5), dict(
        novice="The spare that would be right: the same kind with the same 1,100 watts. On Friday it isn't there. It has to be ordered.",
        standard="The spare that matches. It isn't in the cupboard on Friday and has to be ordered.",
        expert="Matching 1,100 W unit, not in stock."), parent="cupboard"),
]

ANATOMY = IdeaAnatomy(
    id="matched-power-supplies", name="PowerEdge matched power supplies", tagline="The rule that a server's two power supplies have to be alike",
    height=61, left_caption="The back of the server", right_caption="What there is to put in",
    kind_labels={"consumer": "the server", "light": "lights", "box": "power supplies", "cord": "cords", "rule": "a question, not a part", "shelf-room": "the cupboard", "spare": "spares"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A server has two power supplies so that one of them may die. The two share the work, and for that they have to be alike. If one dies and you put in a stronger one, the server lets it blink five times and turns it off. Nothing is broken, but the "
               "server goes on with only one supply behind it. If you then pull out the old one to make a new pair, you pull out the only one that was working. So look at the number on the supply before you buy a spare, and not at how strong it is.",
        plain="A server's two power supplies have to be the same. A stronger spare blinks five times and is turned off, and the server goes on with one. If you then pull out the old one, the server can go dark.",
        standard="A PowerEdge server shares its load between two supplies of the same type and output. A spare that doesn't match is refused, however strong: it blinks green five times and turns off, and the server has power but no safety. Pulling the old supply to "
                 "make a new pair can bring the server down. The way back to safety is a spare of the same kind, and the way to a stronger pair leads through switching the server off.",
        technical="PowerEdge requires both PSUs to match in type, maximum output, generation and, from 1,100 W up, line voltage range. A mismatched unit that is hot-added flashes green five times and shuts off, so redundancy stays lost. The blinking unit is the one to "
                  "replace. Changing the output class requires a powered-off system.",
        expert="Hot-added mismatched PSU: five green flashes, off, no 1+1. Replace the blinking one, never the survivor. Rating changes need the host down."),
    stats=[Stat(label="The two must share", value="type, output, generation and voltage"), Stat(label="A misfit", value="blinks green 5 times, then turns off"), Stat(label="What to replace", value="the one that blinks"),
           Stat(label="To a stronger pair", value="only with the server off"), Stat(label="In this story", value=f"{DRAW} W, 2 × {FITTED:,} W, spares of {SPARE:,} W")],
)
