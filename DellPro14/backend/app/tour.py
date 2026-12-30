"""The Dell Pro 14's tour: down through the parts to the module, and the bill for getting there."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "three-screws-more-and-the-board-stays"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A walk through a laptop repair, from the bottom cover to a worn socket.",
            standard="Six stops through the change of a USB-C port on the Dell Pro 14, and what is left to throw away at the end.", expert="PC14250: USB-C module replacement, teardown and scrap."),
    beats=[
        beat("two-busy-ports", "The two busiest sockets", "Two ports that do everything", ["usb-module"], dict(
            novice="On the right are the two sockets this laptop is charged and connected through. They look alike and are used many times a day. Sooner or later one of them gets loose.",
            standard="On the right, the two USB-C ports. Charging, docking and screens all go through them, so they are the first sockets to wear.",
            expert="Two USB-C ports, right of the map: charge, dock, display. First to wear."), ms=20_000),
        beat("parts-in-order", "A laptop laid out as a queue", "What lies in front of them", ["base-cover", "screws"], dict(
            novice="The rest of the laptop is drawn as a queue, in the order in which a technician meets it. The bottom cover is first. In the box below there is one blue cell for every screw.",
            standard="Everything else stands in the order of a repair, starting with the bottom cover. The cells below are the screws, 34 of them.",
            expert="Teardown order from the base cover. 34 screws, one cell each."), whole=True, ms=20_000),
        beat("a-loose-plug", "Monday: the plug falls out", "One port no longer grips", ["port-tb4", "port-usb"], dict(
            novice="One port has gone loose. The other one still charges, so there is time to call someone.",
            standard="One port no longer holds its plug, and the second one carries on. The repair can be planned.", expert="One port worn, the other in service. Repair can be scheduled."), ms=18_000),
        beat("cover-and-battery", "Fourteen screws in", "Cover and battery off", ["base-cover", "battery", "screws"], dict(
            novice="The cover is off and the battery is out. Fourteen cells have turned yellow. Owners may go this far themselves. What else has to be moved to get at a loose socket?",
            standard="Cover and battery take 14 screws, and an owner may do this much. The port is still nowhere in sight.", expert="14 screws, still within CRU scope."), whole=True, ms=24_000,
             question=question(L, dict(novice="The loose socket has to be changed. What else must come out before it can be reached?",
                                       standard="The USB-C port is worn. What comes out before the module can be changed?", expert="Access to the USB-C module requires removing what?"),
                               [(dict(novice="Nothing more, it can be reached once the cover is off", standard="Only the base cover", expert="Base cover only"), False),
                                (dict(novice="Nothing more than the cover and the battery that are out already", standard="The base cover and the battery", expert="Base cover and battery"), False),
                                (dict(novice="Almost everything, the main circuit board included", standard="Almost everything, the system board included", expert="Full teardown including the board"), True)],
                               dict(novice="The part with the sockets is on the hidden side of the main board, so the board has to come out and be turned over.",
                                    standard="The module is screwed to the underside of the system board, and the board cannot be turned over while it is in the laptop.",
                                    expert="Bottom-side mount: board out first."))),
        beat(SIGNATURE_STEP_ID, "Three screws more, and the board stays", "Three more screws, and the board stays", ["system-board", "usb-module", "bin", "soldered-bin"], dict(
            novice="Everything is out, and the main board is lying upside down. If the sockets were melted onto it, the board would go in the bin, as the orange box in the middle says. Here "
                   "three more small screws are undone and only the little part with the sockets goes. The board is used again. Compare the two boxes at the bottom: that difference is "
                   "what the design is for.",
            standard="The board came out at 31 screws. With soldered ports it would now be replaced. Three more screws free the module, and the module is all that goes in the bin. The two boxes at "
                     "the bottom show the difference: a board there, a small part here.",
            expert="31 to pull the board either way, 3 more to swap the module. Scrap: one module against one board."), whole=True, ms=36_000),
        beat("the-work-is-the-same", "The part got smaller, the work did not", "A shorter way, and what it still costs", ["heat-sink", "screws", "bin"], dict(
            novice="Leaving the cooling metal on the board saves four screws. The other thirty come out and go back in, the start-up settings are typed in again, and it takes a trained person. If "
                   "you pay for the work and not only for the part, a loose socket is still a real repair.",
            standard="With the heat sink left on, 30 screws are undone and 30 go back. The BIOS settings are entered again and a technician is paid. Under the map on the first page you can see how "
                     "much shorter the other repairs are.",
            expert="30 screws with the heat sink on, plus reassembly and BIOS setup. FRU labour is unchanged; compare the CRU jobs in the what-if."), whole=True, ms=28_000),
    ],
)
