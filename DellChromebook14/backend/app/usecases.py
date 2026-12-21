"""Three people with a class set to plan. Figures labelled Dell's are Dell's;
the rest are the twin's estimates. Backend data."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem


def _item(category, option, why, qty=1):
    return UseCaseItem(category_id=category, option_id=option, qty=qty, rationale=why)


USE_CASES: list[UseCase] = [
    UseCase(
        id="one-classroom",
        title="One classroom, one cart, one socket",
        summary="Thirty laptops that have to be full by the next morning, on the socket the room already has.",
        narrative=[
            L(
                standard=(
                    "On ExpressCharge the cart draws 1,263 W, inside the "
                    "1,440 W a 15 A circuit carries at 80 percent, so "
                    "nothing has to be staggered and nothing rewired."
                ),
                novice=(
                    "With Dell's ordinary fast charging, thirty laptops "
                    "take less power than one wall socket can supply. The "
                    "cart can simply be plugged in."
                ),
                expert="Express x30 = 1,263 W < 1,440 W; no sequencing.",
            ),
            L(
                standard=(
                    "That holds only if the cart has the circuit to itself. "
                    "The 177 W left over is less than one more appliance."
                ),
                novice=(
                    "This works only if nothing else big shares that "
                    "socket's circuit. There is very little room left over."
                ),
                expert="177 W headroom; dedicate the circuit.",
            ),
        ],
        config=[
            _item("build", "base", "The build Dell prices at $570.00.", 30),
            _item("charge-mode", "express", "Fits the circuit with all 30 at once."),
            _item("cart", "all-at-once", "No timer needed on ExpressCharge."),
        ],
        outcomes=[
            Stat(label="Cart at the wall (estimate)", value="1,263 W of 1,440 W"),
            Stat(label="All full (estimate)", value="about 90 minutes after an ordinary day"),
        ],
    ),
    UseCase(
        id="three-year-refresh",
        title="Keeping the set for three years",
        summary="Whether a worn pack still gets a pupil through the day.",
        narrative=[
            L(
                standard=(
                    "The estimated day uses 27.9 Wh. At 80 percent health "
                    "the pack holds 36 Wh and ends the day at 22.5 percent, "
                    "so the day still fits, with less margin for a forgotten "
                    "charge."
                ),
                novice=(
                    "After a few years a battery holds less. At four fifths "
                    "of its size it still lasts this school day, finishing "
                    "with about a fifth left. A laptop that missed a "
                    "night's charge would not make it."
                ),
                expert="SOH 80: 22.5% left; day fits.",
            ),
            L(
                standard=(
                    "Dell sells a Long lifecycle battery for $20.00 with a "
                    "3-year warranty and publishes nothing about how it "
                    "ages. Ask for the terms before paying for 30 of them."
                ),
                novice=(
                    "Dell offers a longer-lasting battery for 20 dollars. "
                    "Its page does not say how much longer it lasts, so "
                    "that is a question to ask before buying thirty."
                ),
                expert="Long-life +$20: terms unpublished.",
            ),
        ],
        config=[
            _item("battery", "pack-45", "45 Wh either way."),
            _item("battery", "long-life", "The option to price, once its terms are known."),
        ],
        outcomes=[
            Stat(label="Left after the day at 80% health (estimate)", value="8.1 Wh, 22.5%"),
            Stat(label="Health at which the day stops fitting (estimate)", value="62%"),
        ],
    ),
    UseCase(
        id="fast-turnaround",
        title="A cart shared between two classes",
        summary="Getting flat laptops back out quickly without overloading the socket.",
        narrative=[
            L(
                standard=(
                    "Boost on all 30 draws 1,658 W for up to 20 minutes, "
                    "over the 1,440 W figure. Charging in two banks of 15 "
                    "keeps the peak at 829 W and takes 210 minutes to the "
                    "last full pack."
                ),
                novice=(
                    "The fastest mode on every laptop at once asks the "
                    "socket for too much for a while. Charging half at a "
                    "time avoids that and takes twice as long."
                ),
                expert="Boost x30 1,658 W; 2 x 15 peaks 829 W, 210 min.",
            ),
            L(
                standard=(
                    "Boost saves about six minutes a pack. ExpressCharge on "
                    "all 30 at once fits the circuit and fills the cart in "
                    "half the time of the two-bank plan."
                ),
                novice=(
                    "The fastest mode saves only about six minutes. "
                    "Ordinary fast charging on every laptop at once is "
                    "safe for the socket and quicker for the class."
                ),
                expert="Boost saves <= 6.25 min; Express x30 beats banked Boost.",
            ),
        ],
        config=[
            _item("charge-mode", "boost", "What the turnaround seems to ask for."),
            _item("cart", "two-banks", "What Boost then needs on one 15 A circuit."),
            _item("charge-mode", "express", "The plan that is faster for the whole cart."),
        ],
        outcomes=[
            Stat(label="Boost, all 30 (estimate)", value="1,658 W, 13.8 A"),
            Stat(label="Most on Boost inside 1,440 W (estimate)", value="26 laptops"),
        ],
    ),
]
