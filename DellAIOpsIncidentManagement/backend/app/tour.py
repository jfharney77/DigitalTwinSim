"""The tour: two folds that help, and a rule under which fewer tickets are worse."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "fewer-is-not-better"
_FOUR = [f"ticket-{i}" for i in (1, 2, 3, 4)]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through one bad night in a computer hall, and through the rule that decides how many tickets it makes.",
            standard="Seven stops from 1,700 messages to a handful of tickets, and to the rule that makes one too few.", expert="Deduplication, correlation, and the cost of over-correlating."),
    beats=[
        beat("a-bad-night", "Three troubles", "Three troubles, and three tools that watch", ["source-1", "source-2", "source-3", "troubles"], dict(
            novice="It is one in the morning, and three things are broken. The strip at the bottom left shows them, each in its colour. The three programs on the left have begun to complain. We can see what is really wrong. The service in the middle can't.",
            standard="Three real troubles, in yellow, blue and green, and three tools that report them. The strip at the bottom is for us. The service never sees it.",
            expert="Three root causes, three sources. Ground truth bottom left."), ms=20_000),
        beat("all-of-it", "1,700 messages", "Nothing is folded", ["messages", "on-duty"], dict(
            novice="An hour later there are 1,700 messages. Every small square is five of them. The person on duty would have to read them all to find three troubles.",
            standard="1,700 messages about three troubles, one square for five. Unfolded, all of them land with one person.",
            expert="1,700 events, three causes."), whole=True, ms=20_000),
        beat("first-fold", "The easy fold", "The same message counts once", ["messages", "gate-1", "alerts"], dict(
            novice="The first fold only asks: have I heard exactly this before? If so, it counts one more and says nothing. Of 1,700 messages, 29 are left. This fold can't go wrong, because it joins only what is the same.",
            standard="Repeated messages are counted and not shown again. 29 alerts are left. A complete match is asked for, so two different things are never joined.",
            expert="Exact-match deduplication: 29 alerts."), whole=True),
        beat("second-fold", "The fold that has to guess", "Alike and close in time", ["alerts", "gate-2", "rule", *_FOUR[:3]], dict(
            novice="The second fold puts together what looks alike and comes at about the same time. It follows the rule under it. Tonight the rule is a good one: three tickets, one of each colour.",
            standard="Alerts that fit the rule become one incident. Three tickets, one for each trouble. This is a guess from words and times, and tonight it is right.",
            expert="Correlation under a sound definition: 3 for 3."), whole=True),
        beat("too-strict", "Too strict", "A stricter rule", ["rule", "rule-region", *_FOUR], dict(
            novice="Somebody asks for names that match to the letter. One team leaves out a hyphen, and the yellow trouble now has two tickets. That is a nuisance, but every colour still has a ticket. Next, the rule will be loosened instead.",
            standard="At 100% a missing hyphen splits the sign-in trouble into two tickets. Double work, and nothing is lost. The next change goes the other way.",
            expert="Region at 100%: 4 for 3. Duplicate effort only. Next: looser."), whole=True,
             question=question(L, dict(novice="After the next change there are two tickets a night and not three. Is that good news?", standard="A looser rule brings two tickets and not three. Is that better?", expert="Incident count drops from 3 to 2 after a rule change. Improvement?"),
                               [(dict(novice="Yes, the fewer tickets the better", standard="Yes, less to open", expert="Yes, less load"), False),
                                (dict(novice="No, two is always too few", standard="No, never", expert="No"), False),
                                (dict(novice="Only if just two things were broken", standard="Only if there were two troubles", expert="Only if there were two causes"), True)],
                               dict(novice="The number of tickets should be the number of things that are broken. Nobody can tell from the tickets alone whether it is.",
                                    standard="The right number of tickets is the number of troubles. The count by itself can't show whether it was reached.", expert="Compare with the number of causes, not with last week."))),
        beat(SIGNATURE_STEP_ID, "Fewer is not better", "A looser rule", ["rule", "rule-service", "gate-2", "ticket-1", "ticket-2", "troubles"], dict(
            novice="The rule no longer asks which service an alert is about. The blue trouble and the green one are in the same place at the same hour, so they are put into one ticket, the orange one. Two tickets. The number is lower than ever, and a chart of it would look splendid. "
                   "But three things are still broken, as the strip at the bottom shows, and nothing in the service will tell you that.",
            standard="With the service left out, the shop and the mail share a ticket, because they share a region and an hour. Two tickets for three troubles. The number of tickets is the lowest of the night and the result is the worst. The number alone doesn't show it.",
            expert="Region-only correlation: 2 for 3, one incident mixed. Best count, worst outcome."), whole=True, ms=38_000),
        beat("closed-too-early", "What it costs", "The ticket is closed", ["ticket-2", "troubles", "on-duty"], dict(
            novice="At half past four the shop is mended and its ticket is closed. The mail was in the same ticket. It is still stuck, and nobody will look for it. So after every change of the rule, somebody should try it on a night whose troubles are known. That work is the price of the service, beside its "
                   "fee.",
            standard="The shop works again and the ticket is closed, with the mail trouble inside it. Nobody is told. That is why a rule has to be tried on nights whose troubles are known, and that work belongs to the price.",
            expert="Closed on the first fix, second fault untracked. Budget for validating rules on labelled incidents."), whole=True, ms=28_000),
    ],
)
