"""What there is to choose when a volume moves to a PowerStore."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("method", "How the servers are turned", "The moment at which the path changes.", "Depends on the servers' systems and on the old storage", ["servers"],
             option("with-helper", "With a helper program on each server", "No interruption.", "It has to be installed first, perhaps with a restart."),
             option("without-helper", "Without a helper", "Nothing to install.", "A short interruption: the volume is taken away from the server on one side and given to it on the other.")),
    category("source", "The old system", "Where the data comes from.", "Dell's support matrix has the final word", ["old"],
             option("dell-array", "An older Dell system", "Unity, SC, PS, VNX2, XtremIO, VMAX3 or PowerMax.", "Dell tests these."),
             option("netapp", "NetApp AFF", "Named in Dell's paper.", "Look for the exact release in the matrix."),
             option("another-maker", "Another maker's system", "The general way, since PowerStoreOS 4.0.", "Without the helper, so with a short interruption. Ask whether new writes are passed back.")),
    category("waiting", "How long to wait before the last button", "The days on which both systems hold everything.", "Dell's guide names no limit", ["button", "way"],
             option("press-at-once", "Press it when it lights up", "Two systems run no longer than they must.", "A fault that shows on the next day finds no way back."),
             option("wait-days", "Wait some days", "A whole working week on the new system, with the door open.", "Both systems need power and care, and every write is made twice.")),
    category("speed", "How fast to copy", "The copy and the daily work share the same disks.", "Dell's paper says to expect an effect on speed", ["copy"],
             option("by-day", "All day long", "Over sooner.", "People may feel it."),
             option("by-night", "At quiet times", "Start on a Friday evening.", "The days on which half of the data is only on the old system grow in number.")),
    category("trouble", "If something is wrong", "Before the last button.", "After it there is only the backup", ["way", "back"],
             option("cancel", "Turn back", "The old system takes over again.", "What was copied is removed, and the next try begins at zero."),
             option("go-on", "Go on and repair", "The servers stay on the new system.", "Possible as long as the button isn't pressed.")),
    category("before", "Before the first day", "What one is glad of later.", "An import is no backup", ["old", "new"],
             option("backup-first", "Make a backup and test it", "For the day when the old system fails in the middle.", "Until the copy is complete, a part of the data is only there."),
             option("trial-run", "Move a small volume first", "Dell's paper advises it.", "Shows whether the connections and the servers are ready.")),
]
