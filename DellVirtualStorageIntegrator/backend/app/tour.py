"""The plug-in's tour: up to the evening when two screens disagree and both are right, and on to what neither knows."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "two-books-one-shelf"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along a shelf that two people look at through two different windows. They will soon disagree about how much room is on it.",
            standard="Seven stops with a VMware plug-in, from a deletion on Friday to the one deletion it never hears of.", expert="VSI: dead space, unmap and what stays blind."),
    beats=[
        beat("one-shelf", "One shelf", "One shelf of twenty places", ["array-book", "vmware-book"], dict(
            novice="There is one shelf here, with twenty places, and it is drawn twice. The upper drawing is how VMware sees it. VMware is the program that runs this company's virtual computers. The lower drawing is how the storage machine sees it.",
            standard="A storage array with 20 TB, drawn twice: above as VMware records it, below as the array does. The virtual machines on it fill twelve places.",
            expert="One thin pool, two allocation records: VMFS above, array below."), ms=20_000),
        beat("two-people", "Two people", "Two people, two screens", ["vmware-person", "array-person", "plug-in"], dict(
            novice="On the right are two people, one for each window. Between them, in the middle, is the product: an add-on that Dell puts into VMware's screen, so that the upper person can do some of the lower person's work.",
            standard="The VMware administrator sees the upper record and the storage administrator the lower one. The plug-in belongs to the upper screen and can act on the array below.",
            expert="vSphere admin above, storage admin below, VSI bridging."), whole=True, ms=20_000),
        beat("they-agree", "Eight and eight", "An ordinary Friday", ["vmware-book", "array-book", "old-machines"], dict(
            novice="It is Friday afternoon, and both windows show eight green places. In an hour some old virtual computers will be deleted. They fill four places. When that is done, VMware will show twelve free and the storage machine will still show eight.",
            standard="Friday, 16:00: 8 TB free on both sides. In an hour 4 TB of old machines are deleted. VMware will then show 12 TB free, and the array will still show 8.",
            expert="In sync at 8. After the delete: 12 above, 8 below."), whole=True, ms=24_000,
             question=question(L, dict(novice="VMware says that twelve terabytes are free. The storage machine says eight. Which one is broken?", standard="VMware shows 12 TB free and the array shows 8. Which one is wrong?", expert="VMFS 12 free, pool 8 free: which is wrong?"),
                               [(dict(novice="VMware, because it counts space that it doesn't have yet", standard="VMware is", expert="VMFS"), False),
                                (dict(novice="The storage machine, because it has lost count", standard="The array is", expert="The array"), False),
                                (dict(novice="Neither. They are two lists, and only one has been brought up to date", standard="Neither is", expert="Neither: no unmap yet"), True)],
                               dict(novice="Deleting is a note in VMware's list. The storage machine will count the space as free when somebody tells it.",
                                    standard="VMware struck out an entry in its own record. The array has not been told, so for it nothing has changed.", expert="Delete is metadata in VMFS. The array needs an unmap."))),
        beat(SIGNATURE_STEP_ID, "Two books, one shelf", "Four terabytes are deleted", ["vmware-book", "array-book", "old-machines"], dict(
            novice="Compare the two drawings. In the upper one the four places are green. In the lower one they are orange: nobody needs them, and they are still kept. To the storage machine a place is taken from the day something was written there. It can't guess that the "
                   "writing has become worthless. Somebody has to read it the list.",
            standard="The same four places are green above and orange below. VMware has deleted entries in its record. The array sees places that were once written on, and nothing tells it that they no longer matter. Until somebody does, 4 TB are free on one screen and "
                     "missing on the other.",
            expert="4 TB free in VMFS, allocated in the pool. Dead space until an unmap arrives."), whole=True, ms=34_000),
        beat("slow-voice", "VMware's own quiet voice", "A day later, left alone", ["slow-reader", "vmware-book", "array-book"], dict(
            novice="VMware does pass the news on by itself, along the blue line. It speaks quietly so that nobody is disturbed. After a whole day it is a little more than half through. If nobody is waiting for the space, that is good enough.",
            standard="VMware's own background job, in blue, reports 25 MB a second. After a day 2.16 of the 4 TB are back. It takes 44 hours in all, and for many companies that is soon enough.",
            expert="Low-priority unmap: 2.16 TB in 24 h, 44 h in all."), whole=True, ms=24_000),
        beat("run-now", "Run now", "The same Friday, with the plug-in", ["plug-in", "schedule", "array-book"], dict(
            novice="Here is the same Friday with the plug-in, along the yellow line. One press, and in the evening both windows show twelve. The storage machine has to work hard for it, so do one volume at a time.",
            standard="With the plug-in the person at VMware starts it by hand, or for every Sunday. Both records agree the same evening. The array is busy meanwhile, so tasks should not overlap.", expert="Reclaim task, now or scheduled. Do not overlap tasks."), whole=True),
        beat("third-book", "The third book", "Monday: Windows deletes something", ["windows-book", "vmware-book", "plug-in"], dict(
            novice="At the top left is a third list, and it belongs to Windows inside one of the virtual computers. Something was deleted there, and the dead grey line shows that VMware never heard of it. The plug-in passes on what VMware knows, and here VMware knows nothing. "
                   "Making such disks thin, so that they take space only as they fill, avoids it.",
            standard="A deletion inside Windows, on a thick virtual disk, stays in Windows's record. VMware counts the place as used, so the plug-in has nothing to pass on and one place stays orange. Thin virtual disks avoid this. Try other sizes under the map on the first page.",
            expert="Thick VMDK, in-guest delete: invisible to VMFS, VSI and the array. Use thin."), whole=True, ms=28_000),
    ],
)
