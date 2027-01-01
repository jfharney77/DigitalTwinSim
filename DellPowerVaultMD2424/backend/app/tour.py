"""The MD2424's tour: up to the noon when nothing is lost and nothing can be read, and the way back."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "whole-and-out-of-reach"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk around a box of drives, to see what happens to its data on the day the server beside it breaks.",
            standard="Six stops around the MD2424, up to the moment when all its data is whole and out of reach, and back.", expert="MD2424: host failure, recable, foreign import."),
    beats=[
        beat("the-whole-room", "A shelf between two servers", "A box of drives that does no thinking", ["shelf"], dict(
            novice="In the middle stands a box with 24 drives. To its left and right are two servers. The box is the product, and it is a very plain one: drives, power, and two modules for cables.",
            standard="The PowerVault MD2424 stands in the middle, with 24 drives, two modules and two supplies. It has no controller.", expert="MD2424 between two hosts. No controller."), ms=20_000),
        beat("one-card-in-charge", "One card does the thinking", "Two cables to one card", ["first-card", "module-1", "module-2"], dict(
            novice="Two cables go to a card in the server on the left. The card decides which piece of data goes on which drive. The box can't do that by itself.",
            standard="Both modules are cabled to one RAID card in one server. Dell's rule is one server to a shelf.", expert="Both EMMs to one PERC, one host."), ms=22_000),
        beat("a-good-morning", "Everything in reach", "An ordinary morning", ["first-server", "shelf-drives", "reach"], dict(
            novice="It is nine in the morning, and everything is green. There are 180 terabytes on the shelf and 20 inside the server, and people work with them. The second server has power and stands ready.",
            standard="Nine in the morning: 200 TB in reach, 180 of them on the shelf. The spare on the right is switched on and connected to nothing.", expert="200 TB online, spare idle."), whole=True, ms=24_000,
             question=question(L, dict(novice="Now the server on the left breaks down, and the shelf is undamaged. How much of the shelf's data can the server on the right read?",
                                       standard="The server fails, and its MD2424 is undamaged. How much of the shelf's data can the server beside it read?", expert="Host down, shelf fine. What does the other host see?"),
                               [(dict(novice="All of it, because the drives are fine", standard="All of it", expert="Everything"), False),
                                (dict(novice="Half of it, through the second module", standard="Half, through the second module", expert="Half, via EMM 2"), False),
                                (dict(novice="None of it, until somebody moves the cables", standard="None, until the cables are moved", expert="Nothing until recabled"), True)],
                               dict(novice="Both cables go to the broken server. The other one isn't connected to the shelf at all.",
                                    standard="Both modules are cabled to the one server, and the spare has no path to the shelf.", expert="Single-host cabling: no second path."))),
        beat(SIGNATURE_STEP_ID, "Whole, and out of reach", "The server dies, and the data is whole", ["shelf-drives", "first-card", "reach"], dict(
            novice="It is noon, and the server is dead. Every drive in the shelf is healthy, and nothing has been lost. And the bar at the bottom left stands at zero. The only card that could read the drives has "
                   "no power. Safe and useful are two different things, and just now this data is only safe.",
            standard="The mainboard has failed. All 24 drives are healthy, 0 TB are lost, and 0 TB can be read. The spare stands half a meter away with no path to them. This is what it means that the shelf has no "
                     "controller of its own.",
            expert="0 TB lost, 0 TB online. The shelf shares its host's fate, though not its damage."), whole=True, ms=36_000),
        beat("found-and-foreign", "The cables move first", "The cables move, and still nothing", ["module-1", "module-2", "spare-card", "shelf-drives"], dict(
            novice="Forty minutes later somebody has moved both cables. The new card sees the drives and calls them foreign, because it didn't set them up. It is careful: it asks before it touches anything.",
            standard="After 40 minutes both cables are on the spare. Its card marks the drives as foreign and waits to be told.", expert="T+40: recabled, foreign, not yet imported."), whole=True, ms=24_000),
        beat("back-without-copying", "Back, for the price of a wait", "The spare takes the drives in", ["spare-card", "shelf-drives", "first-drives", "wait"], dict(
            novice="One yes, and the shelf is green again. Nothing was copied. What it cost was 50 minutes and a person who was there. If the nearest one had been asleep, it would have been a night. And the 20 "
                   "terabytes inside the dead server are still blue, because nobody can move those with a cable.",
            standard="After the import 180 TB are back, with nothing copied. The price is 50 minutes and somebody on the spot. The 20 TB inside the first server wait for a new mainboard, and writes still held in the "
                     "first card's memory need a check.",
            expert="T+50: 180 TB online. RTO is set by hands on site. Internal 20 TB and the preserved cache stay behind."), whole=True, ms=30_000),
    ],
)
