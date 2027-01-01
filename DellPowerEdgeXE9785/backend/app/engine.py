"""One rack filled with ten-unit servers: what runs out first, its height or its power.

The ledger splits the 42 units of the rack into servers, switches and empty
units. The total never moves. The power is shown beside it.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CPU_FANS, GPU_FANS, GPUS, KG, LATER_W, LOW_UNITS, PSUS, PSUS_NEEDED, RACK_UNITS, ROOM_W, SERVER_W, SWITCH_UNITS, UNITS
from .leveling import L

ACT_PHASE = "fill"
ACT_TITLE = "Fill a rack, and see what runs out first"
INTRO = L(
    novice="A rack is a tall cabinet for servers. It has a certain height, and the room gives it a certain amount of power. This server is very tall, because it is cooled "
           "with nothing but air. That looks like a waste of space. Put them into the rack one by one and watch which runs out first, the height or the power.",
    standard="The PowerEdge XE9785 cools eight 1,400 W graphics chips with air, and needs ten units of height for it. In a rack that gets 40 kW, two of them use up the power and "
             "half of the height stays empty. The height begins to cost something only when the room gives more power.",
    expert="Air-cooled 8 × MI355X in 10U. At 40 kW a rack is power-bound at two nodes; 10U becomes the binding limit near 70 kW.")

FREE_UNITS = RACK_UNITS - SWITCH_UNITS


def kw(watts: float) -> str:
    return f"{watts / 1000:.1f}".removesuffix(".0")


def fits(room_w: int, units: int = UNITS, draw_w: int = SERVER_W) -> tuple[int, int]:
    """Servers the height would take, and servers the power would take."""
    return FREE_UNITS // units, room_w // draw_w


def servers_in(room_w: int, units: int = UNITS, draw_w: int = SERVER_W) -> int:
    return min(fits(room_w, units, draw_w))


def book(units: int):
    return ledger("Where the rack's height goes", "units", [("Servers", units), ("Switches", SWITCH_UNITS), ("Empty", FREE_UNITS - units)],
                  "Height of the rack", "illustrative")


def _step(label: str, when: str, count: int, room_w: int, prose: dict[str, str], *, lit: list[str], units: int = UNITS, places: dict[int, tuple[str, str]] | None = None,
          looks=(), lines=(), hold: int = 3) -> dict:
    draw = count * SERVER_W
    assert draw <= room_w and count * units <= FREE_UNITS
    shown = {p: ((f"{kw(SERVER_W)} kW", "on") if p <= count else ("empty", "off")) for p in (1, 2, 3, 4)} | (places or {})
    nearly = room_w - draw < SERVER_W
    base = [look("switches", tone="second"), *[look(f"place-{p}", text, tone=tone) for p, (text, tone) in shown.items()],
            look("budget", f"{kw(draw)} of {kw(room_w)} kW", tone="warn" if nearly else "on" if count else "off", fill=draw / room_w)]
    feed = [line("budget", "rack", tone="on", weight=draw / LATER_W)] if count else []
    return step(L, ACT_PHASE, label, prose, when=when, lit=["rack", "budget", *lit], looks=[*base, *looks], lines=[*feed, *lines], hold=hold, book=book(count * units),
                readouts=[readout("power in use", f"{kw(draw)} of {kw(room_w)} kW"), readout("graphics chips in the rack", str(count * GPUS))])


def simulate() -> list[IdeaState]:
    third = 3 * SERVER_W
    return number([
        step(L, SETUP, "Eight hot chips and twenty fans", dict(
            novice="This is one server, seen from the inside. The eight large chips do the work, and each gets as hot as a small oven: 1,400 watts. Only air cools them. That "
                   "takes big metal fins on every chip and twenty fans to push the air through.",
            standard="Eight graphics chips of 1,400 W each, cooled with air alone. It takes tall heat sinks, 15 fans for the graphics chips and 5 for the two processors.",
            expert="8 × 1,400 W OAM on air: 15 GPU fans and 5 CPU fans, N+1."),
             when="the day it is ordered", lit=["server", "gpus", "gpu-fans", "cpus", "cpu-fans"],
             looks=[look("gpus", "1,400 W each", tone="on", cells=[("on", GPUS)]), look("gpu-fans", "air", tone="second", cells=[("second", GPU_FANS)]),
                    look("cpu-fans", "air", tone="second", cells=[("second", CPU_FANS)])]),
        step(L, SETUP, "Ten units tall, and 17.4 kilowatts", dict(
            novice="Fins and fans need height, so the server is ten units tall, about 44 centimetres. The version cooled with liquid is three units. All together this server "
                   "draws about 17.4 kilowatts, about as much as ten electric kettles. That figure is our estimate, since Dell prints none.",
            standard="The price of air is height: ten units, where the version with liquid needs three. The whole server draws about 17.4 kW on this twin's estimate. Six of its "
                     "twelve power supplies can carry that.",
            expert="10U against 3 OU for the DLC sibling. About 17.4 kW, estimated; 6+6 PSUs at 3.2 kW."),
             when="the day it arrives", lit=["server", "psus", "low"],
             looks=[look("low", f"{LOW_UNITS} units", tone="second"), look("psus", f"{PSUS_NEEDED} carry it all", tone="on", cells=[("on", PSUS_NEEDED), ("second", PSUS - PSUS_NEEDED)])]),
        _step("An empty rack", "Monday, 08:00", 0, ROOM_W, dict(
            novice="The rack has room for 42 units. Two switches at the top take two of them, so forty are left. On the right is the power that the room can give this rack: 40 "
                   "kilowatts. Nothing is in use yet.",
            standard="42 units, two of them for switches. The room gives the rack 40 kW and can carry off as much heat.",
            expert="42U, 2U of switches. 40 kW feed and cooling."), lit=["switches"]),
        _step("The first server", "Monday, 10:00", 1, ROOM_W, dict(
            novice="The first server goes in at the bottom, lifted by a machine, since it weighs 172 kilograms. It takes ten of the forty units. Look at the power on the right: it "
                   "is already at 17.4 of 40.",
            standard=f"One server: ten units, {KG} kg and 17.4 kW. A quarter of the free height is gone, and more than two fifths of the power.",
            expert="1 node: 10U, 17.4 kW, 172 kg."), lit=["place-1"]),
        _step("The second server", "Monday, 14:00", 2, ROOM_W, dict(
            novice="The second goes on top of the first. Half of the free height is used. The power stands at 34.8 of 40, and that is nearly all of it.",
            standard="Two servers use 20 units and 34.8 kW. Half the height is free, and 5.2 kW.",
            expert="2 nodes: 20U, 34.8 kW, 5.2 kW of headroom."), lit=["place-2"]),
        _step("Room for a third, and no power for it", "Monday, 16:00", 2, ROOM_W, dict(
            novice="There is plenty of room for the third server, and even for a fourth. But three would need 52.2 kilowatts, and the room gives 40. So the third one goes back into "
                   "its box, and half of the rack stays empty. The height that this server takes costs nothing here. That space would be empty anyway.",
            standard=f"A third server would bring the rack to {kw(third)} kW, and the feed ends at 40. It stays in its box, with 20 units free above the second. The ten units "
                     "a server takes cost nothing here, because the space can't be used.",
            expert="Third node: 52.2 kW against 40. Power-bound with 20U stranded, so 10U a node is free."),
            lit=["waiting", "place-3"], places={3: ("no power", "warn"), 4: ("empty", "off")}, hold=5,
            looks=[look("waiting", f"needs {kw(SERVER_W)} kW", tone="warn")]),
        _step("Low servers would get no further", "a thought", 2, ROOM_W, dict(
            novice="Suppose the servers were only three units tall and drew the same. Thirteen would fit by height. The power is still used up after two. The rack would "
                   "hold the same two servers, with even more empty space above them.",
            standard="Put servers of three units with the same draw into this rack: the height would take thirteen, and the power still stops at two. They would leave 34 units empty in "
                     "place of 20. Only one that draws 13.3 kW or less would fit three times, and chips and processors alone are 12.2.",
            expert="At 3U and equal draw: 13 by height, 2 by power. Same count, 34U stranded."),
            lit=["low", "place-1"], units=LOW_UNITS, places={1: ("2, in 6 units", "on"), 2: ("empty", "off")}, looks=[look("low", f"{LOW_UNITS} units", tone="second")]),
        _step("More power, and now the height costs", "two years later", 4, LATER_W, dict(
            novice="The room is rebuilt and gives this rack 90 kilowatts. Now all four servers go in, and the rack is full to the top. There is power left for a fifth, and no space for "
                   "it. This is the day when low servers with liquid pull ahead. The four also weigh 689 kilograms, so somebody should ask about the floor.",
            standard="With 90 kW four servers go in and use 69.6. The 20.4 kW left would carry a fifth, but the height is gone. Servers with liquid would use 12 units for the same "
                     f"32 chips and go on. Four of these weigh {4 * KG:.0f} kg without the rack.",
            expert="At 90 kW: 4 nodes, 69.6 kW, height-bound with 20.4 kW stranded. 689 kg of nodes. DLC wins from here."),
            lit=["place-1", "place-2", "place-3", "place-4", "low"], looks=[look("low", "4 in 12 units", tone="second")], hold=4),
    ])


def _answer(room_w: int, units: int, draw_w: int):
    by_height, by_power = fits(room_w, units, draw_w)
    n = min(by_height, by_power)
    servers = "1 server" if n == 1 else f"{n} servers"
    empty = FREE_UNITS - n * units
    if by_power < by_height:
        return book(n * units), f"The power ends it at {servers}, with {empty} units still empty. The height would have taken {by_height}.", "warn"
    if by_height < by_power:
        return book(n * units), f"The height ends it at {servers}. There is power for {by_power}, so a lower server would pay here.", "on"
    return book(n * units), f"Height and power run out together, at {servers}. Neither is wasted.", "good"


WHAT_IF = what_if(
    "Fill your own rack",
    L(novice="Choose how much power the room gives, how tall a server is, and how much one draws. Look for the power at which a ten-unit server fills the rack to the top.",
      standard="Choose the power for the rack, the height of a server and its draw. For ten units and 17.4 kW, the height becomes the limit from 87 kW on.",
      expert="min(height, power). For 10U at 17.4 kW the crossover is four nodes at 69.6 kW."),
    [("room", "Power the room gives the rack", [(f"{w} kW", w * 1000) for w in (20, 30, 40, 50, 60, 70, 90, 120)], 2),
     ("units", "Height of one server", [("3 units", 3), ("6 units", 6), ("10 units", UNITS)], 2),
     ("draw", "What one server draws", [("15 kW", 15_000), (f"{kw(SERVER_W)} kW", SERVER_W), ("19.2 kW", 19_200)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A server, its chips, or power in use",
    second="Switches, fans, spares, or the low version",
    warn="No power left for another server",
    off="Empty",
    ledger={"Servers": "on", "Switches": "second", "Empty": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
