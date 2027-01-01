"""The tour: up to the server that stands open and still runs, and the day on which the arm is in the way."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "open-and-still-running"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk around two servers, to see what a folding arm for cables is good for, and when it is a nuisance.",
            standard="Seven stops: one fan and one power supply, each changed on a server with the arm and on one without.", expert="CMA: lid access against rear access."),
    beats=[
        beat("two-servers", "A rack from above", "Two servers and their cables", ["rack-a", "rack-b", "strip-a", "strip-b"], dict(
            novice="You are looking down into a rack. People stand at the bottom of the picture. The sockets are at the top. Between them lie two servers of the same kind, each with ten cables behind it.",
            standard="A rack in plan view: aisle at the bottom, sockets at the top. Servers A and B are the same, down to the ten cables.", expert="Plan view, front at the bottom. Identical hosts."), ms=20_000),
        beat("the-arm", "A folding arm", "The arm goes on one of them", ["cables-a", "rack-a"], dict(
            novice="Server A gets an arm behind it, folded flat, and the cables are laid into it. It takes up about as much room as a pen is long.",
            standard="Behind server A the arm is folded up with the cables in it. It needs 129 mm more room, by Dell's figures for an R760.", expert="CMA stowed: 129 mm on an R760."), ms=20_000),
        beat("a-fan-fails", "One fan each", "In each a fan has failed", ["rack-a", "rack-b", "running"], dict(
            novice="In both servers a fan has stopped. They still run, but the fan has to be changed, and it is under the lid. So each has to be pulled out toward you, away from its cables.",
            standard="Both servers have lost a fan and run on the others. The lid can only be opened in the aisle, so both have to come out.", expert="Failed fan in A and B. Both must be extended."),
             whole=True, ms=24_000,
             question=question(L, dict(novice="Server A is pulled out toward the front with ten cables at its back. How many of them have to be unplugged first?",
                                       standard="Server A has the arm. How many of its ten cables come off before it is drawn out?", expert="Cables to detach on host A before extension?"),
                               [(dict(novice="All ten, because the server moves away from the sockets", standard="All ten", expert="10"), False),
                                (dict(novice="The two for power, because nobody opens a running server", standard="The two power cords", expert="2, power only"), False),
                                (dict(novice="None", standard="Not one", expert="0"), True)],
                               dict(novice="The arm unfolds behind the server and gives every cable the length it needs. The server doesn't even stop.",
                                    standard="The arm unfolds and carries all ten along, power included.", expert="CMA provides the service loop: 0."))),
        beat(SIGNATURE_STEP_ID, "Open, and still running", "Server A comes out and goes on working", ["aisle-a", "cables-a", "rack-a"], dict(
            novice="Follow the yellow line from the top to the bottom. It passes through the arm, through the empty place in the rack, and ends at the server in the aisle. The server is open, somebody has a hand in it, and "
                   "it is still doing its work. The counter in the middle says zero. No cable was pulled, so none can go back into the wrong hole. That is what the arm is for.",
            standard="Server A stands open in the aisle with all ten cables on, and it is running. The old fan comes out and the new one goes in. The count of cable moves is zero. Whether a fan may be changed on a running "
                     "server depends on the model, so check its guide.",
            expert="Host A in service position, powered, 0 cable touches. Hot-swap permission is per model."), whole=True, ms=40_000),
        beat("the-other-one", "The other one stops", "Server B has to stop first", ["aisle-b", "cables-b", "running"], dict(
            novice="Now server B. Ten orange squares are ten cables that had to come off, and the server is dark. All of them have to go back afterward, each into its own hole.",
            standard="Server B is off, and all ten cables are loose. Together with plugging them in again that makes 20 moves of the hand for one fan.", expert="Host B: down, 10 off, 20 touches in all."), whole=True, ms=24_000),
        beat("in-the-way", "The arm in the way", "Now the arm is in the way", ["supply-a", "supply-b", "cables-a", "pieces"], dict(
            novice="A year later it is a power supply, and that one comes out at the back. At server B a hand simply reaches in. At server A the arm hangs in front of it. Four pieces have to come off first. For this job the "
                   "server without the arm is the easier one.",
            standard="The outer supply is changed from behind. B needs one cord pulled. At A the tray, both halves of the arm and a bracket come off before that. The arm helps with everything under the lid and "
                     "hinders everything at the back.",
            expert="Rear PSU: B trivial, A needs 4 CMA pieces off (right-hand mount)."), whole=True, ms=30_000),
        beat("which-jobs", "Which work do you do", "Now the arm is in the way", ["running", "moves-a", "moves-b", "pieces"], dict(
            novice="So the choice depends on the work. A server that may never stop wants the arm. A hall of servers that can take over from one another is better off without it. Try your own repair under the map on the first "
                   "page.",
            standard="Take the arm for servers that can't stop, and hang it on the side away from the supplies. Leave it out where servers may stop and most of the work is at the back.",
            expert="CMA for hosts without failover, opposite the PSUs. Skip it for drained, rear-serviced fleets."), whole=True, ms=24_000),
    ],
)
