"""The tour: to a hundred terabytes of which three exist, and the old state that stays."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "a-whole-library-and-three-sheets"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a folder that ten people use at once, each as if it were theirs alone.",
            standard="Seven stops: ten real copies, ten folders that borrow, and the old state that nobody may throw away.", expert="Writable snapshots: consumption, and the locked backing snapshot."),
    beats=[
        beat("one-folder", "One folder that everybody wants", "One folder, ten testers", ["original"], dict(
            novice="At the top left is a folder with ten terabytes, and people work in it every day. Ten others would like to have the same data to play with, and to break something if need be.",
            standard="At the top left is a folder of 10 TB in daily use. Ten testers each want the same data, and each wants to write in them.", expert="10 TB source, ten writable copies wanted."), ms=18_000),
        beat("the-honest-way", "Ten times the same", "Ten real copies", ["seen", "disks"], dict(
            novice="One can copy it ten times. Each square in the middle is a terabyte, and they are all orange, because all of it is stored once more. Look at the stack on the right: 110 terabytes.",
            standard="Ten full copies. The testers see 100 TB, and all of it is stored again. The stack on the right is at 110 TB.", expert="Full copies: 110 TB physical."), whole=True, ms=20_000),
        beat("empty-folders", "Ten folders with nothing in them", "Ten folders that are empty", ["frozen", "seen", "keys"], dict(
            novice="Or one freezes the folder for a moment and gives each tester a folder that only looks full. What they read comes from the frozen state, in blue. Nothing was copied. For that, each of the ten has put a key in the lock of the "
                   "frozen state.",
            standard="Or everyone gets a writable snapshot. All files are read from one frozen state, in blue, and nothing is copied. The frozen state is locked now, with one key for each tester.",
            expert="Ten writable snapshots on one backing snapshot, which is now locked."), whole=True, ms=24_000),
        beat("they-start-writing", "And now they all write", "Ten folders that are empty", ["seen", "own"], dict(
            novice="On Monday the ten start to work. They open files, change a line here and a number there, and save. By Friday each of them has changed about three hundredths of what they see.",
            standard="From Monday to Friday the ten open files, change them and save. By the end each has changed about 3% of their 10 TB.", expert="One week, 3% divergence per clone."), whole=True, ms=22_000,
             question=question(L, dict(novice="Ten people have worked for a week, each with ten terabytes, and each has changed 3% of them. How much is on the disks now, with the original?",
                                       standard="Ten testers see 10 TB each, and each has changed 3%. How much is on the disks, the original included?", expert="Ten clones of 10 TB at 3% divergence. Physical TB?"),
                               [(dict(novice="110 terabytes, because a changed file has to be a real one", standard="110 TB, since whoever writes needs a copy", expert="110, writes force full copies"), False),
                                (dict(novice="13 terabytes, the original and the changed pieces", standard="13 TB", expert="13, head plus changed blocks"), True),
                                (dict(novice="10 terabytes, because they all share the same", standard="10 TB, as on Monday", expert="10, everything is shared"), False)],
                               dict(novice="Only the changed pieces are stored: three hundredths of a hundred terabytes are three. With the ten of the original that is 13.",
                                    standard="3% of 100 TB are 3 TB of changed blocks, and the original has 10.", expert="0.03 x 100 + 10."))),
        beat(SIGNATURE_STEP_ID, "A whole library, and three sheets of paper", "Each has changed 3%", ["seen", "own", "frozen", "disks"], dict(
            novice="Three squares are green. That is all that the ten have written, and all that had to be stored for them. Each has a whole library in front of them with their own notes in it, and none sees the notes of the others. "
                   "Together they see 100 terabytes, and the stack on the right is at 13.",
            standard="Three cells of a hundred are green: the changed blocks of all ten. Everything else is read from the frozen state. Each sees a full folder with their own changes in it, and nobody sees another's. 100 TB in use, 13 TB on "
                     "the disks.",
            expert="100 TB logical, 3 TB redirected writes, 13 TB physical."), whole=True, ms=34_000),
        beat("the-old-state-stays", "The old state has to stay", "Weeks later, and nobody has tidied up", ["frozen", "keys", "disks"], dict(
            novice="Five weeks later everybody has forgotten the ten folders. But the keys are still in the lock. Meanwhile the real folder has become a different one, and the frozen state is a full second copy, in orange. Ten terabytes more, "
                   "and nobody has written anything.",
            standard="Five weeks later the folders are still there, and so are the keys. The original has been rewritten, so the frozen state now takes its full 10 TB. The disks are at 23 TB, though nobody has written more. One forgotten "
                     "folder is enough.",
            expert="Diverged head: 10 TB held by the lock. One leftover clone is enough."), whole=True, ms=28_000),
        beat("no-refresh", "No button for today", "All thrown away and made anew", ["original", "frozen", "keys"], dict(
            novice="And whoever wants the data of today won't find a button for it. The folder has to be thrown away, with everything written in it, and a new one made. It is quick, but somebody has to do it ten times. So agree on a date before "
                   "the first tester starts.",
            standard="There is no way to bring such a folder up to date. It is deleted, with all that was written in it, and a new one is made from today's state. Each is deleted by hand. Set the date before you hand out the first.",
            expert="No refresh: delete, drop the backing snapshot, recreate. Plan the expiry up front."), whole=True, ms=24_000),
    ],
)
