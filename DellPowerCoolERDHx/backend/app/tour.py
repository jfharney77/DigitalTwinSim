"""The tour: the same eight servers with cold water, with warm water, and with a closed rack around them."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "warm-water-is-enough"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk around a cabinet full of hot computers, to find out how lukewarm water can cool them.",
            standard="Seven stops around a rack: an open one, a door with cold water, a door with warm water, and a closed rack.", expert="eRDHx: enclosure against supply temperature."),
    beats=[
        beat("a-rack-breathes", "A rack breathes", "Air in at the front, out at the back", ["front-air", "servers", "hot-air"], dict(
            novice="Here is a cabinet with eight strong computers, cut open from the side. Cool air goes in on the left, in yellow. Hot air comes out on the right, in orange. All of that heat has to go somewhere.",
            standard="A rack from the side. Air enters on the left and leaves 20 degrees warmer. Eight servers put 64 kW into it.",
            expert="8 × 8 kW, 20 K rise, front to back."), ms=20_000),
        beat("two-temperatures", "Two different tastes", "People like 25 degrees, servers don't mind 40", ["room-front", "servers"], dict(
            novice="Two numbers matter here. The people in the hall want it at 25 degrees. The computers would be fine with 40. As long as both share the same air, the people decide.",
            standard="The hall is kept at 25 °C for people. The servers may breathe 40 °C. While they share their air, the lower number counts.",
            expert="25 °C room against 40 °C A3 inlet."), whole=True, ms=20_000),
        beat("cold-water", "A door with cold water", "An ordinary door with cold water", ["cooler", "water", "chiller", "room-behind"], dict(
            novice="An ordinary cooler in the back door. The air leaves it as cool as the hall. For that the water has to be 20 degrees, and a chiller has to run to make it so.",
            standard="The ordinary door lets its air out into the hall, so that air must be at 25 °C. That takes water of 20 °C from a chiller.",
            expert="Conventional RDHx, 20 °C supply, room neutral."), whole=True, ms=22_000),
        beat("warm-water-fails", "The same door with warm water", "The same door with warm water", ["cooler", "water", "tower", "servers"], dict(
            novice="Now the chiller is off, and the water comes from the roof at 34 degrees. It catches less than half of the heat. The rest goes into the hall, and five of the eight computers have to stay off.",
            standard="With water of 34 °C from the tower the door catches 46 percent. The room bears the rest from three servers, and five stay off.",
            expert="34 °C supply: 46% capture, 3 of 8 servers."), whole=True, ms=24_000,
             question=question(L, dict(novice="Dell cools all eight computers with this same warm water. What does Dell change?", standard="Dell runs all eight servers with the same water of 34 °C. What makes that possible?",
                                       expert="Same 34 °C supply, all 8 servers. What changed?"),
                               [(dict(novice="It blows more air through the cooler with stronger fans", standard="Stronger fans push more air through the cooler", expert="Higher airflow"), False),
                                (dict(novice="It keeps the air inside, so that it need not suit the people in the hall", standard="The air stays in the rack, so it need not be fit for the room", expert="Enclosure: inlet decoupled from the room"), True),
                                (dict(novice="It lets the water run through faster", standard="The water flows faster", expert="Higher water flow"), False)],
                               dict(novice="If the air never comes out, it may be as warm as the computers can bear. And very hot air can give its heat to lukewarm water.",
                                    standard="Air that stays inside may be 38 °C in front of the servers and 58 °C behind them. Against 58 °C, water of 34 °C is cold.", expert="Recirculated 58 °C exhaust against 34 °C supply."))),
        beat(SIGNATURE_STEP_ID, "Warm water is enough", "The same water, and the rack is closed", ["front-air", "hot-air", "cooler", "fans", "passage"], dict(
            novice="Follow the yellow line. The air leaves the cooler, goes through the fans and the passage, and is back in front of the computers. It never meets the hall. So it can settle at 38 degrees, "
                   "which would be awful for people and is fine for these machines. Behind them it is 58, and next to that the same water that failed a moment ago is cold. All eight run, and the hall is as cool as before.",
            standard="The air goes in a circle and never meets the room. It settles at 38 °C in front and 58 °C behind the servers. The water is the same as in the step before, 34 °C, and now it takes all 64 kW. What changed "
                     "is who has to live with the air.",
            expert="Closed loop: 38 °C in, 58 °C out, 24 K to the supply. 64 kW captured, no chiller, zero room load."), whole=True, ms=36_000),
        beat("a-hot-week", "Close to the edge", "A hot week", ["water", "front-air", "tower"], dict(
            novice="In a hot week the water from the roof warms up to 36 degrees, and the air inside follows it to 40. That is the most these computers may breathe.",
            standard="Water of 36 °C brings the air to 40 °C. Both are the limit, Dell's for the water and the class's for the air.",
            expert="36 °C supply, 40 °C inlet. No margin."), whole=True, ms=20_000),
        beat("nobody-to-help", "The price: alone with its air", "The fans stop", ["fans", "passage", "servers"], dict(
            novice="And now the fans stop. An open cabinet could still breathe the air of the hall for a while. This one has only the air inside, and that gets too hot right away. All eight computers switch off. "
                   "So before you buy one, ask what happens when a fan breaks.",
            standard="When the fans fail, a closed rack has no room to fall back on. All eight servers stop. Dell's pages don't say how many spare fans there are, and that is the first question to ask. Try the warmest "
                     "water yourself under the map on the first page.",
            expert="No thermal ride-through. Ask for fan and pump redundancy."), whole=True, ms=24_000),
    ],
)
