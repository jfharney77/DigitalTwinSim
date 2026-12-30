"""The MDS-9396V's tour: a border that is a number, and what the border can't do."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-border-is-a-number"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a storage switch that two departments share, to find out where the border between them runs.",
            standard="Seven stops through the MDS-9396V, up to the moment the border moves and the cables don't.", expert="MDS-9396V: VSANs, and their limits."),
    beats=[
        beat("the-front", "Ninety-six sockets, all alike", "One box with 96 sockets", ["ports", "brain", "supplies", "fans"], dict(
            novice="This is a storage switch, drawn as blocks. Servers plug into the sockets at the top to reach their data. At the bottom right is what keeps the box alive: one brain, two power "
                   "supplies and one tray of fans.",
            standard="The MDS-9396V: 96 Fibre Channel ports at the top, and at the lower right the control board, supplies and fans that all of them share.", expert="MDS-9396V, 96 × 64G FC, 2U."),
             ms=20_000),
        beat("one-for-all", "Everybody in one network", "One network for all, and a bad night", ["ports", "production"], dict(
            novice="Two departments are plugged in, production and test, and there is no border. A test server goes wrong in the night. Everything orange can feel it, and that is "
                   "every socket in use.",
            standard="With one network for both departments, a test server in trouble can disturb all 80 ports in use.", expert="One VSAN, 80 ports exposed."), whole=True),
        beat("divided", "The same night, with a border", "The box is divided, and the night repeats", ["ports", "production", "test"], dict(
            novice="Now the box is divided into two networks, each with its own list and its own rules. The same server goes wrong again. Only the twenty test sockets are orange. The blue ones, "
                   "production, sleep through.",
            standard="Two VSANs, each with its own members and rules. The same fault stays among the 20 test ports. Look how mixed the colors are: the networks don't follow the rows.",
            expert="Two VSANs, 20 ports exposed."), whole=True, ms=26_000,
             question=question(L, dict(novice="Production needs eight more sockets, and the free ones are right beside the testers' cables. What has to be moved?",
                                       standard="Production needs eight more ports. The parked ones sit next to the testers'. What has to be moved?", expert="Production needs 8 of the spares. What moves?"),
                               [(dict(novice="Eight cables, over to production's part of the front", standard="Eight cables", expert="8 cables"), False),
                                (dict(novice="The testers, to a box of their own", standard="The testers, into another box", expert="The test fabric"), False),
                                (dict(novice="Nothing but a number on each of the eight sockets", standard="A number on eight ports", expert="VSAN membership"), True)],
                               dict(novice="Production has no part of the front. A socket belongs to it because of its number, wherever it is.",
                                    standard="Membership is a number on the port, so where the port sits doesn't matter.", expert="Port-based membership; position is irrelevant."))),
        beat(SIGNATURE_STEP_ID, "The border is a number", "Production grows by typing", ["keyboard", "ports", "production", "production-members"], dict(
            novice="Somebody types eight numbers at the keyboard on the right. Eight dark sockets turn blue, and production has 68 instead of 60. No cable moved, and nobody went to the cabinet. "
                   "Look for the border on the front. There is none to see. It is a number on each socket, and it goes wherever the numbers go.",
            standard="Eight numbers are typed, eight parked ports turn blue, and production has 68. No cable moved and nobody who was working noticed. The border isn't on the metal. It is a "
                     "number on each port.",
            expert="8 ports re-homed by config: 60 to 68. Zero recabling. The boundary is membership, not topology."), whole=True, ms=36_000),
        beat("the-wrong-number", "The new kind of wrong cable", "One wrong number", ["ports", "keyboard", "production-rules"], dict(
            novice="The single orange socket is a mistake. A tester's server was given production's number. It has lost its storage and stands in the wrong network. Only production's rules "
                   "keep it from the data there.",
            standard="One slip, and a test server is in production's network. It has lost its own storage, and only production's rules keep it out of theirs.", expert="Mis-assigned port. Default-deny zoning holds."),
             whole=True),
        beat("one-box", "What the border can't do", "The whole box stops", ["ports", "production", "test", "brain"], dict(
            novice="Now the box itself stops, and 88 sockets are orange, on both sides of the border. The two networks never met, but they stood on the same floor. Every server still needs a "
                   "second path through a second switch.",
            standard="The box stops and takes both networks with it, 88 ports in all. Divided or not, the second switch for the second path is still needed. Try two boxes of 48 under the map on "
                     "the first page.",
            expert="Chassis down: 88 ports. VSANs partition the fabric, not the hardware. Buy two."), whole=True, ms=28_000),
    ],
)
