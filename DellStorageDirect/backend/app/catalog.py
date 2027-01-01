"""What there is to choose around a direct backup, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("what", "What is sent straight", "The choice this twin is about.", "Volumes and groups of volumes only", ["volumes", "shares"],
             option("single-volumes", "Single volumes", "Each volume has its own copy.", "Simple, and right for data that stands alone."),
             option("volume-groups", "Groups of volumes", "Several volumes frozen at the same second.", "For a database whose data and log lie on two volumes.")),
    category("files", "The file shares", "They cannot go straight.", "Forget them and no report on the volumes will tell you", ["shares", "server"],
             option("keep-server", "Keep a small server for them", "The porter with a lighter load.", "Two ways to watch."),
             option("ndmp", "NDMP to a backup program", "The array's own standard way for file servers.", "Still needs a program and a machine that runs it."),
             option("no-shares", "No shares on this array", "Then the question is closed.", "Write it down, because someone may create one next year.")),
    category("control", "Who runs it", "The array or the backup program gives the orders.", "Dell: do not use both together", ["array"],
             option("by-array", "PowerStore Manager", "The backup rule sits beside the snapshot rule.", "Nothing more to install."),
             option("by-ppdm", "PowerProtect Data Manager", "One place for this and other backups.", "A program to run, and the only sensible one if shares are saved with it too.")),
    category("rules", "How often, how long", "A rule says when to copy and when to let go.", "Every copy kept is a copy to pay for", ["older", "tonight"],
             option("nightly", "Every night, kept a month", "The usual start.", "A mistake found after five weeks is out of reach."),
             option("hourly", "Every few hours, kept a week", "Less work lost.", "More snapshots, and small trips across the network all day.")),
    category("store-kind", "The store", "What stands at the other end.", "It must be a Data Domain", ["store"],
             option("dd-machine", "A Data Domain machine", "Hardware in another room.", "The usual one."),
             option("dd-virtual", "Data Domain Virtual Edition", "The same store as software.", "For a small site or a cloud.")),
    category("app", "Databases in the copy", "The array does not speak to them.", "The copy is as after a power cut", ["snapshot"],
             option("crash-copy", "Take it as it is", "Good databases recover from a power cut by themselves.", "Try it once before you rely on it."),
             option("own-dump", "Let the database save itself as well", "It writes its own backup first.", "Costs space and time, and is the careful way.")),
]
