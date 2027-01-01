"""The tour: a front with 24 slots, plastic that looks like drives, and the way the air takes without it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "a-part-for-what-is-missing"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along the front of a server, to find out what an empty piece of plastic is good for.", standard="Seven stops on the way of the air, with and without 16 plastic frames. The amounts are a model.",
            expert="Drive blanks and bypass flow, in a simple model."),
    beats=[
        beat("front-and-fans", "A front, and fans behind it", "The front of a server, and fans behind it", ["slots", "fans"], dict(
            novice="On the left is the front of a server with 24 narrow slots for drives. On the right are its fans. They pull air from the room through the front, and the air takes the heat of the drives with it.",
            standard="24 drive slots at the front, and the fans behind them. The fans pull the room's air through the front, past the drives.",
            expert="24 bays, pull-through fans."), ms=20_000),
        beat("not-a-drive", "Sixteen that aren't drives", "A drive that isn't one", ["slots"], dict(
            novice="Eight of the 24 are real drives, in yellow. The other 16, in grey, are frames of plastic with nothing in them. From outside they look alike. They have no plug, and the server doesn't use them for anything.",
            standard="Eight drives in yellow and 16 blanks in grey. A blank is a plastic frame with nothing in it and no connection.",
            expert="8 drives, 16 passive blanks."), ms=20_000),
        beat("a-full-one", "How a full server breathes", "A full server, for comparison", ["air-drives", "air-grille", "each-drive"], dict(
            novice="This is another server, and it is full. Three quarters of the air pass the drives, and the rest comes in through a grille above them. Each drive gets about three parts of a hundred. Remember that number: it has to be enough.",
            standard="In a full server 75 of 100 parts pass the drives, 3.1 for each. That is taken as enough, because the server is sold this way.",
            expert="Full load: 3.1 per drive, the reference."), whole=True, ms=22_000),
        beat("closed-slots", "With all the plastic in", "Eight drives, 16 blanks", ["slots", "air-drives", "air-holes", "each-drive"], dict(
            novice="Back to our server. The grey slots are closed, so no air gets through them. The eight drives have half of all the air to themselves, twice as much for each as in the full server.",
            standard="The blanks close 16 slots. Half the air passes the eight drives, 6.3 parts for each.",
            expert="Blanks in: 50% useful flow, 6.3 per drive."), whole=True, ms=24_000,
             question=question(L, dict(novice="Somebody takes out all 16 pieces of plastic and puts nothing in. What happens to the air at the eight drives?",
                                       standard="All 16 blanks are taken out. What happens to the air for each drive?", expert="16 bays opened: flow per drive?"),
                               [(dict(novice="They get more, because more air can come in", standard="It goes up, as the front is more open", expert="Up, lower inlet resistance"), False),
                                (dict(novice="They get much less", standard="It drops to a fraction", expert="Down, bypass"), True),
                                (dict(novice="Nothing changes, as the plastic did nothing", standard="It stays the same", expert="Unchanged"), False)],
                               dict(novice="The fans move no more air than before, and most of it now takes the easy way through the holes.",
                                    standard="The air that the fans move is divided anew, and an open slot is a much easier way than the gap beside a drive.", expert="Same total flow, new split in favor of the open bays."))),
        beat(SIGNATURE_STEP_ID, "A part for what is missing", "The blanks stay on the shelf", ["slots", "air-holes", "air-drives", "each-drive", "shelf"], dict(
            novice="The orange slots are open, and the thick orange line shows where the air goes: 80 of 100 parts run through the holes and cool nothing. The eight drives share ten parts. Each has a fifth of what it had a moment ago. The "
                   "sixteen frames lie on the shelf at the bottom right. They are the only part in this server whose job is to stand in for something that isn't there.",
            standard="16 open slots take 80 of 100 parts. The drives share 10, and each has 1.3 in place of 6.3. What is missing is 16 frames of plastic that seemed to do nothing. The shares rest on an assumed figure, and the direction "
                     "doesn't.",
            expert="Bypass 80%, 1.3 per drive, down 5x. Magnitude depends on the assumed ratio, the sign doesn't."), whole=True, ms=36_000),
        beat("loud-and-not-enough", "Louder, and still not enough", "The fans turn twice as fast", ["fans", "fan-power", "each-drive", "air-holes"], dict(
            novice="The server notices the heat, and its fans turn twice as fast. That takes about eight times the power. But they pull at the holes just as much as at the drives. Each drive gets 2.5 parts, and even a full server "
                   "gives more.",
            standard="Twice the speed, about eight times the power, and the same shares. Each drive has 2.5 parts, still below the 3.1 of a full server.",
            expert="2x RPM, 8x power, 2.5 per drive: below reference."), whole=True, ms=28_000),
        beat("one-for-a-moment", "One hole, for a moment", "The blanks are back, and one drive is out", ["slots", "each-drive", "shelf"], dict(
            novice="The plastic is back in its place. One drive is being changed, and its slot is open for a moment. The others have enough air all the same. So nobody has to be afraid of changing a drive. Try under the map what happens "
                   "if one slot stays open, or half of them, or all.",
            standard="With the blanks back, a single open slot takes 21 parts, and the other drives keep 5.3 each. The panel under the map lets you change the assumed figure too.",
            expert="Single bay open: 5.3 per drive. Vary the ratio in the panel."), whole=True, ms=22_000),
    ],
)
