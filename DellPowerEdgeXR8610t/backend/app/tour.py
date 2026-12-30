"""The XR8610t's tour: two fillings of one box, a fault in each, and the site that needs the other kind."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "slots-traded-for-servers"
_ALL = ["place-1", "place-2", "place-3", "place-4"]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short look into a small box at the foot of a mast, and what fits in it if the servers are made flat.",
            standard="Seven stops through the XR8000r box, filled first with tall sleds and then with flat ones.", expert="XR8000r: 2 × XR8620t against 4 × XR8610t."),
    beats=[
        beat("the-box", "A box with four places", "A box for servers that slide in", [*_ALL, "psu-1", "psu-2"], dict(
            novice="Imagine a small metal cabinet at the foot of a radio mast. There is room for one box in it, and this is the box from the front. It has four places for servers and two power supplies on the right.",
            standard="The XR8000r from the front: 2U high, with four places and two power supplies that all servers share.",
            expert="XR8000r: four positions, two shared PSUs."), ms=20_000),
        beat("one-sled", "A server like a drawer", "A sled is a whole server", ["sled", "extra-slots", "slot-1", "processor", "memory"], dict(
            novice="Each server is a drawer, called a sled. Below you see one opened. There is a flat kind and a tall kind. They have the same processor and the same memory. The tall one has the strip on top as well, with two "
                   "more places for cards.",
            standard="A sled is a complete server. The flat one and the tall one share the same processor socket and eight memory slots. The strip on top, with two more card slots, belongs to the tall one only.",
            expert="Same socket and DIMM count; the 2U sled adds slots 2 and 3."), whole=True),
        beat("two-tall", "Two tall ones fill it", "Two tall sleds", [*_ALL, "servers", "slots"], dict(
            novice="Two tall sleds are in the box now, in blue. The counters on the right show two servers.",
            standard="Filled with two tall sleds, the box has two servers. Each covers an upper and a lower place.",
            expert="2 × XR8620t fitted."), whole=True, ms=18_000),
        beat("half-gone", "One fault, half the site", "One of the two stops", [*_ALL, "servers"], dict(
            novice="One of them stops in the night. Half of the site is dark until somebody comes. So the owner thinks about four flat ones instead. Before you see them, one question.",
            standard="One tall sled fails, and half of the site goes with it. Four flat sleds would fit in the same box. What would they change?",
            expert="Fault domain 50%. Alternative: 4 × 1U."), whole=True, ms=24_000,
             question=question(L, dict(novice="The box takes two tall servers or four flat ones. With which of them does it have room for more cards?",
                                       standard="The box holds four flat sleds or two tall ones. Which filling has more card slots?", expert="More PCIe slots: 4 × 1U or 2 × 2U?"),
                               [(dict(novice="With four flat ones, because there are more servers", standard="Four flat ones", expert="4 × 1U"), False),
                                (dict(novice="With two tall ones, because each takes three cards", standard="Two tall ones", expert="2 × 2U"), True),
                                (dict(novice="It is the same, because the box is the same size", standard="Both the same", expert="Equal"), False)],
                               dict(novice="Two tall servers with three places each make six. Four flat ones with one place each make four.",
                                    standard="Two times three is six, and four times one is four.", expert="2 × 3 = 6, 4 × 1 = 4."))),
        beat(SIGNATURE_STEP_ID, "Slots traded for servers", "Four flat sleds", [*_ALL, "servers", "slots", "slot-1"], dict(
            novice="Four flat servers, in yellow, in the box that held two. Look at the two counters. Servers went up from two to four, and card slots went down from six to four. A server has to have some height for cards. "
                   "These gave that height up, and a whole second server fits into it.",
            standard="The same four places now hold four servers with 128 cores, and four card slots in place of six. A tall sled spends its second unit of height on two slots. Here that height holds another server.",
            expert="Hosts 2 to 4, cores 64 to 128, slots 6 to 4. The second U becomes a host."), whole=True, ms=34_000),
        beat("a-quarter-gone", "One fault, a quarter of the site", "One of the four stops", [*_ALL, "servers", "slots"], dict(
            novice="One of the four stops, and three go on. The site loses a quarter. It has three slots left, exactly as many as the other box had after its fault.",
            standard="One flat sled fails and three quarters of the site go on. After one fault, both boxes have three slots left, and this one has three servers and not one.",
            expert="Fault domain 25%; 3 slots either way after one fault."), whole=True, ms=20_000),
        beat("three-in-one", "When flat is wrong", "One tall and two flat", [*_ALL, "extra-slots", "slot-1", "slots"], dict(
            novice="Some jobs need several cards in the same server, or one strong card. A flat server can't do that. It has one slot, for a card of up to 45 watts, and it isn't made for hard frost. For such a job take a tall one, "
                   "and fill the rest of the box with flat ones.",
            standard="Three cards in one server take a tall sled, however many flat ones there are. So does a card of more than 45 W, or a cabinet below -5 °C. The two kinds can share a box. Try the fillings under "
                     "the map on the first page.",
            expert="More than one card per host, more than 45 W, or below -5 °C: XR8620t. Mix is allowed."), whole=True, ms=28_000),
    ],
)
