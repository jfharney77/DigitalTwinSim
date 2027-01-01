"""Eight servers, one cooler, and a rack that is open or closed: who carries the heat away.

In an open rack the air in front of the servers is as warm as the room. In a
closed one it goes round, and settles where the cooler takes out what the
servers put in.
"""

from __future__ import annotations

from math import floor

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import MAX_KW, REACH, RISE, ROOM_C, ROOM_KW, SERVER_KW, SERVERS, WARMEST_AIR
from .leveling import L

ACT_PHASE = "circle"
ACT_TITLE = "Cool the same eight servers in four ways, and see who carries the heat"
INTRO = L(
    novice="Eight strong computers in one cabinet give off as much heat as 32 strong hair dryers. A cooler in the back door can take that heat, if the water in it is cold enough. Making cold water costs a lot of "
           "electricity. Watch how Dell gets by with warm water, just by closing the cabinet.",
    standard="A cooler in the back door of a rack usually needs water of about 20 °C, because the air it lets out goes into a room with people in it. The eRDHx closes the rack. Its air goes round "
             "inside and may stay near 40 °C, so water of 34 °C is cold enough.",
    expert="Enclosed RDHx: recirculated air at A3 inlet lets facility water run at 32 to 36 °C, no chiller.")


def caught(water: float) -> float:
    """The share of a server's heat that the cooler takes out when the servers breathe the air of the room."""
    return min(1.0, max(0.0, REACH * (ROOM_C + RISE - water) / RISE))


def closed_air(water: float) -> float:
    """Air in front of the servers in the closed rack: where cooler and servers are in balance."""
    return round(water + RISE / REACH - RISE, 1)


def split(kind: str, water: float, servers: int = SERVERS) -> tuple[float, float, float]:
    """Kilowatts taken by the water, given to the room, and switched off because nobody can take them."""
    whole = servers * SERVER_KW
    if kind == "closed":
        runs = servers if closed_air(water) <= WARMEST_AIR else 0
        return min(runs * SERVER_KW, MAX_KW), 0, whole - runs * SERVER_KW
    share = caught(water) if kind == "door" else 0.0
    each = round(SERVER_KW * (1 - share), 6)
    runs = servers if each == 0 else min(servers, floor(ROOM_KW / each + 1e-6))
    room = round(runs * each, 1)
    return round(runs * SERVER_KW - room, 1), room, whole - runs * SERVER_KW


def book(water: float, room: float, off: float):
    return ledger("The heat of the servers", "kW", [("Carried off by the water", water), ("Given to the room", room), ("Switched off, nobody can take it", off)], "All servers together", "arithmetic")


def _c(v: float) -> str:
    return f"{v:g} °C"


HOTTEST = 70  #: the top of the thermometers drawn on the map


def _air(id: str, temp: float | None, tone: str):
    return look(id, "still, too hot", tone="warn", fill=1.0) if temp is None else look(id, _c(round(temp, 1)), tone=tone, fill=temp / HOTTEST)


def _step(label: str, when: str, kind: str, water: float, prose: dict[str, str], *, source: str, lit: list[str], failed: bool = False, hold: int = 3) -> dict:
    by_water, to_room, off = (0, 0, SERVERS * SERVER_KW) if failed else split(kind, water)
    runs = SERVERS - off // SERVER_KW
    front = closed_air(water) if kind == "closed" else ROOM_C
    closed = kind == "closed"
    heavy = lambda kw: 0.25 + 0.7 * kw / (SERVERS * SERVER_KW)  # noqa: E731
    looks = [
        look("room-front", _c(ROOM_C), tone="good"),
        look("room-behind", "gets nothing" if not to_room else f"gets {to_room:g} of {ROOM_KW} kW", tone="warn" if to_room else "good", fill=to_room / ROOM_KW if to_room else None),
        _air("front-air", None if failed else front, "on"), _air("hot-air", None if failed else front + RISE, "warn"),
        look("servers", f"{runs:g} run" if runs else "all off", tone="on" if runs == SERVERS else "off" if not runs else "on", cells=[("on", int(runs)), ("off", SERVERS - int(runs))]),
        look("cooler", "no door" if kind == "open" else "no air moves" if failed else f"takes {by_water:g} kW", tone="off" if kind == "open" or failed else "second"),
        look("water", "not used" if kind == "open" else _c(water), tone="off" if kind == "open" else "second"),
        look("fans", "stopped" if failed else "turn" if closed else "none", tone="warn" if failed else "second" if closed else "off"),
        look("passage", ("still" if failed else "air goes back") if closed else "none, the rack is open", tone="on" if closed and not failed else "off"),
        look("chiller", "runs" if source == "chiller" else "off", tone="second" if source == "chiller" else "off"),
        look("tower", "runs" if source == "tower" else "not used", tone="good" if source == "tower" else "off"),
    ]
    lines = []
    if not failed:
        lines += [line("front-air", "servers", weight=0.7), line("servers", "hot-air", tone="warn", weight=0.7)]
        if kind == "open":
            lines += [line("room-front", "front-air", weight=0.5), line("hot-air", "room-behind", tone="warn", weight=heavy(to_room))]
        else:
            lines += [line("hot-air", "cooler", tone="warn", weight=0.7), line("water", "cooler", tone="second", weight=0.6)]
        if kind == "door":
            lines += [line("room-front", "front-air", weight=0.5), line("cooler", "room-behind", tone="warn" if to_room else "on", weight=heavy(to_room))]
        if closed:
            lines += [line("cooler", "fans", weight=0.7), line("fans", "passage", weight=0.7), line("passage", "front-air", weight=0.7)]
    if source and kind != "open":
        lines.append(line(source, "water", tone="second", weight=0.6))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(by_water, to_room, off),
                readouts=[readout("servers running", f"{runs:g} of {SERVERS}"), readout("air in front of them", "rising" if failed else _c(front))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Air in at the front, out at the back", dict(
            novice="This is a cabinet full of computers, seen from the side and cut open. In the hall it's called a rack. Every computer in it breathes: it draws cool air in at the front and blows "
                   "it out at the back, 20 degrees warmer. The yellow side is the cool air and the orange side is the hot air.",
            standard="A rack from the side, cut open. Eight servers of 8 kW draw air in at the front (yellow) and blow it out 20 degrees warmer at the back (orange). All of the 64 kW leaves them as warm air.",
            expert="Side section. 8 × 8 kW, 20 K air-side ΔT."),
             when="before anything happens", lit=["front-air", "servers", "hot-air"],
             looks=[look("front-air", "cool", tone="on"), look("servers", "64 kW", tone="on", cells=[("on", SERVERS)]), look("hot-air", "20 warmer", tone="warn")],
             lines=[line("front-air", "servers", weight=0.7), line("servers", "hot-air", tone="warn", weight=0.7)]),
        step(L, SETUP, "People like 25 degrees, servers don't mind 40", dict(
            novice="Somebody works in this hall, and at 25 degrees they're comfortable. The computers are tougher. Many of them may breathe air of up to 40 degrees. Keep these two numbers in mind.",
            standard="The hall is kept at 25 °C, because people work in it and other racks breathe the same air. Servers of class A3 may take in air of up to 40 °C. Between the two lie 15 degrees that nobody uses.",
            expert="Room set point 25 °C, A3 allowable inlet 40 °C: 15 K unused."),
             when="before anything happens", lit=["room-front", "servers"],
             looks=[look("room-front", f"wants {ROOM_C} °C", tone="good"), look("servers", f"up to {WARMEST_AIR} °C", tone="on", cells=[("on", SERVERS)])]),
        _step("An open rack in the hall", "first try", "open", 0, dict(
            novice="First, just the rack and the hall. The hot air goes out into the hall, and the air conditioner of the hall has to deal with it. Here it can take the heat of two computers. The other six have to stay off.",
            standard="Without a door the room takes all the heat. It can take 16 kW from this rack, which is two servers. The other six stay off.",
            expert="Air-cooled: 16 kW room budget, 2 of 8 servers."), source="", lit=["servers", "hot-air", "room-behind"]),
        _step("An ordinary door with cold water", "second try", "door", 20, dict(
            novice="Now there's a cooler in the back door, like the radiator of a car, with cold water running through it. The hot air passes through and comes out as cool as the hall. All eight "
                   "computers run. But the water has to be 20 degrees, and to make it that cold a large refrigerator, a chiller, runs day and night.",
            standard="An ordinary rear door lets the air out into the hall, so the air has to leave it at 25 °C. That takes water of about 20 °C, and a chiller to make it. All eight servers run.",
            expert="Conventional RDHx: room-neutral at 20 °C supply, chiller required."), source="chiller", lit=["cooler", "water", "chiller", "servers"]),
        _step("The same door with warm water", "third try", "door", 34, dict(
            novice="The chiller is expensive, so somebody switches it off and uses water from the tower on the roof, at 34 degrees. That is hardly cooler than the hot air. The door now catches less "
                   "than half of the heat, and the rest goes into the hall. Only three computers can run.",
            standard="Water of 34 °C from the cooling tower costs little, but the hot air is only 45 °C. The door catches 46 percent, and the rest goes into the room. The room bears that from three servers.",
            expert="Same coil, 34 °C supply: 46% capture, room-limited at 3 servers."), source="tower", lit=["cooler", "water", "tower", "room-behind", "servers"]),
        _step("The same water, and the rack is closed", "fourth try", "closed", 34, dict(
            novice="Dell shuts the rack on all sides. Fans blow the cooled air through a passage back to the front, and the computers breathe it again. It goes round and round, and settles at 38 degrees. "
                   "Nobody could work in that, but nobody has to: it never comes out. Hot air is now 58 degrees behind the computers, and compared with that, water of 34 is cold. All eight run, and the hall "
                   "feels nothing.",
            standard="The rack is closed, and fans send the air back to the front. It settles at 38 °C before the servers and 58 °C behind them. Against 58 °C the same water of 34 °C is cold enough to take all "
                     "64 kW. The room gets nothing, and the chiller stays off.",
            expert="Enclosed: 38 °C inlet, 58 °C to the coil, 64 kW into 34 °C water. No room load, no chiller."), source="tower",
              lit=["passage", "fans", "front-air", "cooler", "servers"], hold=5),
        _step("A hot week", "in August", "closed", 36, dict(
            novice="On hot days the water from the roof gets warmer, now 36 degrees. The air inside follows it, degree for degree, and stands at 40. That is as much as these computers may breathe. "
                   "One more degree in the water, and they would be outside the rule.",
            standard="The tower's water rises to 36 °C, the most that Dell allows. The air in the rack follows by the same two degrees and stands at 40 °C, the limit of class A3. There is no reserve left.",
            expert="36 °C supply, 40 °C inlet: at the A3 limit and at Dell's rated point."), source="tower", lit=["water", "front-air", "tower"], hold=4),
        _step("The fans stop", "one night", "closed", 34, dict(
            novice="This is the price. The fans that keep the air moving fail. In an open rack the hall would help out for a while. Here there is no hall, only the little air inside, and it heats up at once. The "
                   "computers have to switch off, all eight of them.",
            standard="If the door's fans fail, the air stands still, and there is no room to fall back on. The small amount of air inside heats up quickly, and all eight servers have to stop. Dell's pages don't say "
                     "whether there are spare fans, so ask.",
            expert="Loss of recirculation: no room to ride through on, all 64 kW shed. Redundancy isn't published."), source="tower", failed=True, lit=["fans", "passage", "servers", "front-air"], hold=4),
    ])


def _answer(kind: str, water: int, servers: int):
    by_water, to_room, off = split(kind, water, servers)
    runs = servers - off // SERVER_KW
    whole = book(by_water, to_room, off)
    count = f"All {servers} servers run" if runs == servers else "No server may run" if not runs else f"{runs:g} of {servers} servers run"
    if kind == "closed":
        air = closed_air(water)
        if air > WARMEST_AIR:
            return whole, f"{count}: the air inside would be {_c(air)}, and {WARMEST_AIR} is the most they may breathe.", "warn"
        return whole, f"{count}, in air of {_c(air)}, and the room gets nothing. {'A chiller has to make this water.' if water < 30 else 'A tower on the roof is enough for this water.'}", "good"
    if kind == "open":
        return whole, f"{count}. The room takes all of their heat, and the water plays no part.", "good" if runs == servers else "on"
    share = round(100 * caught(water))
    return whole, f"{count}. The door catches {share} percent of their heat, and the room takes {to_room:g} of the {ROOM_KW} kW it can.", "good" if runs == servers else "on"


WHAT_IF = what_if(
    "Choose the rack and the water",
    L(novice="Choose how the rack is built, how warm the water is and how many computers are in it. Look for the warmest water with which all of them run, first with the door, then with the closed rack.",
      standard="Choose the rack, the water and the number of servers. Find the warmest water at which eight servers run, with an ordinary door and with the closed rack.",
      expert="Enclosure, supply temperature, load. Find the supply limit for each enclosure."),
    [("kind", "The rack", [("open, no door", "open"), ("ordinary door", "door"), ("closed (eRDHx)", "closed")], 1),
     ("water", "Water", [(_c(w), w) for w in (20, 24, 27, 30, 32, 34, 36, 38)], 5),
     ("servers", "Servers of 8 kW", [(str(n), n) for n in (2, 4, 8, 10)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Air for the servers, and servers that run",
    second="Water, and the heat it carries off",
    good="The hall at ease, or the tower on the roof",
    warn="Hot air, heat in the hall, or a failure",
    off="Switched off, or not used",
    ledger={"Carried off by the water": "second", "Given to the room": "warn", "Switched off, nobody can take it": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
