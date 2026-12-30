"""System Erase's tour: ten full disks, a key thrown away, and no way back."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-letters-stay-and-the-key-goes"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past ten full disks that have to be empty before a server is sold.",
            standard="Seven stops at a server that is leaving the building, and at the ten disks that may not leave with it readable.", expert="Cryptographic erase against overwrite on a mixed server."),
    beats=[
        beat("ten-full-disks", "Ten full disks", "A server that is going to be sold", ["disk-1", "disk-5", "disk-10", "reader"], dict(
            novice="These are the ten disks of a server that has been sold. Yellow means that the data on them can be read. Before the truck comes, that has to change.",
            standard="Ten disks of 10 TB, all full, in a server that is about to leave.", expert="10 × 10 TB, all readable."), ms=18_000),
        beat("a-key-inside", "Nine of them have a key", "Nine disks have a key inside", ["key-1", "key-2", "key-3", "disk-1", "disk-2", "disk-3"], dict(
            novice="Nine disks scramble everything they store, each with a key of its own. In the drawing the key sits above the disk. In truth it is inside and never comes out. Without it, what lies on the disk "
                   "makes no sense.",
            standard="Nine disks encrypt whatever they store, each with its own key. The key is drawn above the disk and is really inside it.", expert="Per-drive media key, never exported.")),
        beat("the-order", "The order, and many warnings", "Somebody chooses \"retire\"", ["menu", "disk-1", "disk-10"], dict(
            novice="Somebody opens the server's menu and says: get rid of it all. The menu warns several times, and they confirm. The server restarts. In a few seconds the nine disks with a key will report that "
                   "they are done.",
            standard="The order is given in the server's own menu, after several warnings. The nine disks with a key are going to report within seconds that they are done.",
            expert="Repurpose or Retire confirmed, reboot pending."), whole=True, ms=26_000,
             question=question(L, dict(novice="A disk says after a few seconds that it is erased. What is on it now?",
                                       standard="After the quick erase, what is on a disk with a key?", expert="State of the media after a crypto erase?"),
                               [(dict(novice="Only zeros, because it was wiped very quickly", standard="Only zeros", expert="Zeros"), False),
                                (dict(novice="All of the old data, and nobody can read it any more", standard="The old data, unreadable for good", expert="Ciphertext without its key"), True),
                                (dict(novice="Nothing, because the disk was taken out of use", standard="Nothing at all", expert="Nothing; drive retired"), False)],
                               dict(novice="No disk can write ten terabytes in seconds. The data stays, and the key that made sense of it is gone. Some disks answer with zeros afterwards, but that is only what they say.",
                                    standard="Ten terabytes can't be written in seconds. The data stays and the key goes. Some disks then show zeros until something new is written.",
                                    expert="Only the key changes. Reads may return zeros or noise until rewritten."))),
        beat(SIGNATURE_STEP_ID, "The data stays and the key goes", "Nine disks forget their keys", ["key-1", "key-9", "disk-1", "disk-9"], dict(
            novice="Look at the nine disks. They have turned blue and are as full as before. Not one of them was emptied. Each threw away its key and made a new one, and with the new one the old data is only noise. "
                   "The lines to the top are gone. Ninety terabytes became unreadable in less time than it takes to read this out, and it would have been no slower with nine hundred.",
            standard="All nine disks are as full as before, and nothing on them can be read. Each has replaced its key, and the old data fits no key that exists. It took seconds, whatever the size of the disk. "
                     "Only the tenth disk still has a line to the top.",
            expert="90 TB of ciphertext with no key: purged in seconds, independent of capacity."), whole=True, ms=36_000),
        beat("no-five-minutes", "What a shout would save", "Five minutes later, somebody shouts stop", ["disk-9", "disk-10", "clock"], dict(
            novice="What if it was the wrong server? Pull the plug after five minutes and the old disk has lost only its first corner, in orange. The nine quick ones were gone long before anyone got up from a chair.",
            standard="After five minutes the old disk still has 9.94 of its 10 TB. The nine have nothing left. A quick erase has no five minutes in which to change your mind.",
            expert="Abort at 5 min saves 99.4% of the overwrite drive and none of the rest."), whole=True, ms=24_000),
        beat("the-slow-one", "The old disk keeps everyone waiting", "The old disk is done at last", ["disk-10", "clock"], dict(
            novice="The old disk needs nearly fourteen hours. One such disk among ten, and the truck comes a day later.",
            standard="Without a key 10 TB take 13.9 hours. One old disk sets the time for the whole server.", expert="13.9 h: the legacy drive sets the schedule."), whole=True, ms=20_000),
        beat("no-way-back", "A file from last week", "A file from last week", ["reader", "disk-1", "disk-9"], dict(
            novice="The next morning somebody asks for a file. It is still there, on one of the blue disks, and nobody will ever read it. So look for a copy before you give the order. On the first page you can try "
                   "how late is too late.",
            standard="The file still lies on the disks and can't be read by anyone, Dell included. Only a backup helps, so test it before the order. Try other disks and other moments on the first page.",
            expert="No recovery. Test the restore first."), ms=24_000),
    ],
)
