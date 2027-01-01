"""The tablet's tour: a long job, an hour on the sofa, and what that hour cost."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "two-hands-cost-a-third"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk with a tablet from a table to a sofa and back, while it is busy with a long job.", standard="Seven stops with one long job, from the table to the sofa and back again.", expert="7350 Detachable: throughput by posture."),
    beats=[
        beat("behind-the-glass", "Everything is behind the glass", "A computer behind a sheet of glass", ["table-tablet", "table-chip", "table-back"], dict(
            novice="This is a tablet with the insides of a laptop. The processor, the fans and the battery all sit behind the glass, in something you can hold in one hand. The heat they make goes out through the back.",
            standard="The Latitude 7350 Detachable, drawn from the inside. Processor, battery and two fans sit behind the screen, and the heat leaves through the back.", expert="Tablet with laptop silicon; heat exits at the rear."), ms=20_000),
        beat("drawn-twice", "One tablet, drawn twice", "The same tablet, in two places", ["table-tablet", "hands-tablet", "photos"], dict(
            novice="There is one tablet, and it is drawn twice. On the left it stands on a table. On the right it is in somebody's hands. At the bottom right is its job, three hundred photos, one small square for each.",
            standard="Left is the table and right the hands, with the same tablet in both. Below on the right is the job: 300 photos.", expert="Two postures of one device. Batch of 300."), whole=True, ms=20_000),
        beat("start", "The job begins", "The job begins on the table", ["table-tablet", "open-air", "mode"], dict(
            novice="It starts on the table, standing on its leg. The leg uncovers extra openings, and cool air comes in from behind. Nobody is touching the back.", standard="On its leg, with extra air openings uncovered, the tablet starts at 150 photos an hour.", expert="Docked start, kickstand intakes open: 150/h."), whole=True, ms=18_000),
        beat("a-third-done", "A third is done", "Forty minutes on the table", ["speed", "photos"], dict(
            novice="After forty minutes a hundred photos are done, and the yellow columns are all as tall as each other. Now somebody picks the tablet up and takes it to the sofa for an hour. The columns are about to get lower.",
            standard="100 photos in 40 minutes, at a steady 150 an hour. Now the tablet goes to the sofa for an hour, and it will slow down there.", expert="100 done at 150/h. Next hour is handheld, and slower."), whole=True, ms=24_000,
             question=question(L, dict(novice="A long job slows down when you pick the tablet up. Why?", standard="A long job slows down as soon as the tablet is picked up. Why?", expert="Why does throughput drop on pickup?"),
                               [(dict(novice="It is saving its battery", standard="To save the battery", expert="Battery saver"), False),
                                (dict(novice="Its back may not get as warm as before", standard="The back may not get as warm as before", expert="Tighter skin limit"), True),
                                (dict(novice="The wireless signal is weaker on the sofa", standard="The wireless signal is weaker there", expert="Weaker Wi-Fi"), False)],
                               dict(novice="A warm back is fine for a table and unpleasant for a hand. The only way to keep it cooler for an hour is to make less heat.", standard="Heat leaves through the back, and now there are hands on it. A cooler back means less heat, and less heat means less work.",
                                    expert="Lower skin temperature needs lower sustained power."))),
        beat(SIGNATURE_STEP_ID, "Two hands cost a third", "An hour in two hands", ["hands-tablet", "two-hands", "hands-back", "speed"], dict(
            novice="Look at the blue columns. In this hour the tablet finished a hundred photos, and on the table it would have been a hundred and fifty. Processor, battery and photos are the same as before. What is new is two hands on the back. So the tablet makes less heat, turns its fans down and takes longer. "
                   "Nothing is wrong with it. It is being polite.",
            standard="An hour in the hands gave 100 photos, where the table gives 150. A third of the speed is gone, and the only thing that changed is two hands on the back. The tablet keeps the back up to five degrees cooler and the fans 37% quieter, by Dell's figures, and it pays with speed.",
            expert="Handheld: 100/h, minus a third. Up to 5 K cooler skin and 37% less noise bought with sustained power."), whole=True, ms=34_000),
        beat("back-on-its-leg", "The price of being quick", "Back on its leg", ["table-tablet", "noise", "speed"], dict(
            novice="On the table again the columns are tall, and now you can hear the fans. The back is warmer than you would like to hold. So neither place is the better one. One is quick, and the other is pleasant.",
            standard="Back on the leg, 150 an hour and audible fans. The back is too warm to hold with pleasure. Speed and comfort take turns.", expert="150/h again, with noise and skin temperature to match."), whole=True, ms=22_000),
        beat("the-bill", "Twenty minutes", "Finished after two hours and twenty minutes", ["speed", "photos"], dict(
            novice="The job is finished after two hours and twenty minutes. The hour on the sofa cost twenty of them. Dell doesn't say what it measured its figure against, so take the size of the step as the most it can be. If you only read and write, you will never see it.",
            standard="2:20 in all, against 2:00 on the table and 3:00 in the hands. Dell's 51% is an upper limit, and Dell doesn't publish what it was compared with. For short work the difference is nothing. Try other times under the map on the first page.",
            expert="2:20 against 2:00 and 3:00. The ratio is an upper bound with an unpublished baseline."), whole=True, ms=26_000),
    ],
)
