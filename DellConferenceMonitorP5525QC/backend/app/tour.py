"""The P5525QC's tour: from a computer under the table to one lead for everything."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-lead-to-the-wall"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A look behind the screen of a meeting room, at the leads that nobody wants to see.", standard="Seven stops behind the P5525QC, following seven leads.",
            expert="P5525QC: Micro PC bay and shared mains."),
    beats=[
        beat("behind-the-screen", "Behind the screen", "The back of a very large screen", ["screen"], dict(
            novice="You are standing behind a very large meeting-room screen. The wall is on the left and the room is on the right. The people in the meeting would be on the far side.",
            standard="The P5525QC from behind, with the wall's sockets on the left and the room on the right. The picture is on the side you can't see.", expert="P5525QC, rear. Wall left, room right."), ms=20_000),
        beat("seven-leads", "Seven leads", "Seven leads to place", ["mains-1", "net-1", "net-2", "mains-2"], dict(
            novice="A room like this needs seven leads: electricity and network for the screen, the same for the computer, two between the computer and the screen, and one for a guest. The four sockets on the left are where the wall comes in.",
            standard="Seven leads: mains and network for each of the two machines, picture and USB between them, and one for a visitor. Four of them start at the wall.", expert="7 leads, 4 of them to the wall."), whole=True, ms=20_000),
        beat("under-the-table", "Under the table", "The usual room", ["shelf", "mains-2", "mains-count"], dict(
            novice="This is how most rooms are. The computer lies on a shelf, and all seven leads are in the open. The number on the right counts the electricity leads: two. Now look at the empty space in the back of the screen. A small computer fits in it, but it still needs electricity.",
            standard="The computer lies on a shelf, two mains leads reach the wall and nothing is hidden. The screen's back has a space the size of a small desktop. A computer in it would still need power.",
            expert="Baseline: PC on a shelf, 2 mains, 0 concealed. The bay is empty."), whole=True, ms=26_000,
             question=question(L, dict(novice="The computer is put into the back of the screen. Where does its power block plug in?", standard="The computer goes into the holder. Where does it get its power?", expert="PC in the bay: power source?"),
                               [(dict(novice="Into a second socket in the wall, as before", standard="A second wall socket", expert="Second wall feed"), False),
                                (dict(novice="Into an electricity socket inside the back of the screen", standard="An outlet inside the back of the screen", expert="Internal AC outlet"), True),
                                (dict(novice="Into the USB-C socket, the one that charges laptops", standard="The USB-C port, which gives 90 W", expert="USB-C PD, 90 W"), False)],
                               dict(novice="The screen has a real electricity socket in its back, made for the computer's power block. The USB-C socket is for a guest's laptop.",
                                    standard="Number 10 on the back is an AC outlet for the computer's adapter. The USB-C port charges a visitor's laptop.", expert="Rear AC outlet, 2.4 A, for the PC's adapter."))),
        beat(SIGNATURE_STEP_ID, "One lead to the wall", "The computer moves into the screen", ["holder", "outlet", "inlet", "mains-count"], dict(
            novice="The computer slides into the screen, and the lead of its power block goes into the socket right beside it. Follow the yellow lines. One comes from the wall, and the other never leaves the screen. The lead under the table is gone, and so are the picture and USB leads that crossed the floor. For "
                   "the whole room, one electricity lead reaches the wall.",
            standard="The computer slides in and its adapter plugs into the outlet beside it. One yellow line comes from the wall and the other stays inside the screen. Three of the seven leads are now behind it, and the mains leads at the wall have gone from two to one.",
            expert="PC in the bay on the internal outlet. 3 of 7 concealed, wall mains 2 to 1."), whole=True, ms=36_000),
        beat("the-visitors-lead", "One lead stays out on purpose", "A visitor plugs in one cable", ["visitor-laptop", "usb-c"], dict(
            novice="A guest plugs in one cable. The laptop's picture comes up and the laptop is charged. This cable can't be hidden, because it is there to be picked up.",
            standard="One USB-C lead takes a visitor's picture and gives up to 90 W back. It stays in the open because it is meant to be used.", expert="Visitor USB-C, 90 W PD, stays exposed."), whole=True, ms=20_000),
        beat("mending-from-behind", "Harder to mend", "The computer has to be mended", ["holder", "lock-slot"], dict(
            novice="When the computer fails, someone has to get behind the screen, open the lock and slide the tray out. If the screen hangs flat against a wall, that is only possible if somebody thought of it when it was hung.",
            standard="A failed computer has to be reached from behind: lock, holder, leads. On a wall mount that needs room which has to be planned.", expert="Rear service access; plan mount clearance."), whole=True, ms=20_000),
        beat("everything-on-one-lead", "Everything hangs on it", "The one lead is pulled out", ["mains-1", "inlet", "outlet", "holder"], dict(
            novice="Someone pulls out the one lead, and screen and computer go off together. Before, only one of them would have stopped. So cover that socket or put a label on it. On the first page, under the map, you can try the other accidents.",
            standard="One lead pulled, and both stop, the computer without a shutdown. With two leads one would have gone on. Mark or cover that socket. The other faults are under the map on the first page.",
            expert="Shared feed lost: both down, unclean. Protect the socket or add a UPS."), whole=True, ms=26_000),
    ],
)
