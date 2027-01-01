"""The T6's tour: up to the outlet that feeds three of five cards, and the electrician who feeds the rest."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-wall-counts-the-cards"
_CARDS = [f"card-{i}" for i in range(1, 6)]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short tour of a very strong computer, to find out why it is weaker in Denver than in Frankfurt.",
            standard="Seven stops with one tower and four outlets, up to the one that feeds three of five cards.", expert="2,400 W PSU against input voltage."),
    beats=[
        beat("room-for-five", "Room for five", "A tower with room for five cards", ["supply", *_CARDS], dict(
            novice="This is a very large computer. It has five places for strong graphics cards, on the right side of the case. The tall block is its power supply. On the sheet it says 2,400 watts.",
            standard="The Pro Precision 9 T6, with room for five cards of 300 W and a supply rated at 2,400 W. Five cards are 1,500 W, so it looks easy.",
            expert="T6: 5 × 300 W, 2,400 W PSU."), ms=20_000),
        beat("for-itself", "Five hundred for the computer", "What the computer wants for itself", ["supply", "processor", "rest"], dict(
            novice="The computer needs power too, before any card. The processor and everything else take about 500 watts together. Keep that number.",
            standard="Processor, memory, drives and fans take about 500 W at full work. That comes off first.",
            expert="500 W base load."), whole=True, ms=20_000),
        beat("the-second-line", "The second line on the sheet", "The second line on the sheet", ["tokyo", "denver", "new", "frankfurt", "supply"], dict(
            novice="Now the small print. The supply gives 2,400 watts only from an outlet with 200 volts or more. At 120 volts, as in an American office, it gives 1,500. In Japan it is 1,200.",
            standard="The rating depends on the outlet: 2,400 W from 200 volts up, 1,500 at 115 to 199, 1,200 below that. An American office has 120 volts.",
            expert="Input bands: 2,400, 1,500 and 1,200 W."), whole=True, ms=28_000,
             question=question(L, dict(novice="The computer is plugged in at an American office with 120 volts. It wants 500 watts for itself, and each card wants 300. How many of the five cards can run?",
                                       standard="Five places for 300 W cards, 500 W for the computer itself, and an outlet of 120 volts. How many cards run?", expert="120 V, 500 W base, 300 W each. How many?"),
                               [(dict(novice="Five, because the supply is made for 2,400 watts", standard="Five, by the rating of 2,400 W", expert="5"), False),
                                (dict(novice="Four, because 1,500 watts are five times 300, less one for the computer", standard="Four, with one card's worth for the computer", expert="4"), False),
                                (dict(novice="Three, because 1,000 watts are left after the computer has its share", standard="Three, from the 1,000 W that are left", expert="3"), True)],
                               dict(novice="At 120 volts the supply gives 1,500 watts. Take away 500 for the computer, and 1,000 are left. That is three times 300, and a little.",
                                    standard="1,500 less 500 leaves 1,000 W, which is three cards of 300 and 100 W over.", expert="(1,500 - 500) / 300 = 3."))),
        beat(SIGNATURE_STEP_ID, "The wall counts the cards", "An office in Denver", ["denver", "supply", "asked", *_CARDS], dict(
            novice="The plug is in the wall in Denver. Look at the tall tank: it is not full, although nothing is wrong with it. The computer takes its share, three cards light up in green, and two stay in their boxes. The case has room for them. The supply "
                   "could feed them somewhere else. It is the outlet in the wall that decided how many cards this computer has.",
            standard="At 120 volts the supply gives 1,500 of its 2,400 W. The computer takes 500, three cards take 900, and 100 are left over. Two cards stay out, in a case with room for them and with a supply that could feed them elsewhere. The number of "
                     "cards was settled by the wall.",
            expert="120 V: 1,400 of 1,500 W with three cards. Two slots stranded by the input voltage."), whole=True, ms=36_000),
        beat("one-too-many", "One card too many", "The fourth card all the same", ["card-4", "supply", "asked"], dict(
            novice="What if somebody puts in a fourth? Then 200 watts too many are asked for as soon as everything works at once. Dell doesn't say what the computer does then. It might be in the middle of a night's work.",
            standard="A fourth card asks for 200 W more than the supply gives here. What follows is not published, so nobody should count on it.",
            expert="1,700 of 1,500 W. Undefined."), whole=True, ms=22_000),
        beat("the-electrician", "The price of the last two", "An electrician, and 208 volts", ["new", "supply", "heat", *_CARDS], dict(
            novice="An electrician puts in an outlet with 208 volts. The tank is full, and all five cards run. That is the price of the last two. There is a second one, at the bottom right: more than 2,000 watts of warmth, as from a fan heater, all day long.",
            standard="With 208 volts the supply gives everything and all five run. The last two cards cost a new circuit, and the room gets about 2,200 W of heat.",
            expert="208 V circuit: five cards, 2.2 kW of heat."), whole=True, ms=26_000),
        beat("four-walls", "The same computer elsewhere", "On to Frankfurt", ["frankfurt", "supply", "asked", *_CARDS], dict(
            novice="In Frankfurt an ordinary outlet is enough for all five. In Tokyo it would be two. The computer is the same everywhere. So look at the outlet first, and then choose the cards. If yours are the small ones of 50 watts, any outlet will do.",
            standard="In Europe the ordinary outlet feeds all five, in Japan two. Check the voltage before you choose the cards. With cards of 50 W it never matters.",
            expert="230 V: five from a standard outlet. 100 V: two. 50 W cards: always."), whole=True, ms=24_000),
    ],
)
