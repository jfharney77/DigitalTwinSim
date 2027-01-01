"""SmartLock compliance mode's tour: the thief who finds no master key, and the owner who would like one."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-key-is-in-the-ditch"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A walk round a file store that throws away its own master key, and a visit from two people who would like to have it.",
            standard="Eight stops from the first day to the fourth year of a cluster without root.", expert="Compliance mode, from setup to regret."),
    beats=[
        beat("the-master-key", "One key for every door", "One account that may do everything", ["root", "archive", "ordinary", "clock"], dict(
            novice="On the right is a store for files. In the middle are its doors, and next to them a key called root. Nearly every computer has one. It opens every door and can even turn the clock.",
            standard="A file store on the right, its folders in the middle, and root, the account that can do everything. A lock is only as good as the person who holds root.", expert="Root defeats any software lock."), ms=22_000),
        beat("asked-once", "Asked once", "A question on the first day", ["owner", "license", "mode"], dict(
            novice="While the store is being set up, it asks whether it should be strict. There are laws that want this. The question comes once, before the first file, and never again.",
            standard="The strict mode is chosen during the first setup, with the license in place. It is meant for companies whose law asks for it.", expert="Initial configuration only."), whole=True, ms=20_000),
        beat("root-is-gone", "The hook is empty", "The strict mode is chosen", ["root", "compadmin", "clock"], dict(
            novice="Root is switched off for good. The new administrator's account has a list of things it may do. And nobody can set the clock of the lock.",
            standard="Root can no longer sign in. compadmin replaces it, with a fixed list of rights, and the lock's clock can't be set.", expert="Root off, compadmin on, clock fixed."), whole=True, ms=20_000),
        beat("records-locked", "Twelve yellow squares", "Records in, and locked for six years", ["store", "archive", "ordinary"], dict(
            novice="The yellow squares are records, locked for six years. The blue ones are everyday files. A year later a thief gets hold of the administrator's password.",
            standard="120 TB of records, locked for six years, and 60 TB of ordinary files. In the second year the administrator's password is stolen.", expert="120 TB WORM, 60 TB regular. Then compadmin leaks."),
             whole=True, ms=24_000,
             question=question(L, dict(novice="The thief has the best password there is and wants everything gone. What happens to the 120 terabytes of locked records?",
                                       standard="A thief has compadmin's password. What becomes of the 120 TB of locked records?", expert="compadmin compromised: fate of the 120 TB?"),
                               [(dict(novice="They are deleted, because an administrator may do that", standard="They are deleted", expert="Deleted"), False),
                                (dict(novice="They are deleted once the thief has set the clock forward six years", standard="They go once the clock is set forward", expert="Expired via clock change"), False),
                                (dict(novice="They stay where they are", standard="They stay", expert="Intact"), True)],
                               dict(novice="Only the master key could take the lock apart, and it no longer exists. The clock can't be set by anyone.",
                                    standard="compadmin's list doesn't include it, root is gone, and the clock can't be set.", expert="No path via sudo list, root or clock."))),
        beat(SIGNATURE_STEP_ID, "The key is in the ditch", "A thief has the administrator's password", ["thief", "compadmin", "archive", "root"], dict(
            novice="The thief deletes the blue squares and can't touch the yellow ones. Look at the hook where root used to hang. The thief isn't short of skill. What they need lies at the bottom of a ditch, where "
                   "the owner threw it on the first day. A key that nobody has can't be stolen.",
            standard="60 TB of ordinary files are gone, and the 120 TB of records haven't moved. The only account that could undo a lock was given up on the first day. What nobody has, nobody can steal.",
            expert="Regular data lost, WORM intact. There is no superuser credential to compromise."), whole=True, ms=36_000),
        beat("tool-refused", "A friendly tool is refused", "A helpful tool is turned away", ["tool", "root", "backup"], dict(
            novice="Now the price, in small coin first. A useful program needs root and is turned away. The everyday files had to come back from a copy elsewhere, because the lock never covered them.",
            standard="A maintenance tool that needs root fails. The ordinary files return from a backup, since the lock doesn't cover them.", expert="Root-only tools fail; regular data needs backup."), whole=True, ms=20_000),
        beat("the-owner-outside", "The owner outside", "The owner wants the key back", ["owner", "license", "mode", "root"], dict(
            novice="A year later the owner doesn't need the strict mode any more and asks for the key. Taking the license away does nothing. Dell can't switch it back. The owner is treated just as the thief was.",
            standard="The owner wants an ordinary cluster again. Removing the license doesn't bring root back, and the mode can't be changed.", expert="No revert, license or not."), whole=True, ms=24_000),
        beat("two-clusters", "The way out", "A second cluster, and the first one stays", ["second-cluster", "store"], dict(
            novice="The way out is a second store. The first has to run until its records are old enough. So choose this mode if a law tells you to, and try it out on a test machine first. Dell gives the same advice.",
            standard="A second cluster takes the ordinary files, and the first runs on until its records expire. Dell advises the strict mode only where a law asks for it, after a trial on a test cluster.",
            expert="New cluster plus the old one to end of retention. Choose only under legal obligation."), whole=True, ms=26_000),
    ],
)
