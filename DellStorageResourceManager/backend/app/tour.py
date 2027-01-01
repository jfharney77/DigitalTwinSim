"""The tour: two honest answers about the same space, and the 300 TB between them."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "given-is-not-used"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A walk through a company's storage, to find out where the room has gone.",
            standard="Six stops between the arrays and the servers, and what one learns by asking both.", expert="SRM: allocated against used, reclaim, chargeback."),
    beats=[
        beat("handed-out", "Room is handed out", "Space is handed out in pieces", ["arrays", "servers"], dict(
            novice="The hundred squares are the company's disks, ten terabytes each. Four departments on the left have each been given a piece of them.",
            standard="One hundred squares of 10 TB, and four departments that have been given volumes from them.",
            expert="1,000 TB, four consumers."), ms=18_000),
        beat("two-halves", "Two halves of a story", "Each end knows one half", ["servers-say", "joined", "arrays-say"], dict(
            novice="Below lies the program. It has two ears, one under the servers and one under the cabinets, and a place in the middle where the answers meet. It listens and moves "
                   "nothing.",
            standard="The program collects under the servers and under the arrays, and joins the two in the middle. It reads and changes nothing.",
            expert="Host and array collectors, joined by LUN."), whole=True, ms=20_000),
        beat("nearly-full", "Nearly full, say the arrays", "Only the arrays are asked", ["arrays", "arrays-say", "new-array"], dict(
            novice="First only the cabinets are asked. Of the 800 terabytes that can be used, they say, 700 are gone. A new cabinet is already on the shopping list, at the top right.",
            standard="Only the arrays have been asked so far. They say 700 of the usable 800 TB are gone, and a new array is on the list.",
            expert="Array view: 700 of 800 TB. PO pending."), whole=True, ms=26_000,
             question=question(L, dict(novice="The cabinets say that 700 of 800 terabytes are gone. What have they counted?",
                                       standard="An array says that 700 of 800 TB are gone. What does that number tell you?", expert="Array reports 700 of 800 TB: which metric?"),
                               [(dict(novice="How much the departments have filled with data", standard="What was written", expert="Used capacity"), False),
                                (dict(novice="How much was given away, whether anybody filled it or not", standard="What was handed out", expert="Allocated capacity"), True),
                                (dict(novice="How much of the data has a copy somewhere safe", standard="What was backed up", expert="Protected capacity"), False)],
                               dict(novice="A cabinet counts what it gave away. Whether a disk is full can only be seen on the server that uses it.",
                                    standard="These arrays count a volume from the day it is handed out. How full it is only the server knows.",
                                    expert="Allocated. Host-side use is invisible to a thick array."))),
        beat(SIGNATURE_STEP_ID, "Given away is not used", "The servers are asked as well", ["arrays", "servers", "servers-say", "joined"], dict(
            novice="Now the servers have been asked. They have filled 400 terabytes. The orange squares are the rest: 300 terabytes that were given away and stand empty. The bars on "
                   "the left show whose they are. At the bottom is a project that ended years ago and never gave its piece back. Both ends told the truth. It took both to see this.",
            standard="The servers have written 400 TB. The 300 orange ones between that and the 700 are handed out and empty, and the bars show who holds them. The last bar has no "
                     "server at all. Both answers were right, and neither was enough.",
            expert="700 allocated, 400 used, 300 empty (43%), 40 of it unmasked. Needs both views."), whole=True, ms=38_000),
        beat("the-bill", "The bill does more than the list", "Every department gets a bill", ["bills", "web-shop", "sales"], dict(
            novice="A list of quiet pieces brought back 60 terabytes. Then every department got a bill for all it holds, full or empty, and gave back another 140. The green squares can "
                   "be given to somebody else, and no new cabinet is needed.",
            standard="The list of quiet volumes won back 60 TB, and the bills 140. A bill goes by the size handed out, so empty space costs its holder the same. The purchase is off.",
            expert="Reclaim 60 TB, chargeback 140 TB, purchase cancelled."), whole=True, ms=26_000),
        beat("quiet-not-useless", "Quiet is not useless", "Finance looks for its volume", ["finance", "take-back", "person"], dict(
            novice="On the last night of the year finance misses the room it uses once a year. It had been quiet, so it was on the list, and it was taken. The program can count how long "
                   "nobody came. Why nobody came, only a person can find out. Under the map on the first page you can choose a longer wait.",
            standard="Finance's yearly work area was quiet for eleven months and was taken back. The program measures quiet and can't measure need. A wait of thirteen months would have "
                     "spared this night; try it under the map on the first page.",
            expert="Window shorter than the annual cycle. 13 months avoids it, at the price of a shorter list."), whole=True, ms=28_000),
    ],
)
