"""The tour: from two lists of people to the wall that keeps them apart, and what the wall costs."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-number-two-people"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through one storage system that two firms have to share, and past a truck driver who can suddenly read the accounts.",
            standard="Seven stops through a shared PowerScale cluster: an open tree, a stranger in it, and a wall.", expert="Two tenants, colliding identities, access zones."),
    beats=[
        beat("one-tree", "One tree for everybody", "One tree of folders", ["first-folders", "second-folders"], dict(
            novice="This is a storage system for files, drawn as blocks. On the right are the folders. All of them belong to one tree, however many machines stand behind it.",
            standard="A PowerScale cluster, with people on the left and files on the right. All folders belong to one tree.",
            expert="One namespace."), whole=True, ms=20_000),
        beat("two-lists", "Two firms", "Two lists of employees", ["first-firm", "second-firm"], dict(
            novice="On the left are the people of two firms, one square for ten. Until last week the two had nothing to do with each other. Each has its own list of employees.",
            standard="Two firms of 600 and 400 people, each with a list of its own. One square stands for ten people.",
            expert="Two tenants, two directories."), whole=True),
        beat("first-only", "The first firm at work", "Only the first firm is in", ["first-firm", "first-door", "first-folders"], dict(
            novice="The first firm comes in by its door. The list there says who somebody is, and each person reaches their own files.",
            standard="The first firm uses its door and its list, and each person reaches their own files.",
            expert="Zone one in normal operation."), whole=True, ms=20_000),
        beat("same-door", "The second firm uses the same door", "The second firm comes in by the same door", ["second-firm", "first-door", "first-folders", "second-folders"], dict(
            novice="To save time the second firm is sent through the same door. And now a truck driver of the second firm opens the accounts of the first. 100 people in all can open files that belong to "
                   "a stranger. There was no alarm.",
            standard="The second firm is let in through the same zone, and a truck driver can open the first firm's accounts. 100 of the 1,000 people can read a stranger's files, and nothing was "
                     "reported.",
            expert="Second tenant in the same zone: 100 users with cross-access, no alert."), whole=True, ms=28_000,
             question=question(L, dict(novice="The driver has done nothing special and simply opened a folder. What went wrong?", standard="What went wrong?", expert="Root cause?"),
                               [(dict(novice="Somebody has stolen a password from the bookkeeper", standard="A password was stolen", expert="Stolen login"), False),
                                (dict(novice="The disk writes down a number for the owner, and both people have the same one", standard="The disk stores a number, and both people have the same one",
                                      expert="Colliding UIDs on disk"), True),
                                (dict(novice="A folder was moved to the wrong place by mistake", standard="A folder was moved", expert="Misplaced folder"), False)],
                               dict(novice="Beside the file stands 1001 and no name. In one list that is the bookkeeper and in the other the driver, so the storage takes them for one person.",
                                    standard="The file carries 1001 and no name. Both lists have a 1001, so the storage takes two people for one.",
                                    expert="Same UID in both directories, one tree."))),
        beat(SIGNATURE_STEP_ID, "One number, two people", "Each firm gets a zone of its own", ["first-door", "second-door", "zone-wall", "on-the-disk"], dict(
            novice="Now each firm has a zone: its own door, its own list and its own part of the tree. Look at the two doors. At the upper one 1001 is the bookkeeper, at the lower one the truck driver. "
                   "The disk still writes only 1001. But whoever comes in below is looked up below and sees only the folders below. The number is still used twice, and it can't do any harm.",
            standard="Two doors, two lists, two parts of one tree. The disk writes 1001 on both sides as before. Each door asks only its own list and leads only to its own folders, so the two people never "
                     "meet over one file.",
            expert="Disjoint base paths and per-zone providers: the UIDs still collide, and never on the same tree."), whole=True, ms=36_000),
        beat("across-the-wall", "A folder across the wall", "One folder is laid across the wall", ["zone-wall", "shared-folder"], dict(
            novice="Then both want the same drawings, and somebody lays one folder across the wall. In this folder the two lists meet again, and so does the old trouble.",
            standard="A folder that belongs to both zones brings the two lists together again. Up to 100 people are back at risk inside it.",
            expert="Overlap with different providers: exposure returns within it."), whole=True),
        beat("the-price", "What the wall costs", "Each side gets its own copy", ["shared-folder", "zone-wall"], dict(
            novice="So each side gets its own copy, and nobody sees a stranger's files. The price is 10 terabytes more, and somebody has to keep the copies alike. A firm with a single list of people "
                   "doesn't need this wall at all.",
            standard="A copy for each side is safe and costs 10 TB more, and the work of keeping the copies alike. With one list of people there is nothing to keep apart, and no second zone is needed.",
            expert="Duplicate the data, or unify the directories. A single directory needs no second zone."), whole=True, ms=26_000),
    ],
)
