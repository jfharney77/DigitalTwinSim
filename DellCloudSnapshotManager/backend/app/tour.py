"""The tour: from the list that is out of date to the word that anybody can change."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "born-with-the-right-word"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past four hundred rented computers, to see how a backup can find machines that nobody told it about.",
            standard="Seven stops: a field of machines, a list, a word, a capital letter and a tidy team.", expert="CSM: resource-based against tag-based scope."),
    beats=[
        beat("the-field", "A field of machines", "Machines that come and go", ["field"], dict(
            novice="Every small square is a computer that a company rents in a cloud. Three hundred are running. New ones are started all the time, by people who don't think about backup.",
            standard="300 virtual machines in a cloud, and more every week. The people who start them aren't the people who look after backup.",
            expert="300 instances, continuously provisioned."), ms=20_000),
        beat("two-ways", "Two ways to say whom you mean", "A plan has to know whom it means", ["list", "word", "timetable"], dict(
            novice="On the left are the two ways to tell the service whom to save. One is a list of names. The other is a word that has to be on a machine's label.",
            standard="A plan goes by a list of machines or by a tag. The timetable says when it runs.",
            expert="Scope by resource or by tag, plus schedule."), ms=20_000),
        beat("a-good-list", "A good list", "A list of 300 names", ["list", "field", "snapshots"], dict(
            novice="We begin with the list. Somebody has ticked all three hundred machines, and that night every one is saved.",
            standard="With a list of all 300 machines, all 300 are saved.", expert="300 of 300 by list."), whole=True, ms=18_000),
        beat("out-of-date", "The list falls behind", "Three months later", ["list", "field"], dict(
            novice="Three months have passed, and a hundred machines have been added. The list doesn't know them. They're the orange block at the bottom. So the company throws the list away, and from now on the plan goes by the word \"backup\".",
            standard="100 machines are new and not on the list, so nobody saves them. The company now changes the plan to the tag \"backup\".",
            expert="100 uncovered. Switching to tag scope."), whole=True, ms=26_000,
             question=question(L, dict(novice="On Tuesday afternoon a programmer starts a new machine with the word \"backup\" on it, and tells nobody. When is it saved for the first time?",
                                       standard="A programmer starts a machine on Tuesday afternoon with the right tag and tells nobody. When is it first saved?", expert="Tagged instance created Tuesday 15:00, nobody informed. First snapshot?"),
                               [(dict(novice="When the person in charge of backup notices it", standard="When somebody adds it to the plan", expert="After manual assignment"), False),
                                (dict(novice="At once, as soon as it's running", standard="Immediately when it starts", expert="At creation"), False),
                                (dict(novice="That same night, at the next round", standard="At the next run, that night", expert="Next scheduled run"), True)],
                               dict(novice="The plan looks for the word every time it runs. The machine has it, so it's meant, and the next round is that night at two.",
                                    standard="The plan looks up the tag at each run, so a new machine joins at the next one, 02:00 that night.", expert="Scope is resolved at run time: 02:00."))),
        beat(SIGNATURE_STEP_ID, "Born with the right word", "The plan goes by a word", ["word", "field", "snapshots"], dict(
            novice="The orange block is gone. Nobody has added a hundred names. The plan asks each machine for the word, and those that have it are in, the ones that will be made tomorrow as well. Now look at the "
                   "orange squares that are left, scattered over the field. Those twenty say \"Backup\", with a capital B. In this cloud that is a different word. Nobody refuses these machines, and nobody complains. They are just not meant.",
            standard="380 of 400 are saved, the new ones among them, and nobody had to be told about them. The 20 that remain carry \"Backup\" with a capital, and Amazon's cloud tells the two words apart. "
                     "A wrong word isn't an error. The machine is outside the plan, and nothing is reported.",
            expert="380 of 400 by tag match, new instances auto-enrolled. 20 \"Backup\" ≠ \"backup\" on AWS: silent exclusion."), whole=True, ms=36_000),
        beat("ask-the-other-way", "Ask who is missing", "Ask for those left out", ["left-out", "field"], dict(
            novice="There is a way to find them. You have to ask the service who isn't saved, and it writes a list of those. Twenty labels are corrected, and all four hundred are green.",
            standard="The report of unprotected machines finds the 20. With their labels corrected, all 400 are saved.",
            expert="Unprotected Resources report, re-tag, 400 of 400."), whole=True, ms=20_000),
        beat("somebody-tidies", "The price: a word others can change", "A team tidies up its labels", ["field", "nightly-report", "left-out"], dict(
            novice="Then a team tidies up its labels, and 150 machines drop out of the backup in one night. The report at the bottom right says \"no errors\", and that is true: every job that ran went well. "
                   "So don't ask only what went wrong. Ask every week who was left out.",
            standard="150 machines lose the word and the backup with it, and the nightly report shows no errors. It can only speak of jobs that were started. Order the other report for every week. You can try the capital "
                     "letter in both clouds under the map on the first page.",
            expert="150 out of scope, 250 jobs, 0 failed. Schedule the unprotected report, restrict tag edits."), whole=True, ms=26_000),
    ],
)
