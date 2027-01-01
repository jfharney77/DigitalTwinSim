"""The ME5 tiering tour: a Monday morning, a small lift, and Tuesday."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "fast-the-next-morning"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short visit to a storage box that tidies itself, and a look at its watch.",
            standard="Six stops with the ME5's automated tiering, from a Monday morning to the Monday after.", expert="ME5 tiering: promotion rate against a shifted working set."),
    beats=[
        beat("two-shelves", "A short shelf and a long one", "A few fast disks and many slow ones", ["fast", "slow"], dict(
            novice="This is a storage box, drawn as two shelves. The upper one is short and fast, because fast disks cost a lot. The lower one is long and slow. Each square is 20 gigabytes, and to the people "
                   "who use it, it all looks like one large disk.",
            standard="An ME5 with 2,000 GB of SSDs above and 8,000 GB of hard disks below. Servers see one space and don't know what lies where.",
            expert="Two tiers in one pool."), ms=22_000),
        beat("a-small-lift", "Twenty pieces every five seconds", "It counts, and it carries", ["controller", "lift-up", "lift-down", "mark"], dict(
            novice="The box counts which pieces are read. Every five seconds it takes the busiest ones up, at most twenty, which is 80 megabytes. It could carry more, but then the people working would notice. When the "
                   "upper shelf is 95 percent full, quiet pieces come down.",
            standard="Every five seconds the busiest pieces go up, at most 80 MB of them. The limit protects the work that is going on. Quiet pieces come down at 95% full.",
            expert="80 MB per 5 s cycle, demotion at 95%."), ms=26_000),
        beat("monday-at-nine", "An old project wakes up", "Nine o'clock, and all of it is slow", ["slow", "people", "clock"], dict(
            novice="Monday, nine o'clock. Somebody opens an old project of 1,000 gigabytes. All of its yellow squares are on the lower shelf, because nobody has needed them for months.",
            standard="Monday at nine. A project of 1,000 GB is opened, and every piece of it is on the slow disks.",
            expert="1 TB working set, cold."), whole=True, ms=20_000),
        beat("an-hour-later", "An hour later", "Ten o'clock", ["lift-up", "fast", "slow", "clock"], dict(
            novice="The box saw quickly what is wanted, and the lift is running. Three squares have arrived upstairs, and three blue ones have come down for them.",
            standard="The array has recognized the project and carries at its full rate. Three squares are up, 58 GB, and as much has gone down.",
            expert="57.6 GB promoted after 1 h."), whole=True, ms=26_000,
             question=question(L, dict(novice="The project has 1,000 gigabytes. When will all of it be on the fast disks?",
                                       standard="The project is 1,000 GB in size. When is all of it on the fast disks?", expert="1 TB in all. Fully promoted when?"),
                               [(dict(novice="Any moment now, because the box looks every five seconds", standard="Within minutes, since it looks every five seconds", expert="Within a few cycles"), False),
                                (dict(novice="By lunchtime, once it has got going", standard="Around noon", expert="Around t = 3 h"), False),
                                (dict(novice="In the middle of the night", standard="Between midnight and morning", expert="After about 17 h"), True)],
                               dict(novice="It looks often, but it carries little each time. That makes 58 gigabytes an hour, so 1,000 take more than seventeen hours.",
                                    standard="It is quick to notice and slow to carry. At 57.6 GB an hour, 1,000 GB take 17.4 hours.", expert="1,000 / 57.6 = 17.4 h."))),
        beat(SIGNATURE_STEP_ID, "Fast the next morning", "The next morning, everything is fast", ["fast", "people", "clock"], dict(
            novice="It took until after two at night. Now it is Tuesday, and every yellow square is upstairs. Nobody moved a file, and nobody had to decide anything. That is the good part. The other part is "
                   "Monday: when people went home at five, not half of the project was fast.",
            standard="The last piece went up at 02:22, and on Tuesday the whole project is on the SSDs. Nobody moved a file or changed a setting. But all of Monday was worked with less than half of it "
                     "there. The box is quick to understand and slow to carry.",
            expert="100% from 17.4 h on, with no admin action. Day one peaked at 46%."), whole=True, ms=36_000),
        beat("the-next-monday", "And the Monday after", "The Monday after, another project", ["slow", "fast", "people"], dict(
            novice="A week later there is another old project, and it starts at the bottom again. If your work changes every week, plan for that, or read the project through on Sunday so that the box sees it early. If "
                   "your work stays the same, you had the slow day once. Try your own numbers in the panel under the map on the first page.",
            standard="The next project starts on the slow disks. Work that stays the same pays the first slow day once, and work that changes weekly pays it weekly. Reading the project through the day before "
                     "gives it a head start. The panel under the map shows how long yours would take.",
            expert="Every working-set shift restarts at zero. Pre-read, or buy all flash."), whole=True, ms=28_000),
    ],
)
