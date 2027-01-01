"""The 16S's tour: up to the minute when the bigger battery is empty, and the scene of the next day."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-smaller-battery-lasts"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="Two laptops, two batteries, and a race to see which one goes dark first.",
            standard="Seven stops with two 16-inch workstations on battery, and what the longer run costs.", expert="16S against 7 16: mean draw, runtime, render rate."),
    beats=[
        beat("two-sisters", "Two laptops, one size", "Two laptops of the same size", ["small-laptop", "big-laptop", "small-battery", "big-battery"], dict(
            novice="These are two laptops from the same family, drawn as blocks. Their batteries are on the left. The lower one is over a third larger, and you can see it.",
            standard="The Pro Precision 5 16S with 70 watt-hours, and below it the Pro Precision 7 16 with 96. Both have 16-inch screens, and both are made for technical work.",
            expert="16S, 70 Wh. 7 16, 96 Wh."), ms=20_000),
        beat("empty-places", "Two dotted places", "What only one of them has", ["small-laptop", "big-laptop"], dict(
            novice="Look for the dotted blocks in the top laptop. There is no graphics card and no second drive. In the lower laptop both are there, and its screen is a finer "
                   "and faster kind.",
            standard="The 16S has its graphics inside the processor, one drive and a plain LCD. The 7 16 adds a graphics card, a second drive and a fast OLED screen. All of "
                     "them hang on the same battery.",
            expert="16S: iGPU, one SSD, IPS. 7 16: RTX PRO 3000, two SSDs, 120 Hz OLED."), ms=22_000),
        beat("chargers-out", "Chargers out", "Both chargers are pulled", ["clock", "small-battery", "big-battery"], dict(
            novice="Both chargers are pulled at the same second, and both laptops start on the same office work. The squares at the top will count the hours.",
            standard="The same office test runs on both until the battery gives up. The top strip counts the hours, one row for each laptop.",
            expert="PCMark 10 Modern Office on both, t = 0."), whole=True, ms=18_000),
        beat("late-afternoon", "Four in the afternoon", "After eight hours", ["clock", "small-battery", "big-battery"], dict(
            novice="Eight hours in, the larger battery already holds less than the smaller one.",
            standard="After eight hours the 7 16 has 30.5 watt-hours left and the 16S 47.3. The larger battery has become the emptier one.",
            expert="8 h: 30.5 against 47.3 Wh."), whole=True, ms=24_000,
             question=question(L, dict(novice="In the end one laptop lasts 24.7 hours on 70 watt-hours, and the other 11.7 hours on 96. How much more current does the second one need?",
                                       standard="One has 70 Wh and lasts 24.7 hours. The other has 96 Wh and lasts 11.7. How much more does the second one draw?",
                                       expert="70 Wh in 24.7 h, 96 Wh in 11.7 h: ratio of the mean draws?"),
                               [(dict(novice="About 1.4 times as much, like the batteries", standard="About 1.4 times", expert="1.4×"), False),
                                (dict(novice="About 2.1 times as much, like the hours", standard="About 2.1 times", expert="2.1×"), False),
                                (dict(novice="About 2.9 times as much, both together", standard="About 2.9 times", expert="2.9×"), True)],
                               dict(novice="It runs less than half as long, and it starts with more. Both count, and together they make 2.9.",
                                    standard="The hours alone say 2.1. The larger battery adds a factor of 1.4, which makes 2.9.", expert="2.1 × 1.37 = 2.9."))),
        beat(SIGNATURE_STEP_ID, "The smaller battery lasts", "The bigger battery is empty first", ["clock", "small-battery", "big-battery", "small-laptop", "big-laptop"], dict(
            novice="At seventeen minutes to eight in the evening the lower laptop goes dark. The top one still has more than half of its battery. It has been living on less than "
                   "three watts, and the other one needed more than eight. A larger battery helps, but a smaller appetite helps more. A part that isn't there needs nothing, "
                   "even while it would only be waiting.",
            standard="After 11 hours 43 minutes the 7 16 stops, and the 16S still has 36.8 of its 70 watt-hours. It draws 2.83 watts on average against 8.19. The battery is "
                     "only half of the sum. The other half is what hangs on it, and here two of the hungry parts are simply missing.",
            expert="7 16 dark at 11:43, 16S at 53%. 2.83 W against 8.19 W: load beats capacity."), whole=True, ms=38_000),
        beat("mind-the-reason", "Be careful with the reason", "The small one stops too", ["clock", "small-cpu", "small-card"], dict(
            novice="The 16S goes on until the next morning. It would be easy to thank the missing graphics card for all of it. But the same laptop with an AMD processor has no such "
                   "card either, and it lasted fifteen hours. So the thrifty Intel processor deserves a good part of the praise.",
            standard="The 16S stops after 24 hours 43 minutes. The same case with an AMD processor, also without a card, managed 15 hours 5 minutes. The processor counts for a "
                     "good part of the difference, and nobody has measured how the rest divides.",
            expert="24:43. The AMD 16S got 15:05 with no dGPU, so credit the SoC as well."), whole=True, ms=28_000),
        beat("the-evening-scene", "What the card was for", "Next day, a scene has to be drawn", ["small-scene", "big-scene", "big-card"], dict(
            novice="The next day a large picture has to be computed. The laptop with the graphics card is finished after ten minutes. The other one has done about a third and needs "
                   "seventeen minutes more. If you do this all day beside a socket, the long battery life is worth nothing to you.",
            standard="A scene of ten minutes on the 7 16 takes the tested 16S 27. Buy the 16S for long days of ordinary work, and the 7 16 if you draw every day. The panel under "
                     "the map lets you try your own day.",
            expert="Render time 2.7× on the 16S. Choose by where the hours go."), whole=True, ms=28_000),
    ],
)
