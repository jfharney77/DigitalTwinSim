"""The tour of PowerProtect Backup Services: up to day 31, and to the day on which the copies go too."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "day-thirty-one"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk between two clouds, to see what happens to somebody's mail after they have left the company.",
            standard="Seven stops: a mailbox, its copy, and what ends the life of each.", expert="Licence removal, purge, preserved users, subscription lapse."),
    beats=[
        beat("rented-mail", "A thousand rented mailboxes", "The mail lives with Microsoft", ["mailboxes", "licences"], dict(
            novice="On the left are a thousand mailboxes in Microsoft's data centres, ten to a square. The company pays for every person, month after month. Microsoft looks after the mail "
                   "well. A broken disk there doesn't cost anybody a letter.",
            standard="A thousand mailboxes in Microsoft's cloud, each kept because a licence is paid for its owner. Broken hardware is not what threatens them.",
            expert="1,000 licensed mailboxes. Hardware loss is covered."), ms=20_000),
        beat("the-second-cloud", "A copy somewhere else", "A second firm makes copies", ["copies", "contract", "keeping-rule"], dict(
            novice="On the right is the backup service. Once a day it copies every mailbox into another firm's data centres. There is one contract for everything, and a rule that says "
                   "how long to keep it.",
            standard="The service copies every mailbox once a day into Amazon's cloud. One contract pays for all of it, and the company sets how long copies stay.",
            expert="Daily copy to Druva on AWS; one subscription, customer retention."), whole=True, ms=20_000),
        beat("the-last-day", "A hundred people leave", "A branch closes, and the sand runs", ["mailboxes", "sand-glass", "licences"], dict(
            novice="A branch closes. A hundred people go home for the last time, and the company cancels their licences to save the money. The bottom row turns orange. Microsoft holds these "
                   "mailboxes for thirty days.",
            standard="100 licences are withdrawn on the last day. The bottom row turns orange: Microsoft holds these mailboxes for 30 days and no longer.",
            expert="100 licences removed; 30-day window opens."), whole=True, ms=26_000,
             question=question(L, dict(novice="Someone left six weeks ago, and the licence was cancelled on the same day. Where is the mail now?",
                                       standard="A licence was withdrawn six weeks ago. Where is that person's mail?", expert="Licence gone for 42 days. State of the mailbox?"),
                               [(dict(novice="In the recycle bin, where it can be fetched back", standard="In the recycle bin", expert="Soft-deleted"), False),
                                (dict(novice="Still with Microsoft, but locked until somebody pays again", standard="With Microsoft, locked", expert="Retained, access blocked"), False),
                                (dict(novice="Gone, unless somebody made a copy", standard="Gone, unless somebody has a copy", expert="Purged; backup only"), True)],
                               dict(novice="Six weeks are 42 days. Microsoft holds the mail for 30 and then deletes it for good.",
                                    standard="42 days are more than 30, and after 30 Microsoft deletes the mail for good.", expert="42 > 30: purged."))),
        beat(SIGNATURE_STEP_ID, "Day 31", "Day 31", ["mailboxes", "copies"], dict(
            novice="The bottom row on the left is dark. Microsoft has deleted a hundred mailboxes, on the day it said it would. Nothing broke, and nobody did anything wrong. Now look at the right. "
                   "The same row is still there, in yellow. The backup never asked who has a licence, so the end of the licence meant nothing to it. If a customer writes next year "
                   "and disputes a promise, the answer is in one of those yellow squares.",
            standard="On day 31 Microsoft deletes the hundred, as announced. No fault, no attack, only a rule. The copies of the same hundred stay, in yellow, because their cloud knows "
                     "nothing about Microsoft's licences. Without them a hundred people's mail would be gone today.",
            expert="Purge by policy, not failure. Preserved users keep the only remaining copies."), whole=True, ms=36_000),
        beat("some-come-back", "Two years later", "Ten come back", ["copies", "mailboxes"], dict(
            novice="Ten of the hundred are hired again. They find their old letters in their new mailboxes, because the service wrote them back. The other ninety stay as copies.",
            standard="Ten people return, and their mail is written back into new mailboxes. Ninety exist only as copies.",
            expert="10 restored, 90 copy-only."), whole=True, ms=20_000),
        beat("rented-too", "The copies were rented too", "The contract for the copies ends", ["copies", "contract", "keeping-rule"], dict(
            novice="Now the company saves money on the right as well and lets the backup contract end. There are thirty days to fetch the copies, and nobody does. Then the whole right side goes "
                   "dark. The rule of ten years was part of the contract and ended with it. Whoever needs mail for ten years has to pay for ten years, or fetch it in time.",
            standard="The backup contract runs out. After 30 days in which nobody fetches the copies, they are deleted, and the ten-year rule with them. Whoever must keep mail for ten years has "
                     "to renew for ten years, or carry the data out in time. Try other rules under the map on the first page.",
            expert="Subscription lapse: 30 days retrieval, then deletion. Retention is only as long as the renewals."), whole=True, ms=28_000),
    ],
)
