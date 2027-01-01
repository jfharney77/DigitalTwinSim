"""The CloudPools tour: 8,000 films leave, the folder doesn't change, and later that is the trouble."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "gone-and-still-listed"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a film archive, to see how files can leave a folder and still be listed in it.",
            standard="Seven stops: a full cluster, 80 TB that leave it, and a folder that shows neither that nor what goes wrong later.",
            expert="CloudPools: stubs, cache, recall, and an orphaned account."),
    beats=[
        beat("a-full-shelf", "A shelf that is full", "A shelf with 100 places", ["cluster", "folder"], dict(
            novice="The grid at the bottom is a company's storage. Each square is a terabyte, which here means a hundred films. The block on the left is what a person sees: a "
                   "folder with 10,000 names.",
            standard="A storage cluster with 100 TB of films, one terabyte to a square, and beside it the folder as a user sees it. Four fifths of the films are never opened.",
            expert="100 TB local, 80% cold. Listing on the left."), ms=20_000),
        beat("a-rule-and-an-account", "A rule, and a rented place", "A rule and a rented place", ["rule", "account"], dict(
            novice="Someone writes a rule: whatever nobody has opened for a year may leave. And the company rents space from a cloud provider. Remember the account at the top right. "
                   "Everything will hang on it.",
            standard="The rule picks files by the last time they were opened. The account with the cloud provider is entered on the cluster, and every file that leaves will depend on it.",
            expert="Policy by access time; one cloud account."), whole=True, ms=20_000),
        beat("before-the-night", "Before the first night", "Every film is at home", ["cluster", "cloud", "folder"], dict(
            novice="It is the evening before the rule starts to work. The shelf is full of whole films, in yellow, and the cloud above is empty. Tonight 8,000 films will be sent up "
                   "there.",
            standard="The last evening with everything at home: 100 yellow squares, an empty cloud and 10,000 names. Tonight the job sends 8,000 films away.",
            expert="T minus one job run: 8,000 files selected."), whole=True, ms=24_000,
             question=question(L, dict(novice="Tonight 8,000 films leave for the cloud. What will the person on the left see in the folder tomorrow?",
                                       standard="8,000 of the 10,000 films are sent to the cloud. How does the list in the folder change?", expert="After archiving 8,000 files, the listing shows what?"),
                               [(dict(novice="2,000 names, because the other films are gone from the shelf", standard="8,000 names disappear", expert="2,000 entries"), False),
                                (dict(novice="The same 10,000 names as today", standard="It stays as it is", expert="10,000, unchanged"), True),
                                (dict(novice="10,000 names, and 8,000 of them get a new ending like .cloud", standard="The names get a new ending", expert="10,000, with a stub suffix"), False)],
                               dict(novice="Each film that leaves puts a slip in its place under the same name. The list can't tell a slip from a film.",
                                    standard="A slip of 8 KB takes the place of each film under the same name, so the list has nothing to show.", expert="SmartLink stubs keep names in place."))),
        beat(SIGNATURE_STEP_ID, "Gone, and still in the list", "Four fifths leave, and the folder stays the same", ["cluster", "cloud", "folder"], dict(
            novice="Eighty squares have turned blue. The films that were there are now in the cloud, cut into pieces, and on the shelf there is only a slip for each. The slips together "
                   "are smaller than a minute of film. And on the left the folder shows 10,000 names, as it did yesterday. Nobody at a desk has noticed anything, which is what the "
                   "company wanted.",
            standard="80 TB have left. What stays at home for them is 8,000 slips, 64 MB in all. The folder on the left shows 10,000 names in the same places, and that is the service that "
                     "was paid for. Keep this number in mind.",
            expert="80 TB offloaded for 64 MB of stubs. Listing invariant: 10,000."), whole=True, ms=36_000),
        beat("borrowed-for-a-day", "Opening one still works", "Somebody watches an old film", ["cloud", "cache"], dict(
            novice="Someone opens an old film. It takes a moment longer, because 5,000 pieces have to come down first. Then it plays. The pieces stay for a day and are thrown away.",
            standard="Opening a film fetches its 5,000 pieces into a cache, where they stay for a day. The film still lives in the cloud.", expert="Read-through to cache, 1 d."),
             whole=True, ms=20_000),
        beat("a-contract-ends", "The same number again", "A contract is ended that nobody claimed", ["account", "cloud", "folder"], dict(
            novice="Now somebody ends the contract at the top right, because it seemed to belong to nobody. All 7,000 films that were still in the cloud are out of reach, in orange. "
                   "Look at the folder: 10,000 names. The number that was so pleasant in March is the reason why nobody is warned in November.",
            standard="The account is deleted, and 70 TB are out of reach. The slips are untouched, so the folder still shows 10,000 names. What reassured everybody in March can't warn "
                     "anybody now.",
            expert="Account gone, 70 TB orphaned, listing still 10,000."), whole=True, ms=28_000),
        beat("the-price", "What it takes to sleep well", "The first person to open one finds out", ["folder", "slip", "account"], dict(
            novice="The first sign is a film that won't open, weeks later. So a company that uses this needs three things besides the rule: a name on the contract, a real backup of the "
                   "films, and somebody who opens an old one now and then to see whether it works.",
            standard="The loss is noticed at the first failed opening. The price of the free room is therefore a named owner for the account, a backup that holds the content, and a regular "
                     "test. For small files even the free room isn't worth it.",
            expert="Mitigate: account ownership, combo or deep NDMP copies, periodic read tests."), whole=True, ms=28_000),
    ],
)
