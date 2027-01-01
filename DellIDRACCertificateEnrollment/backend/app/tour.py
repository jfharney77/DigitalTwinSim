"""The tour: a week of dull work, servers that do it themselves, and an office that has closed."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nobody-renews-anything"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a field of a thousand servers, to see what happens when work does itself.", standard="Seven stops with 1,000 certificates, from the round by hand to an office that has closed.", expert="iDRAC auto-enrollment, up to a silent CA outage."),
    beats=[
        beat("a-thousand-passports", "A thousand passports", "A passport for every server", ["servers", "office"], dict(
            novice="Each cell stands for five servers. Each server carries a certificate, a passport that proves who it is. The office on the right issues them.",
            standard="One cell for five servers, each with a certificate from the issuing office on the right.", expert="1,000 iDRAC certificates, one CA."), whole=True, ms=18_000),
        beat("once-a-year", "A dull week in spring", "Once a year, by hand", ["person", "servers"], dict(
            novice="By hand it takes two minutes for each. Once a year somebody does it a thousand times, and then it is good for a year.",
            standard="Once a year somebody renews them all by hand, 30 hours of work.", expert="30 h a year by hand."), whole=True, ms=18_000),
        beat("forgotten", "Eight times a year, and once forgotten", "Every 47 days, and one round is forgotten", ["servers", "person", "life"], dict(
            novice="Now they last 47 days only, and the same week of work comes eight times a year. One round is forgotten, and the whole field turns orange.",
            standard="With 47 days it is eight rounds a year, 240 hours. One is left out, and all 1,000 run out in the same week.", expert="240 h a year; one missed round expires everything."), whole=True, ms=20_000),
        beat("by-themselves", "The servers do it themselves", "The servers do it themselves", ["servers", "office", "person"], dict(
            novice="Now every server asks the office for itself, a few each day. The field stays green, and the person reads the paper. That goes well for two years.",
            standard="Now each server asks the office itself, about 30 a day. The field stays green, and nobody has anything to do. That goes well for two years.", expert="About 30 renewals a day, 0 h of work."), whole=True, ms=26_000,
             question=question(L, dict(novice="Nobody has to renew anything any more. Is there still something that one should look at?", standard="The servers have renewed their own certificates for two years. What should one still look at?",
                                       expert="What still needs monitoring?"),
                               [(dict(novice="No, that is the good thing about it", standard="Nothing any more", expert="Nothing"), False),
                                (dict(novice="Yes, whether the office still answers", standard="Whether the issuing office answers", expert="CA reachability and status"), True),
                                (dict(novice="Yes, every single server once a month", standard="Each server, once a month", expert="Every node monthly"), False)],
                               dict(novice="The servers can do everything except open the office. If it stays shut, they ask in vain, and they ask quietly.",
                                    standard="All the servers depend on one thing that they can't renew themselves, and that is the office.", expert="The CA is the single dependency, and its failure is silent."))),
        beat(SIGNATURE_STEP_ID, "Nobody renews anything", "The office has been closed for 20 days", ["office", "servers", "status", "person"], dict(
            novice="The office has been closed for 20 days. For two weeks there was nothing to see, because all the passports were still good. Now the field is turning, first yellow, then orange. 182 have run out. On the right stands the word Error, "
                   "606 times. And the person reads the paper, for that is what the last two years have taught them. Nobody renews anything any more. That was the aim, and now it is the trouble.",
            standard="The office stopped 20 days ago, and for 14 of them nothing showed. Now 182 certificates have run out and 424 are overdue. 606 iDRACs show Error, and nobody reads it. Nobody renews anything any more, neither the person nor "
                     "the servers. The work is gone, and with it the one who would have noticed.",
            expert="Day 20 of a CA outage: 182 expired, 424 in the margin, 606 in Error, zero humans watching."), whole=True, ms=36_000),
        beat("open-again", "Open again", "It is open again, and all ask at once", ["office", "servers"], dict(
            novice="The office runs again, and 606 servers ask on one day. By evening all is green. It was no disaster. It was three weeks in which nobody knew.",
            standard="Once the office runs again, 606 servers ask on one day, and all is green by evening.", expert="Burst of 606, all valid."), whole=True, ms=18_000),
        beat("one-look-a-day", "One look each morning", "Somebody looks at the office", ["status", "alarm", "person"], dict(
            novice="The next time somebody looks each morning. On the third day the closed office is found. A few are late, and none has run out. So a small piece of work remains, and it should. Close the office yourself under the map on the first "
                   "page, and count the days that nobody notices.",
            standard="With one look at the status each morning, the closed office is found on the third day, and nothing has run out. That small piece of work has to stay. Under the map on the first page you can close the office yourself.",
            expert="Daily status check: outage caught inside the margin. Try the planner."), whole=True, ms=24_000),
    ],
)
