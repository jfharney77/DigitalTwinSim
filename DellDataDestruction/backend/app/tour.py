"""The shredder's tour: up to the comparison that finds three drives nobody brought."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-three-nobody-brought"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past a shredder and two lists, to find out what a list can't know.", standard="Seven stops through two days of shredding, and one comparison afterwards.",
            expert="Onsite shred: proof of destruction against proof of completeness."),
    beats=[
        beat("the-shredder-comes", "A shredder comes to the drives", "The shredder comes to the drives", ["table", "shredder", "dell-list"], dict(
            novice="A company closes a server room. Dell comes with a shredder, turns the old drives into metal chips, and writes down the number of each one.",
            standard="Dell shreds a company's old drives at the company's own place, and notes the serial number of each piece.", expert="Onsite shred with a serialized log."), ms=20_000),
        beat("a-list-first", "A list, before anything else", "The company writes its own list", ["own-list"], dict(
            novice="Before the day, somebody at the company wrote down every drive it owns. There are 400, and each yellow square is one. Nobody had asked for this list.",
            standard="The company has listed its 400 drives by serial number before the first one was pulled. Dell doesn't ask for such a list.", expert="Inventory by serial: 400."), ms=20_000),
        beat("first-day", "The first two hundred", "First day at the shredder", ["table", "shredder", "dell-list"], dict(
            novice="On Monday two hundred drives go through. Dell's list on the right grows. The three blue squares are drives whose label couldn't be read, so they have no number.",
            standard="200 pieces on the first day. Green has a number on Dell's list, and the three blue ones had no readable label.", expert="200 pieces, 3 unlabeled."), whole=True, ms=20_000),
        beat("empty-table", "All destroyed", "The table is empty", ["table", "dell-list", "signature"], dict(
            novice="On Tuesday evening the table is empty. Dell's paper says: 397 pieces, all destroyed. The company signs. Every word is true.",
            standard="After the second day the table is empty. 397 pieces, all destroyed, signed for by the company. All of it is true.", expert="397 shredded, signed off."), whole=True, ms=26_000,
             question=question(L, dict(novice="Three of the company's drives are not among them. How will it ever find out?", standard="Three drives are missing. How does the company learn of it?",
                                       expert="3 of 400 were never presented. What reveals it?"),
                               [(dict(novice="It is written in Dell's report", standard="From Dell's report", expert="The shred report"), False),
                                (dict(novice="By laying the report beside the list it wrote itself", standard="By comparing the report with its own list", expert="Reconciling report and inventory"), True),
                                (dict(novice="Dell counts the empty places in the servers", standard="Dell counts the empty slots in the servers", expert="Dell audits the empty bays"), False)],
                               dict(novice="Dell only sees what is on the table. The company's own list is the one paper that also has the drives that weren't.",
                                    standard="Dell records what it is shown. Only the company's list also has the drives it wasn't shown.", expert="The report's scope is what was presented."))),
        beat(SIGNATURE_STEP_ID, "The three nobody brought", "The two lists side by side", ["own-list", "compare", "dell-list", "report"], dict(
            novice="Five weeks later the report is here, and somebody sits down with both lists. Number after number gets a tick. Ten squares stay orange. Seven pieces went through without a number, so "
                   "three drives were never on the table at all. Nothing has happened since Tuesday. Only now does somebody know. Without the list on the left, the story would have ended with \"all "
                   "destroyed\".",
            standard="The report is compared with the company's own list. Ten lines have no tick, seven pieces had no number, and so three drives were never brought. Nothing has changed since Tuesday except "
                     "that somebody knows. Dell's paper is right, and it could never have said this.",
            expert="400 − 397 = 3 never presented. The report is correct and silent about them."), whole=True, ms=38_000),
        beat("the-drawer", "Two in a drawer", "Two turn up in a drawer", ["drawer", "under-desk", "own-list"], dict(
            novice="Now they search. Two drives lie in a drawer. The third is in a server that was lent to somebody and still runs under a desk. We can see it here. The company still can't, but it knows "
                   "that there is one to look for.",
            standard="Two are found in a drawer. The third runs in a server that was lent out years ago. It hasn't been found, and one line of the list keeps asking for it.",
            expert="2 recovered, 1 outstanding in a lent-out server."), whole=True),
        beat("what-it-costs", "What it costs", "Two turn up in a drawer", ["shredder", "own-list"], dict(
            novice="The price is the week of writing before, and a second visit for two drives, which costs extra because the service is made for two hundred and more. Take the list away under the map on "
                   "the first page, and see what is left.",
            standard="The list costs days of work beforehand. The second visit costs fees, since it is for two pieces and not 200. Under the map on the first page you can take the list away.",
            expert="Cost: inventory effort plus a sub-minimum revisit."), whole=True),
    ],
)
