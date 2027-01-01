"""The Advisor's tour: to the thirty machines behind a report of 100%, and the ten it couldn't see."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "no-failure-because-no-attempt"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a firm whose backup report is perfect, to look for what the report leaves out.",
            standard="Seven stops: from a report of 100% to the machines it never mentions.", expert="Job success against machine coverage, in seven stops."),
    beats=[
        beat("the-firm", "Four hundred squares", "A firm with 400 machines", ["vmware-list", "branch"], dict(
            novice="This firm has four hundred machines, and each is a small square. Every list on the map keeps a machine at the same place, so that two lists can be compared at "
                   "a glance.",
            standard="Four hundred machines, one square each. A machine sits at the same place in every list. VMware at the main site knows 390 of them, and a branch has ten.",
            expert="400 machines: 390 in the main vCenter, ten elsewhere."), whole=True, ms=20_000),
        beat("the-backup-list", "What the backup was told", "The backup program has its own list", ["backup-list", "report"], dict(
            novice="Every night the backup program copies the machines on its own list. Somebody once typed those names in. The dark squares were never typed in.",
            standard="The backup program knows 360 machines, because it was told about 360. Its morning report counts how many of those jobs went well.",
            expert="360 configured clients, and a report over their jobs."), ms=20_000),
        beat("four-in-orange", "Four failures, named", "Four backups fail", ["backup-list", "report"], dict(
            novice="On the first morning the report says 98.9%. Four squares are orange. The report names them, and somebody can repair them. That part works well.",
            standard="356 of 360 jobs succeed. The four failures are named, so they can be repaired. The report does its job.",
            expert="356/360, failures named."), ms=18_000),
        beat("a-perfect-report", "One hundred percent", "The report says 100%", ["report", "backup-list"], dict(
            novice="The four are repaired, and the report says one hundred percent.",
            standard="The next night every job succeeds, and the report is perfect.",
            expert="360/360."), ms=22_000,
             question=question(L, dict(novice="Last night's report says 100%. What does it tell you about a server that was set up last week?",
                                       standard="The report says 100%. What does that say about a server set up last week?", expert="Success rate 100%. Status of a client added to vCenter last week?"),
                               [(dict(novice="That it was copied, like all the others", standard="It was backed up", expert="Protected"), False),
                                (dict(novice="That it went wrong at first and was tried again", standard="It failed and was repeated", expert="Failed, then retried"), False),
                                (dict(novice="Nothing, unless somebody told the backup program about it", standard="Nothing, unless somebody told the backup about it",
                                      expert="Unknown unless configured"), True)],
                               dict(novice="The report counts copies that were tried. A server nobody mentioned wasn't tried, so the report has nothing to say about it.",
                                    standard="It's a share of the jobs. Without a job a machine is in neither figure.", expert="No job, no row, no effect on the rate."))),
        beat(SIGNATURE_STEP_ID, "No failure, because no attempt", "No failure, because no attempt", ["backup-list", "vmware-list", "advisor"], dict(
            novice="Now the Advisor fetches a second list, from the software that runs the machines, and lays it beside the first. Thirty squares turn yellow. Those machines have "
                   "no copy. They never failed, because nobody ever tried. They were there yesterday too, behind the hundred percent.",
            standard="Data Protection Advisor compares the 360 names of the backup program with the 390 of VMware. Thirty have no partner. No backup of theirs ever failed, because "
                     "none was attempted. Nothing changed overnight except that somebody compared.",
            expert="390 minus 360: 30 VMs with no job ever, invisible to the success rate."), whole=True, ms=36_000),
        beat("eyes-and-no-hands", "It tells, people act", "People decide about the thirty", ["advisor", "backup-list", "vmware-list"], dict(
            novice="The Advisor can't copy anything. People add twenty-four of the machines to the backup. Six stay without, because losing them would not hurt.",
            standard="It makes no backups itself. People give 24 machines a job and leave six without one on purpose. The backup report says 100% before and after.",
            expert="Read-only. 24 added, six accepted."), whole=True, ms=22_000),
        beat("the-list-nobody-gave", "What it couldn't see either", "Ten more, from a list nobody had given", ["inventory", "advisor", "branch"], dict(
            novice="A month later the firm's own list of purchases is added, and ten more machines turn up in a branch. The Advisor hadn't known about them. A program that compares "
                   "lists is only as good as the lists it gets.",
            standard="With the firm's inventory as a third list, ten more appear. Until then the Advisor was as blind to them as the backup program. An empty result needs the same "
                     "care: one of Dell's reports finds nothing with Avamar, by design.",
            expert="CMDB adds ten. DPA sees only connected sources, and one stock report returns nothing for Avamar."), whole=True, ms=28_000),
    ],
)
