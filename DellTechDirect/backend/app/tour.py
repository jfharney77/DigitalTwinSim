"""TechDirect's tour: up to the month in which the help desk sorts its faults."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "three-minutes-if-you-know"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk from a broken laptop to the part that cures it, along the slow road and the quick one.",
            standard="Eight stops along the roads by which a spare part is ordered from Dell.", expert="Phone dispatch against self-dispatch, 100 incidents."),
    beats=[
        beat("a-hundred-faults", "A hundred broken laptops", "A hundred faults in a month", ["faults"], dict(
            novice="Each square on the left is a broken laptop. A big company has about a hundred of them every month. For each one the help desk needs a part from Dell, and there is more than one road to it.",
            standard="On the left are the hundred faults that a large company has in a month. Every one needs a part from Dell.", expert="100 incidents a month."), ms=18_000),
        beat("the-telephone", "The road with three gates", "The road over the telephone", ["ring-up", "questions", "try-this", "van"], dict(
            novice="The upper road is the telephone. First gate: which laptop is it? Second gate: what is wrong with it? Third gate: have you tried this? Only then does the van set off. By Dell's own count that takes 27 "
                   "minutes on average.",
            standard="The telephone has three gates: the laptop's number, Dell's questions, and a few things to try. Dell puts it at 27 minutes on average.", expert="Phone: entitlement, diagnosis, guided tests. 27 min."), whole=True),
        beat("the-form", "The road with one gate", "The road with the form", ["course", "form", "van"], dict(
            novice="The road below it has a single gate, a free course that you pass once. After that you write down which part you need, and it is sent. Three minutes at most. Nobody asks how you know.",
            standard="TechDirect has one gate, a free course. After that a form of up to three minutes is enough, and Dell takes your word for which part it is.", expert="Self-dispatch: certified once, 3 min, no triage."), whole=True, ms=20_000),
        beat("all-by-phone", "A month of calls", "Everything by telephone", ["faults", "hours", "second-part"], dict(
            novice="Here everything goes by telephone. The bar at the bottom is full: 45 hours. But look at the squares. Only three are orange, which means that three laptops got the wrong part.",
            standard="All 100 by telephone: 45 hours, and three wrong parts.", expert="45 h, 3 repeats."), whole=True, ms=20_000),
        beat("all-by-form", "A month of forms", "Everything by form", ["form", "faults", "second-part", "hours"], dict(
            novice="Now everything goes by form. The bar has shrunk to five hours. But ten squares are orange. Ten times the help desk was wrong and nobody noticed until the part was fitted. Each of those laptops goes round "
                   "again.",
            standard="All 100 by form: five hours, and ten wrong parts. The help desk is right nine times out of ten, and nobody catches the tenth.", expert="5 h, 10 repeats."), whole=True, ms=28_000,
             question=question(L, dict(novice="The form saves forty hours, and it sends more wrong parts. Which faults should the help desk order by form?",
                                       standard="Your help desk guesses right nine times out of ten. Which faults should it order by form?", expert="90% first-guess accuracy: what goes by form?"),
                               [(dict(novice="All of them, because the time saved is worth ten mistakes", standard="All of them", expert="All"), False),
                                (dict(novice="None, because every wrong part is one too many", standard="None of them", expert="None"), False),
                                (dict(novice="Only the ones that it has seen before and can name", standard="The ones it has seen before", expert="Known faults only"), True)],
                               dict(novice="The mistakes are not spread evenly. They sit among the faults that nobody at the help desk has met before.",
                                    standard="The wrong guesses are nearly all among the unfamiliar faults, and those are the ones for which questions help.", expert="Errors cluster in the unfamiliar 20."))),
        beat(SIGNATURE_STEP_ID, "Three minutes, if you know", "What you know by form, the rest by telephone", ["faults", "form", "questions", "hours"], dict(
            novice="This is the month with both roads in use. Eighty faults are old friends, and they take the yellow road. Twenty are strange, and they take the blue one, where somebody asks. The bar stands at thirteen hours, "
                   "far below 45. And only three squares are orange, as few as with the telephone alone. The quick road is for what you know. For the rest, the questions are worth their time.",
            standard="80 familiar faults go by form, 20 unfamiliar ones by telephone. Thirteen hours, and three wrong parts, as few as with calls alone. The form is quick because it trusts you, so it is right for the faults for "
                     "which you can be trusted.",
            expert="Split by familiarity: 13 h at the phone's repeat rate. Triage is worth 27 min only where the prior is weak."), whole=True, ms=38_000),
        beat("not-by-form", "Some never go by form", "Five that the form refuses", ["faults", "ring-up"], dict(
            novice="Five squares are blue now. They are faults in a storage box, and Dell sends no parts for those by form. The telephone stays on the desk.",
            standard="Storage is mostly left out of the form. Those five go by telephone, however well the help desk knows them.", expert="Storage ineligible: phone only."), whole=True, ms=16_000),
        beat("nobody-asks", "When nobody is left to wonder", "A program orders the parts", ["program", "faults", "second-part"], dict(
            novice="At the end a program orders by itself. It costs no time at all, and it has one bad rule: a loud fan is a broken fan. In a hot week forty laptops get a fan for nothing. First Dell's questions went, and then the last "
                   "person who might have asked one. On the first page you can try your own numbers.",
            standard="A program with a bad rule orders 40 needless fans in a hot week, in no time at all. The first shortcut left out Dell's questions, and this one leaves out yours. Try your own numbers under the map on the first "
                     "page.",
            expert="API plus naive rule: 0 h, 40 false dispatches. Automate only on unambiguous signals."), whole=True, ms=28_000),
    ],
)
