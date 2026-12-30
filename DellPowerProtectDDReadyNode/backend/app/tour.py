"""The Ready Node's tour: up to the evening the second box stores what the first already has."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-second-box-knows-nothing"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk around a box for backups, to find out what happens when a company needs two of them.",
            standard="Seven stops around a backup box that comes in one size, up to the evening its twin arrives.", expert="Ready Node: scale-out against dedupe scope."),
    beats=[
        beat("sold-full", "A server that arrives full", "An ordinary server, sold full", ["box-1", "bays-1"], dict(
            novice="At the top left is an ordinary server with backup software on it. The small strip shows the 24 places for drives at its front. Every one of them is "
                   "filled when the box arrives.",
            standard="The Ready Node is a 2U server with 24 flash drives: twenty for data in blue, four for speed in green. It is sold in this one size, 220 TB.",
            expert="R760, 24 of 24 bays used, 220 TBu."), ms=20_000),
        beat("kept-once", "It keeps each block once", "Each block is kept once", ["index-1", "store-1"], dict(
            novice="Backups are full of repeats. Before the box stores a block, it looks in its own list. If the block is there already, it writes a small note and saves the "
                   "space. The list is what makes the box worth its price.",
            standard="Every block is looked up in the box's index, and only unknown ones are stored. The index covers this one box.",
            expert="Inline dedupe, index scoped to the system.")),
        beat("no-empty-bay", "Nowhere to put another drive", "50 TB are due, and no bay is empty", ["store-1", "bays-1", "jobs-b"], dict(
            novice="Some years later 20 terabytes are free and 50 new ones are on their way. There is no place for another drive, and no shelf to hang on. The company can only "
                   "buy a second box.",
            standard="20 TB are free and 50 TB are due. No bay is empty and Dell offers no shelf for this model, so the next step up is another 220 TB box.",
            expert="50 due against 20 free. No bays, no shelves."), whole=True),
        beat("empty-list", "The second box arrives", "A second box goes in the rack", ["box-2", "index-2"], dict(
            novice="The new box stands below the first. It has plenty of room. Look at its list of known blocks: it says nothing. There is no cable or program that lets it "
                   "read the list above.",
            standard="Space doubles to 440 TB. The new index is empty, and neither box can search the other's.", expert="440 TBu, two domains, node 2 cold."),
             whole=True, ms=26_000,
             question=question(L, dict(novice="Tonight half of the backup jobs go to the new box. Many of their blocks are already in the old one. What happens to those blocks?",
                                       standard="Half the jobs move to the new box. What happens to blocks that box 1 already holds?", expert="Segments common to both groups?"),
                               [(dict(novice="The old box lends them to the new one, so nothing is stored again", standard="Box 1 lends them to box 2",
                                      expert="Referenced across nodes"), False),
                                (dict(novice="The new box stores its own copy of each of them", standard="Box 2 stores its own copy", expert="Stored again on node 2"), True),
                                (dict(novice="The new box refuses them, because they exist already", standard="Box 2 refuses them", expert="Rejected as duplicates"), False)],
                               dict(novice="The new box can only look in its own list, and they are not on it.",
                                    standard="Each box checks its own index only. To box 2 these blocks are new.", expert="Index scope is the node."))),
        beat(SIGNATURE_STEP_ID, "It knows nothing, so it stores it again", "Half the jobs move over", ["store-2", "index-2", "store-1"], dict(
            novice="The orange squares are blocks that the box above already has. The same Windows, the same programs, the same shared folders. The new box had never seen them, "
                   "so it did what it always does with something new and stored them. That is 40 terabytes, bought twice, and no machine will report it.",
            standard="The orange squares are 40 TB that box 1 holds as well. Box 2 looked them up in its own index, did not find them and stored them. Both boxes work exactly "
                     "as designed, and neither will report it.",
            expert="40 TB duplicated across domains. Neither node can see it."), whole=True, ms=34_000),
        beat("like-with-like", "What it takes to undo it", "Sort the jobs, like with like", ["jobs-a", "jobs-b", "store-2"], dict(
            novice="The cure is dull and free. Put machines that resemble each other on the same box. After the old copies have expired, 10 of the 40 terabytes are left. "
                   "Someone has to sit down and do that, and do it again when new machines come.",
            standard="Keeping similar machines on the same box brings the overlap from 40 to 10 TB. It is free, and it is a job for a person that does not end.",
            expert="Group by data type: 40 to 10 TB. Ongoing admin work."), whole=True),
        beat("one-that-grows", "The other way round", "The same blocks in one that grows", ["grower"], dict(
            novice="On the right is a different machine that begins small and takes extra shelves. All blocks are in one place and nothing is stored twice. It uses slower "
                   "drives, and at 250 terabytes it is almost full as well. If your backups grow every year, look at the machines that grow before you buy this "
                   "one.",
            standard="One DD6410 holds the same 250 TB with nothing twice, on hard drives, with 6 TB to spare. The Ready Node suits a site whose size is settled. "
                     "Try your own growth under the map.",
            expert="DD6410 at 256 TBu: zero overlap, HDD, 6 TB left."), whole=True, ms=26_000),
    ],
)
