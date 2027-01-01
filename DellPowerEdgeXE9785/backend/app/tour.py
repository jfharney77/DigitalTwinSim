"""The tour: a tall server, a rack that fills up with power before it fills up with servers, and the day that changes."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "room-but-no-power"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk around a very tall server, to find out what its height really costs.",
            standard="Seven stops: why the XE9785 is ten units tall, and what that costs in a rack of 40 kW and of 90.", expert="XE9785: height against power in a 42U rack."),
    beats=[
        beat("twenty-fans", "Eight chips, twenty fans", "Eight hot chips and twenty fans", ["server", "gpus", "gpu-fans"], dict(
            novice="On the left is one server with its lid off. The yellow squares are its eight graphics chips. Each makes as much heat as a small oven. The blue squares are fans, "
                   "twenty of them, and they are all that keeps the chips from overheating.",
            standard="The XE9785 with its eight graphics chips of 1,400 W in yellow and its twenty fans in blue. There is no liquid in it.",
            expert="8 × 1.4 kW, 20 fans, air only."), ms=22_000),
        beat("the-price-is-height", "Air wants height", "Ten units tall, and 17.4 kilowatts", ["server", "low", "psus"], dict(
            novice="Air needs tall fins and wide openings. So this server is ten units tall. Its sister at the bottom left has the same chips and cools them with liquid, and it is three. "
                   "It looks as if somebody has wasted a lot of space.",
            standard="Ten units for air, three for liquid, with the same eight chips. The server draws about 17.4 kW, and that is an estimate.",
            expert="10U against 3 OU. About 17.4 kW, estimated.")),
        beat("the-first-goes-in", "Two scales beside each other", "The first server", ["rack", "place-1", "budget"], dict(
            novice="Here is the rack, and beside it the power that the room can give it. The first server goes in at the bottom. It takes a quarter of the free height. On the "
                   "right, the power has jumped to more than two fifths.",
            standard="One server takes 10 of 40 free units and 17.4 of 40 kW. The two scales do not rise at the same speed.",
            expert="1 node: 25% of the height, 43.5% of the power."), whole=True, ms=20_000),
        beat("the-second", "Half the height is left", "The second server", ["place-2", "budget"], dict(
            novice="The second server is in. The rack is half full. A third one stands on its pallet, already paid for.",
            standard="Two servers: 20 of the 40 free units. A third has been delivered.", expert="2 nodes, 20U free."), whole=True, ms=24_000,
             question=question(L, dict(novice="The rack has space for four of these servers, and the room gives it 40 kilowatts. One server draws 17.4. How many can run?",
                                       standard="40 free units and 40 kW. A server needs 10 units and 17.4 kW. How many run?", expert="40U, 40 kW; 10U and 17.4 kW a node. n?"),
                               [(dict(novice="Four, because there is space for four", standard="4", expert="4, by height"), False),
                                (dict(novice="Three, with a little less power for each", standard="3", expert="3, capped"), False),
                                (dict(novice="Two, because the power is gone after that", standard="2", expert="2, by power"), True)],
                               dict(novice="Two servers draw 34.8 kilowatts. A third would make 52.2, and the room gives 40.",
                                    standard="Two draw 34.8 kW. Three would draw 52.2.", expert="floor(40 / 17.4) = 2."))),
        beat(SIGNATURE_STEP_ID, "Room for a third, and no power", "Room for a third, and no power for it", ["rack", "place-3", "budget", "waiting"], dict(
            novice="Look at the two scales. The power on the right is nearly at the top. The rack is only half full, and it will stay that way. The third server goes back into its box. So "
                   "what did the height cost? Here it cost nothing. If these servers were lower, the empty part would just be bigger.",
            standard="A third server would need 52.2 kW, and there are 40. The rack ends at its power, with 20 units empty. The height that air asks for is taken from space that could not "
                     "be used anyway.",
            expert="Power-bound at two nodes. 20U stranded, so the 10U form factor has no marginal cost."), whole=True, ms=36_000),
        beat("low-ones-stop-too", "Lower servers stop at the same place", "Low servers would get no further", ["low", "place-1", "budget"], dict(
            novice="To check that, imagine servers of three units with the same hunger for power. Two of them sit at the bottom, and the power is just as full. There are still only two.",
            standard="The same test with three units a server: still two, and 34 units empty.", expert="3U nodes at equal draw: still two."), whole=True, ms=20_000),
        beat("the-day-it-costs", "The day the height costs something", "More power, and now the height costs", ["rack", "budget", "low"], dict(
            novice="Two years later the room gives 90 kilowatts. Four servers fill the rack to the top. Now there is power for a fifth and no space for it, and the low sister with liquid "
                   "would win. Try your own room under the map on the first page.",
            standard="At 90 kW four servers fill the rack, and 20.4 kW are left that nothing can use. From here on the version with liquid does better. The panel on the first page "
                     "finds the turning point for your room.",
            expert="90 kW: height-bound at four, 20.4 kW stranded. DLC territory."), whole=True, ms=26_000),
    ],
)
