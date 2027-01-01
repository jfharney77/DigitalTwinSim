"""A rack from the side, cut open: air in at the front, through the servers, through the cooler, and round again or out into the room."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, SERVERS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("room-front", "room", "The hall, in front", (2, 2, 37, 9), dict(
        novice="The hall that the rack stands in. People work here, and they like it at 25 degrees. An open rack draws its air from here.",
        standard="The hall in front of the rack, kept at 25 °C. An open rack breathes this air, and so do its neighbors.",
        expert="Cold side of the room, 25 °C.")),
    _r("room-behind", "room", "The hall, behind", (44, 2, 34, 9), dict(
        novice="The same hall, behind the rack. Whatever heat comes out here has to be dealt with by the hall's air conditioner. The bar shows how much of its strength is used up.",
        standard="The hall behind the rack. In this example its air conditioner can take 16 kW from this rack. The bar shows how much of that is used.",
        expert="Room heat budget for this rack, 16 kW."), gauge="right"),
    _r("front-air", "airflow", "Air in front", (2, 16, 13, 22), dict(
        novice="The air that the computers draw in. Yellow stands for this air. In a closed rack it can be much warmer than the hall. The bar rises with the temperature.",
        standard="Air at the inlet of the servers. In an open rack it's as warm as the room, and in the closed rack always 4 degrees warmer than the water, by this twin's arithmetic.",
        expert="Server inlet. Enclosed: supply + 4 K in this model."), gauge="up"),
    _r("servers", "server", "Eight servers", (20, 16, 19, 22), dict(
        novice="Eight strong computers, one above the other. Each gives off as much heat as four strong hair dryers. A dark one is switched off, because there is nowhere for its heat to go.",
        standard="Eight servers of 8 kW each. Their own fans draw the air through. Dark ones are switched off because nothing could take their heat.",
        expert="8 × 8 kW, front to back airflow."), grid=[1, SERVERS]),
    _r("hot-air", "airflow", "Air behind", (44, 16, 14, 22), dict(
        novice="The air that the computers blow out, 20 degrees warmer than it went in. Orange stands for heat on this map, and for the trouble that heat makes.",
        standard="Exhaust air, 20 degrees above the inlet. Orange stands for heat, and for trouble.",
        expert="Exhaust, inlet + 20 K."), gauge="up"),
    _r("cooler", "exchanger", "Cooler in the door", (63, 16, 15, 22), dict(
        novice="Works like the radiator of a car, the other way round: water runs through thin pipes, and the hot air that passes between them gives its heat to the water.",
        standard="An air-to-water heat exchanger in the rear door. The further the hot air is above the water, the more heat it can take out.",
        expert="Air-to-liquid coil. Duty scales with approach.")),
    _r("water", "liquid", "Cooling water", (84, 16, 14, 22), dict(
        novice="The water that carries the heat out of the building. How warm it may be decides what it costs to make.",
        standard="The building's water loop. The ordinary door needs about 20 °C. The closed rack takes 32 to 36 °C.",
        expert="Facility water supply: 20 °C conventional, 32 to 36 °C eRDHx.")),
    _r("chiller", "cooling", "Chiller", (84, 2, 14, 9), dict(
        novice="A very large refrigerator that makes cold water. It uses a lot of electricity.",
        standard="A compressor plant that makes water colder than the weather allows. The main cost of cooling in most halls.",
        expert="Mechanical cooling. The energy the eRDHx avoids.")),
    _r("tower", "facility", "Roof tower", (84, 44, 14, 8), dict(
        novice="Lets the wind and a little evaporating water cool the loop. Cheap to run, but it can't make the water cold on a warm day.",
        standard="A cooling tower: fans, and some water that evaporates. It delivers water of 32 to 36 °C nearly everywhere, and it can't go much below the weather.",
        expert="Evaporative heat rejection, no compressor.")),
    _r("fans", "fan", "Door fans", (63, 44, 15, 8), dict(
        novice="They push the cooled air into the passage and back to the front. If they stop, nothing in the closed rack moves.",
        standard="Fans in the closed rack that drive the cooled air back to the front. An ordinary door can do without, since the servers' own fans push the air out.",
        expert="Recirculation fans. Redundancy not published.")),
    _r("passage", "airflow", "Passage back to the front", (2, 44, 56, 8), dict(
        novice="The way back for the air, inside the closed rack. On the map it runs below the computers. An open rack has none.",
        standard="The path inside the enclosure along which the cooled air returns to the front of the servers. The map draws it below them, and in the rack it may run along the side.",
        expert="Return path inside the enclosure.")),
]

ANATOMY = IdeaAnatomy(
    id="erdhx", name="Dell PowerCool eRDHx", tagline="A closed rack with a cooler in its back door",
    height=54, left_caption="Front of the rack", right_caption="Back of the rack, and the building's water",
    kind_labels={"room": "the hall", "airflow": "air", "server": "servers", "exchanger": "cooler", "liquid": "water", "cooling": "chiller", "facility": "tower on the roof", "fan": "fans"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Computers turn electricity into heat, and in a big hall most of the trouble is getting rid of it. One way is a cooler in the back door of the cabinet, with cold water in it. The water has to be cold "
               "because the air that comes out goes into a hall where people work. Dell had another idea and closed the cabinet. The air goes round inside and never comes out, so it may be as warm "
               "as computers can bear, around 40 degrees. Then lukewarm water is cold enough, and that costs very little to make.",
        plain="A cabinet for computers that is closed on all sides. The air goes round inside through a cooler. Since nobody has to stand in it, it may be 40 degrees warm, and water of 34 degrees can cool it.",
        standard="The PowerCool eRDHx is a closed rack with a cooler and fans in its back door. The air goes round inside and never meets the room, so it may be as warm as the servers allow, up to 40 °C. For that, "
                 "water of 32 to 36 °C is cold enough, and a cooling tower can supply it without a chiller. The price is that the rack has no room to help it out when its fans stop.",
        technical="Enclosed rear door heat exchanger, up to 80 kW a rack at 36 °C facility water and A3 inlet air. Recirculation decouples the inlet from the room, so the coil sees hotter exhaust and works with "
                  "warm water. No ride-through from the room.",
        expert="80 kW, 32 to 36 °C supply, A3 inlet, sealed loop. Chillerless, and single-threaded on its own fans."),
    stats=[Stat(label="Takes", value="up to 80 kW from one rack"), Stat(label="Water", value="32 to 36 °C"), Stat(label="Air for the servers", value="up to 40 °C, class A3"), Stat(label="Given to the room", value="nothing"),
           Stat(label="Servers in a rack", value="up to 8 dense ones, by Dell"), Stat(label="Energy for cooling", value="up to 60% less, by Dell")],
)
