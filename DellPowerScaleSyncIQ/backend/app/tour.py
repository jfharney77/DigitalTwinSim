"""SyncIQ's tour: up to the run that copies the mistake, and what the mirror is good for all the same."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "it-copies-the-deleting-too"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk with 10,000 files, two towns, and one mistake.", standard="Seven stops with a mirrored folder, up to the run that carries a mistake over.",
            expert="SyncIQ: delete propagation, failover, target snapshots."),
    beats=[
        beat("files-at-home", "A folder full of files", "A folder full of files", ["home", "people"], dict(
            novice="On the left are a company's files. Each square is a hundred of them. Everybody in the company works with them all day.",
            standard="The folder at home, with 10,000 files, a hundred to a square, and the people who work with it.", expert="Source: 10,000 files, 100 to a cell."), ms=18_000),
        beat("second-town", "A second machine in another town", "A second machine in another town", ["synciq", "far", "slip-new", "slip-gone"], dict(
            novice="On the right is a second machine in another town, in case the first building burns down. Between them sits SyncIQ. It makes a list of what is new, changed or gone, and "
                   "carries it over.",
            standard="A second cluster in another town, and SyncIQ between the two. Each run makes a list of what is new, changed and gone since the last one.",
            expert="DR target. Each job ships creates, changes, deletes."), whole=True),
        beat("both-equal", "Everything twice", "The first run", ["home", "far", "clock"], dict(
            novice="Nine o'clock, the first run. All files are now in both towns. The next run is at ten.",
            standard="After the first run at nine, every file is in both towns. The clock says ten for the next one.", expert="Full sync at 09:00. Next job 10:00."), whole=True, ms=18_000),
        beat("the-slip", "A mistake at ten past nine", "Somebody deletes the wrong folder", ["home", "far", "people"], dict(
            novice="At ten past nine somebody deletes 400 files that were still needed. See the hole on the left. The blue squares on the right are the same files, still there. Nobody has "
                   "noticed yet.",
            standard="At 9:10 somebody deletes 400 files by mistake. They are still in the far copy, in blue. Nobody has noticed.", expert="400 deletes at source, 09:10. Unnoticed."),
             whole=True, ms=26_000,
             question=question(L, dict(novice="Nobody notices before lunch. Where are the 400 files at eleven o'clock?", standard="The rule runs every hour. Where are the 400 files at 11:00?",
                                       expert="Hourly synchronize policy: where are they at 11:00?"),
                               [(dict(novice="In the other town, because that is what the second copy is for", standard="In the far copy", expert="On the target"), False),
                                (dict(novice="Nowhere, unless somebody keeps old snapshots or a backup", standard="Nowhere, unless snapshots or a backup are kept",
                                      expert="Nowhere without snapshots or backup"), True),
                                (dict(novice="In a bin on the far side, where deleted files wait for a while", standard="In a list of deleted files at the target", expert="In the target's delete log"), False)],
                               dict(novice="At ten o'clock SyncIQ made both sides equal again. It has no bin, and it notes down what it deleted only if somebody has switched that on.",
                                    standard="The run at 10:00 removed them at the target too. There is no bin there, and by default no list either.",
                                    expert="Deletes applied at 10:00; no recycle bin, not recorded by default."))),
        beat(SIGNATURE_STEP_ID, "It copies the deleting too", "The next run makes both sides equal", ["synciq", "slip-gone", "far", "nowhere"], dict(
            novice="Ten o'clock. SyncIQ looks at the left side, writes \"400 gone\" on its list, and removes 400 files on the right. Now look at the block at the bottom: they exist nowhere. "
                   "The program did just what it was told. It keeps two sides equal, and now they are equal again. A mirror doesn't remember who stood in front of it an hour ago.",
            standard="At ten the run finds 400 files gone and removes them over there as well. Both sides are equal, which was the order, and the files exist nowhere. Nothing has failed and "
                     "nothing raises an alarm. SyncIQ can't know that it was a mistake.",
            expert="10:00 job propagates 400 deletes. Policy satisfied, no error, no copy left."), whole=True, ms=36_000),
        beat("what-it-is-for", "What it is good for", "The first building loses its power", ["home", "far", "who-writes"], dict(
            novice="That night the first building loses its power. Now the second copy shows its worth: people go on working with 9,600 files in another town. Without SyncIQ they would have "
                   "none.",
            standard="In the night the home cluster is down. The far folder is opened, and work goes on with 9,600 files. For this the program is the right one.",
            expert="Failover: 9,600 of 9,600 surviving files online at the DR site."), whole=True),
        beat("a-mirror-with-a-memory", "A mirror with a memory", "The same morning, with old snapshots kept", ["pictures", "far", "slip-gone"], dict(
            novice="Here is the same morning again, with old pictures kept on the far side. The 400 files are gone from the folder and still in the picture from nine o'clock. It costs a "
                   "license and room. Under the map on the first page you can set the clock and the rule yourself.",
            standard="With older snapshots kept at the far side, the 400 files can be fetched from the one of 9:00. It costs a license and room. Try the clock and the rules under the map on the "
                     "first page.",
            expert="Target snapshot archiving restores the undo. Costs SnapshotIQ and churn space."), whole=True),
    ],
)
