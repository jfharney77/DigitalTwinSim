"""The keyboard's tour: two pipes on one battery, and which of them is the wide one."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-wide-pipe-is-the-light"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a keyboard that glows, to find out where its battery goes.",
            standard="Seven stops at one battery and the two things that empty it.", expert="Alienware Pro Wireless: lighting share of the battery."),
    beats=[
        beat("a-full-tank", "A full tank", "Charged, and off the cable", ["battery"], dict(
            novice="This is a keyboard without a cable, drawn as a tank with pipes. The tank on the left is its battery. It has just been charged and is full.",
            standard="The keyboard's battery is drawn as a tank. It is full, and the cable has just come off.",
            expert="Battery at 100%, unplugged."), ms=16_000),
        beat("two-pipes", "Two things live on it", "Two pipes on one battery", ["battery", "light-tap", "radio-tap"], dict(
            novice="The battery has two jobs. It works the keys and the radio that sends the letters, and it feeds a small lamp under each key. Dell has timed it both ways. With the lamps on, a charge lasts 72 hours. With the "
                   "lamps off, 798.",
            standard="Two things use the battery: the lamps, and the radio with the keys. Dell states 72 hours with the lamps as delivered and 798 without them.",
            expert="Two loads, two run times: 72 h with RGB, 798 h without."), whole=True, ms=26_000,
             question=question(L, dict(novice="When the lamps are on, where does most of the battery go?", standard="With the lamps on, what takes most of the charge?", expert="Dominant load with RGB on?"),
                               [(dict(novice="Into the radio, because it sends all the time", standard="The radio, 1,000 reports a second", expert="The radio"), False),
                                (dict(novice="Into the keys, because they are pressed all day", standard="Reading the keys", expert="Key scanning"), False),
                                (dict(novice="Into the light", standard="The light", expert="RGB"), True)],
                               dict(novice="Radio and keys alone can run for 798 hours. If the lamps cut that to 72, they must take far more than everything else together.",
                                    standard="1/72 of the charge in an hour with lamps, 1/798 without. The lamps are the difference: 91% of the use.", expert="1 - 72/798 = 91%."))),
        beat(SIGNATURE_STEP_ID, "The wide pipe is the light", "A week with the lights on", ["battery", "light-tap", "lamps", "keys"], dict(
            novice="A week has passed, with 40 hours of play. Look at how wide the pipes are. The thin blue one below carried every letter of that week, and it took 5 parts in a hundred of the battery. The wide yellow one above "
                   "fed the lamps and took 51. Nine tenths of what this keyboard uses goes into being looked at.",
            standard="After 40 hours radio and keys have taken 5.0% through the thin pipe, and the lamps 50.6% through the wide one. 91% of what was used went into light, and 44.4% is left.",
            expert="40 h: 5.0% radio and scanning, 50.6% RGB. Lighting is 91% of the draw."), whole=True, ms=36_000),
        beat("one-switch", "One switch", "The same week in the dark", ["battery", "light-tap", "radio-tap"], dict(
            novice="Here the lamps are off, and the wide pipe is closed. The same week of typing leaves the tank almost full. Nothing else was changed, only one switch.",
            standard="With the lamps off the same week takes 5.0% and leaves 95.0%. The thin pipe carries exactly what it carried before.",
            expert="RGB off: 5.0% used, 95.0% left."), whole=True, ms=18_000),
        beat("the-other-radio", "The radio hardly matters", "In the dark, over Bluetooth", ["radio-tap", "keys"], dict(
            novice="There is a second radio that takes even less. It saves 3 parts in a hundred over the week. After the lamps, that is hardly worth thinking about.",
            standard="Bluetooth brings the week down to 2.2%. It saves 2.8% of a charge, where the lamps had cost 50.6%.",
            expert="Bluetooth: 2.2% against 5.0%. Second order."), whole=True, ms=16_000),
        beat("too-bright", "What beauty costs", "As bright as it goes", ["battery", "lamps"], dict(
            novice="At full brightness the tank is empty after 30 hours, in the middle of the week. That is the price of the brightest glow: the cable has to come out twice a week.",
            standard="At full brightness a review measured about 30 hours. The charge is gone before the week is, and 96% of it was light.",
            expert="Full RGB: about 30 h, 96% lighting."), whole=True),
        beat("only-while-you-type", "Light when somebody is there", "Lights only while you type", ["hands", "lamps", "battery"], dict(
            novice="Most people can have both. The lamps go out when the hands are away and come back at the first key. If that is half of the time, a charge lasts 132 hours and not 72. Try your own week under the map on the "
                   "first page.",
            standard="If the lamps are out for half of the time, light takes 25.3% and a charge lasts 132 hours. Nobody misses the glow, because nobody is there. Your own hours go under the map on the first page.",
            expert="50% lighting duty: 25.3% RGB, 132 h."), whole=True, ms=24_000),
    ],
)
