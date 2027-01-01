"""The engine's tour: three good weeks, a quiet fourth, and the week when the quiet meant nothing."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "sure-and-wrong-goes-to-nobody"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a loop in which people teach a program, and through the one place where nobody is looking.", standard="Seven stops through five weeks of teaching a program, up to the week in which the people's queue stops telling the truth.", expert="Active learning loop, and where it is blind."),
    beats=[
        beat("ten-thousand", "Ten thousand pictures", "Ten thousand pictures and no teacher", ["raw", "store"], dict(
            novice="A factory has taken ten thousand pictures of its welds. The big field on the right is all of them. A program is to learn which welds are bad, and at first nobody has told it anything.",
            standard="10,000 pictures of welds, shown as a field of 200 squares. A program is to learn to find the bad ones, and it needs marked examples.", expert="10,000 unlabelled images, target: weld defects."), ms=18_000),
        beat("the-loop", "A loop with people in it", "A loop with people in it", ["program", "sure", "unsure", "people", "lesson", "engine"], dict(
            novice="This is what Dell's software connects. The program looks first. Pictures it is sure about go up and across to the store. Pictures it is unsure about go down to a table with people. Their answers become its next lesson.",
            standard="The engine links these stations. The program looks first, the sure ones pass above, and the unsure ones go down to people. Their answers train the next version.", expert="Pre-annotate, gate, label, retrain, compare."), whole=True, ms=22_000),
        beat("the-first-week", "The first week is all blue", "People look at everything", ["people", "store"], dict(
            novice="Without a program, people look at everything. The field turns blue, and it takes almost twenty-eight hours. Nobody wants to do that every week.", standard="Week one: people mark all 10,000 in 27.8 hours. Blue means seen by a person.", expert="Baseline: 27.8 h."), whole=True, ms=16_000),
        beat("a-fifth", "A fifth of the work", "The second program needs less help", ["people", "store", "scales"], dict(
            novice="Two weeks later most of the field is green. The program settles those pictures alone, and rightly. The table has five hours of work. That is the gain, and it is a large one.", standard="In week three people see 1,800 pictures in 5.0 hours, a fifth of the first week. The new version had to beat the old one before it got the job.",
            expert="1,800 to humans, 5.0 h, minus 82%."), whole=True, ms=20_000),
        beat("quiet-week", "A quiet week", "A third one loses, and nothing changes", ["unsure", "people"], dict(
            novice="In the fourth week everything is as it was. The pile on the table is as short as last week, and people have learned to look at that pile. If it is short, they think, all is well.",
            standard="Week four is the same: 1,800 pictures in the queue. Everyone has got used to reading the queue as a sign of how good the program is.", expert="Steady state. Queue length read as a quality metric."), whole=True, ms=22_000,
             question=question(L, dict(novice="The pile in front of the people is as short as last week. What does that say about the mistakes?", standard="The queue is as short as last week. What does that tell you about the mistakes?", expert="Queue flat week on week. Error rate?"),
                               [(dict(novice="There are as few of them as last week", standard="They are as few as last week", expert="Also flat"), False),
                                (dict(novice="There are none left", standard="There are none", expert="Zero"), False),
                                (dict(novice="Nothing at all, because it counts something else", standard="Nothing", expert="No information"), True)],
                               dict(novice="The pile holds only pictures the program was unsure about. It can't tell you anything about the ones where it was sure.", standard="The queue counts doubt and not mistakes. A mistake made with confidence never joins it.", expert="Queue measures uncertainty, not error."))),
        beat(SIGNATURE_STEP_ID, "Sure and wrong goes to nobody", "The factory hangs up a new camera", ["raw", "sure", "store", "people"], dict(
            novice="The factory has hung up a new camera. Look at the orange squares: sixteen hundred pictures with the wrong answer. The program was sure of every one, so they took the upper way, where nobody stands. The table got a hundred pictures more than last week, and nobody there noticed anything. You can see the "
                   "orange. In the factory those squares look exactly like the green ones.",
            standard="A new camera, and 1,600 of the 8,100 pictures that passed alone are wrong. That is one in five, where it was one in fifty-five. The queue grew from 1,800 to 1,900. A program that is sure doesn't ask, so its worst mistakes are the ones that no person gets to see.",
            expert="Drift: confident error rate from 1.8% to 20%, human queue up 6%. The gate filters on confidence, and confidence is what broke."), whole=True, ms=36_000),
        beat("by-lot", "Fifty of two hundred and fifty", "Two hundred and fifty by lot", ["lot", "people", "store"], dict(
            novice="The way out is a lottery. Pick 250 pictures blindly from the ones that passed alone and look at them too. Fifty are wrong, and now everybody knows. It costs 42 minutes every week, and in most weeks it finds nothing. That is the price of being able to believe the rest.",
            standard="250 pictures drawn at random from the sure ones, and about 50 are wrong, where five would be normal. It takes 42 minutes a week and has to go on in the weeks when it finds nothing. Try smaller lots under the map on the first page.",
            expert="Audit 250 at random: 50 wrong against 5 expected. 42 min a week, permanently."), whole=True, ms=28_000),
    ],
)
