"""The T4's tour: up to the moment when the whole model lies on the cards."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "now-it-fits"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a big computer that runs an AI model, to see why a second graphics card can more than double its speed.",
            standard="Seven stops through the Pro Precision 9 T4, following one large model from the drive to the cards.", expert="T4: offload against fully resident."),
    beats=[
        beat("the-tower", "A computer for one office", "A tower with room for two large cards", ["tower", "card-1", "card-2", "memory"], dict(
            novice="This is a large desktop computer with its side taken off. It can hold two graphics cards. Each has 96 gigabytes of very fast memory of its own. The computer's ordinary memory is bigger, and much slower.",
            standard="The Pro Precision 9 T4 with room for two graphics cards of 96 GB each, beside 256 GB of ordinary memory.", expert="T4, 2 × 96 GB, 256 GB host."), ms=20_000),
        beat("the-model", "A very large file", "A model of 129.3 GB", ["model", "drive"], dict(
            novice="Across the top is an AI model that writes text. It is one file of 129 gigabytes, a square for each. For every word it writes, the machine has to go through the file.",
            standard="The model across the top is 129.3 GB, one GB to a square. Each token needs a pass through it.", expert="129.3 GB, one pass per token."), whole=True, ms=19_000),
        beat("too-big-for-one", "Too big for one card", "One card takes what it can hold", ["card-1", "memory", "model", "token-time", "speed"], dict(
            novice="The first card takes what it can, in yellow. A quarter of the model doesn't fit and stays in ordinary memory, in orange. Look at the squares at the lower right: that is the time for one word. Most of it is "
                   "orange. The machine writes thirty words a second. A second card is on its way.",
            standard="The card holds 96 GB in yellow, and 33.3 GB wait in orange. At the lower right is one token's 33 ms, and about 24 of them go on the orange quarter. It makes 30.3 tokens a second. Next, a second card of the "
                     "same kind.",
            expert="33.3 GB offloaded: ≈ 24 of 33 ms per token on the host side. 30.3 tok/s. Next: a second card."), whole=True, ms=27_000,
             question=question(L, dict(novice="First think of a smaller model, one of about 60 gigabytes. One card holds all of it. If a second card is added, how much faster does it write for one person?",
                                       standard="Take a smaller model first, of about 60 GB. It fits on one 96 GB card. What does a second card do for one person's speed?", expert="A 60 GB model, fully resident on one card. Single-user gain from a second?"),
                               [(dict(novice="Nearly three times as fast", standard="About 2.8 times", expert="≈ 2.8×"), False),
                                (dict(novice="Twice as fast, since there are two", standard="About double", expert="≈ 2×"), False),
                                (dict(novice="Hardly at all", standard="Little or nothing", expert="≈ 1×"), True)],
                               dict(novice="Nothing was waiting, so there is nothing for the second card to take away. A test measured 167 words a second with one card and 171 with two.",
                                    standard="Nothing was waiting in ordinary memory. The test measured 166.9 tokens a second on one card and 170.6 on two.", expert="166.9 against 170.6 tok/s: no host term to remove."))),
        beat(SIGNATURE_STEP_ID, "Now it fits", "The second card takes the rest", ["card-1", "card-2", "memory", "model", "speed", "token-time"], dict(
            novice="Back to the big model, and here is the second card, in blue. It takes the part that was waiting, and the orange is gone. The machine writes eighty-four words a second and not thirty. That is nearly three "
                   "times as fast from two cards. The second card isn't special. The first one was held up all the time by the part that had no room, and now it isn't.",
            standard="Back to the 129.3 GB model. The second card, in blue, takes the 33.3 GB that were waiting, and no orange is left. The test measured 83.7 tokens a second against 30.3: 2.8 times, from twice the cards. The "
                     "gain is the slow part going away. For the 60 GB model there was none to remove.",
            expert="33.3 GB move from host to card 2: 30.3 to 83.7 tok/s, 2.76×. Superlinear because the offload term vanishes."), whole=True, ms=38_000),
        beat("lent-out", "Taken away again", "The second card is lent to a colleague", ["card-2", "memory", "speed"], dict(
            novice="In the afternoon somebody else needs the second card. The orange comes back, and the speed drops to thirty again.", standard="Lend the second card out, and 33.3 GB wait again: 30.3 tokens a second.",
            expert="Card 2 gone: 30.3 tok/s."), whole=True, ms=18_000),
        beat("measure-first", "Measure the model first", "When the second card does very little", ["model", "card-2", "speed"], dict(
            novice="The second card costs $15,550 more. If your model is bigger than one card, it nearly triples the speed. If it fits on one, buy one, and think again when people start to queue.",
            standard="The second card is $15,550 on Dell's page. Past 96 GB it nearly triples one person's speed. Below that it serves more people at once and does very little for one. Whoever has a smaller model should buy a "
                     "single card.",
            expert="$15,550. Above 96 GB: 2.8× single-user. Below: concurrency only, 1.85 to 2.02×."), whole=True, ms=24_000),
    ],
)
