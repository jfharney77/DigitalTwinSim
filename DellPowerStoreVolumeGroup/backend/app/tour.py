"""The tour: from five sharp pictures that don't fit to one shutter, and its price."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import NAMES, simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-shutter-for-five"
_PICTURES = [f"picture-{n}" for n in NAMES]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through the copy of a database, to find out why five good pictures can make a bad one.",
            standard="Seven stops: a database on five volumes, copied one by one and then in a single instant, and what that costs on the way back.", expert="Write-order consistent group snapshots, and restore granularity."),
    beats=[
        beat("five-volumes", "One database, five volumes", "A database on five volumes", ["group", *NAMES], dict(
            novice="At the top is one database. It has spread its things over five volumes, which are like five disks. On the first is its journal, and on the others are the data.",
            standard="At the top are the five volumes of one database: the journal first, and four with data.", expert="One log volume, four data volumes."), ms=18_000),
        beat("journal-first", "The journal is always ahead", "First the journal, then the data", list(NAMES), dict(
            novice="Before anything is changed, the journal is told. So if the power fails, the database reads its journal and puts everything in order. It relies on one thing: the journal knows of every booking at least as early as the data.",
            standard="Each booking is written in the journal before it reaches the data. After a crash the database repairs itself from the journal. It relies on the journal never being behind.", expert="Write-ahead logging; recovery assumes log ahead of data."), ms=22_000),
        beat("no-copy-yet", "A thousand bookings", "Five seconds of work, and no copy yet", ["bookings", "group"], dict(
            novice="In five seconds a thousand bookings have been made. Each square on the right is ten of them, and they are grey, because there is no copy. Somebody should make one.",
            standard="A thousand bookings in five seconds, one cell for ten of them. They are grey, since no copy exists.", expert="1,000 transactions, nothing protected."), whole=True, ms=18_000),
        beat("five-good-pictures", "Five pictures, not one error", "Five seconds of work, and no copy yet", ["shutter", "copy"], dict(
            novice="A script does it every night. It takes a picture of the first volume, then of the second, and so on. It is done in about a second. Each time the array reports that the picture is fine.",
            standard="A nightly script takes a snapshot of one volume after the other and is through in about a second. Each ends without an error.", expert="Nightly per-volume snapshots, sequential, all successful."), whole=True, ms=22_000,
             question=question(L, dict(novice="Five volumes of one database were photographed one after the other, and every picture is perfect. Is the copy good?",
                                       standard="Five volumes of a database were copied one after the other, each without an error. Is the copy good?", expert="Sequential per-volume snapshots, all successful. Usable?"),
                               [(dict(novice="Yes, because all five are perfect", standard="Yes, five times over", expert="Yes, all five completed"), False),
                                (dict(novice="Perhaps not, because each of them shows a different moment", standard="Perhaps not, because they show different moments", expert="Not reliably, there is skew between them"), True),
                                (dict(novice="Only if it was done at night, when little happens", standard="Only if it was done at night", expert="Only at low load"), False)],
                               dict(novice="The pictures are fine, and they don't belong together. Even at night one single booking in that second is enough to spoil it.",
                                    standard="Each picture shows its own moment. A single booking between the first and the last is enough, at night too.", expert="Any write between first and last snapshot breaks log-before-data."))),
        beat(SIGNATURE_STEP_ID, "One shutter for all five", "One shutter for all five", ["shutter", "copy", "bookings", *_PICTURES], dict(
            novice="Here the five volumes are a group. The shutter goes once, and all five pictures show second 5.00. Ten bookings were under way, and the journal knows which ones, so they are undone. All the others are whole, in green. "
                   "Taken one by one, 200 of them would have been there by half.",
            standard="In a volume group the shutter goes once. All five pictures show the same second. 990 bookings are whole, the 10 under way are undone from the journal, and none is half. One by one, with a second between first and last, "
                     "it would have been 200.",
            expert="Group snapshot at one point in time: 990 committed, 10 rolled back, 0 torn, against 200 torn at 1 s skew."), whole=True, ms=36_000),
        beat("all-go-back", "All five go back", "One is damaged, and all five go back", ["data-3", *[n for n in NAMES if n != "data-3"], "copy"], dict(
            novice="One volume is damaged, in orange. The other four are in order. But the picture belongs to all five, so all five go back, and a day of good bookings is lost with them. That is what the one shutter costs.",
            standard="One volume is damaged, and four are fine. The snapshot goes back only as a whole, so the four lose everything since then as well. That is the price of the one shutter.", expert="One bad member, five restored. RPO hits all."), whole=True, ms=26_000),
        beat("a-sixth-one", "When the group has grown", "A sixth volume has joined since", ["sixth", "copy", "clone"], dict(
            novice="And if a sixth volume has been added since, the old picture can't be put back at all until that one leaves the group. Or one makes a separate copy at the bottom and works with that. So whenever the group changes, take a new "
                   "picture at once.",
            standard="If the group has gained a volume since, the old snapshot can't be put back in place. Take the new one out first, or open a separate copy. After every change of the group, take a fresh snapshot.",
            expert="Membership mismatch: remove the member or clone. Snapshot after every membership change."), whole=True, ms=24_000),
    ],
)
