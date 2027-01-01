"""The Retention Lock tour: it stops a thief, and then it stops its owner in the same way."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nobody-means-nobody"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk around a lock that has no key, to see whom it stops.",
            standard="Seven stops around Retention Lock: a thief, an honest mistake, and the limit that would have caught it.", expert="DD Retention Lock: compliance mode and its cost."),
    beats=[
        beat("a-store-of-backups", "A store of backups", "A store that holds only backups", ["store", "backup-program"], dict(
            novice="This machine keeps copies of a company's data. Every small square is one terabyte of room. The program on the right brings new copies every night.",
            standard="A Data Domain backup store, drawn as 100 squares of one terabyte. The backup program on the right writes to it every night.",
            expert="Data Domain, 100 TB in the example."), ms=18_000),
        beat("a-date-and-no-key", "A date and no key", "A lock with a date and no key", ["backup-lock", "test-lock", "clock", "second-clock"], dict(
            novice="The store can lock a file until a certain date. There is no key. The date can only be moved to a later day. Two clocks at the bottom watch each other, so that nobody gets "
                   "in by changing the time.",
            standard="A lock is a date that can only move later. A second clock keeps anyone from opening it by setting the time forward.",
            expert="Extend-only retention, guarded by the security clock."), whole=True, ms=22_000),
        beat("locked-for-a-year", "Locked for a year", "Locked for a year", ["store", "can-free"], dict(
            novice="Forty terabytes of backups are locked for a year and turn yellow. The bar at the bottom shows what could be deleted today. It has just fallen to nothing.",
            standard="40 TB of backups are locked for a year. What could be deleted today falls from 40 TB to nothing.", expert="40 TB locked. Deletable: 0."), whole=True, ms=18_000),
        beat("the-thief", "A thief tries the password", "A thief has the password", ["thief", "backup-lock", "store"], dict(
            novice="A thief signs in with a stolen password and orders everything deleted. Nothing happens to the yellow squares. This is what the lock was bought for. Now for a different day: "
                   "someone wants to keep test data for seven weeks, and by mistake locks it for seven years.",
            standard="A thief with a stolen password gets nowhere, and this is what the lock was bought for. Next comes an honest mistake: test data that should be locked for seven weeks are "
                     "locked for seven years.",
            expert="Stolen credentials get nothing. Next: a mis-set period."), whole=True, ms=28_000,
             question=question(L, dict(novice="Test data were locked in the strict way for seven years by mistake. Who can delete them tomorrow?",
                                       standard="Test data are locked in the strict way for seven years by mistake. Who can delete them tomorrow?", expert="Compliance lock set in error: who reverts it?"),
                               [(dict(novice="The rightful administrator, once they have proved who they are", standard="The rightful administrator", expert="The admin"), False),
                                (dict(novice="Dell's support, because they built the machine", standard="Dell's support", expert="Dell support"), False),
                                (dict(novice="Nobody, until the date on the lock has come", standard="Nobody, until the date has come", expert="Nobody"), True)],
                               dict(novice="The lock has no key, so there is nobody who could have one. It can't tell a mistake from a theft.",
                                    standard="A strict lock can't be taken off by anyone. It doesn't ask who wants to delete, or why.", expert="Compliance mode has no revert and no vendor override."))),
        beat(SIGNATURE_STEP_ID, "Nobody means nobody", "Seven years, and seven weeks were meant", ["administrator", "support", "test-lock", "store"], dict(
            novice="The honest administrator asks, and is refused in the same way as the thief. Dell's support is asked, and has no way in either. The lock doesn't know who is a thief and who is "
                   "only sorry. If it did, a clever thief would learn to sound sorry. So fifty orange squares will stay for seven years.",
            standard="The administrator is turned away as the thief was, and Dell's support can't help. A lock that made exceptions would be a lock with a key, and a key can be stolen. So "
                     "50 TB of test data stay for 365 weeks.",
            expert="Same refusal for the admin and for Dell support. Any override would be the attack path. 50 TB for 365 weeks."), whole=True, ms=38_000),
        beat("full-and-waiting", "What it costs", "The store is full", ["store", "can-free", "more-disks"], dict(
            novice="Five weeks later the store is full, and only two terabytes in it can be deleted. The owner can wait, buy more disks, or wipe the whole machine and lose every backup.",
            standard="Five weeks later the store is full with 98 TB locked. The owner can wait, add disks, or reinstall and lose everything.",
            expert="Full at 98 TB locked. Wait, expand or wipe."), whole=True, ms=22_000),
        beat("a-limit-beforehand", "The limit that would have caught it", "The next slip is refused", ["test-script", "longest-period"], dict(
            novice="Every folder can be given a longest period. With 90 days there, the same typing error is refused at once. Set it before you need it. If you can't live with a date that nobody can "
                   "change, take the milder lock.",
            standard="Each folder tree has a longest period. At 90 days the same slip is refused on the spot. It has to be set beforehand. Whoever needs a way back should take the mild "
                     "kind.",
            expert="Bound each MTree's max-retention-period. If you need a revert, use governance."), whole=True, ms=24_000),
    ],
)
