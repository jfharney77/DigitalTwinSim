"""The options around a part replacement, and what each one costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("firmware", "Firmware of a new part", "What happens to the version it came with.", "Choose before something breaks", ["card-version", "noted-card-version", "spare-box"],
             option("fw-match", "The same as the old part", "As Dell ships it.", "The server runs what it ran yesterday. A newer version, and whatever it repaired, is lost."),
             option("fw-up", "Only upwards", "Dell calls it \"allow version upgrade only\".", "A newer version stays. The server then runs a version it has never run before."),
             option("fw-off", "Leave it off", "The part keeps what it came with.", "It may be older than the one that died.")),
    category("settings", "Settings of a new part", "Whether the notes are copied to it.", "Old and new must be recognized as the same part", ["card-settings", "noted-card"],
             option("set-always", "Always", "As Dell ships it.", "The part behaves like its predecessor."),
             option("set-matching", "Only if the firmware matches", "The careful choice.", "With the firmware option off, another version means factory settings."),
             option("set-off", "Leave them off", "Everything by hand.", "Somebody has to know 24 settings.")),
    category("stock", "Taking stock", "When the server writes its notes.", "Nothing works by itself without it", ["index", "server"],
             option("stock-on", "At every start", "The notes are fresh.", "Each start takes a little longer."),
             option("stock-off", "Never by itself", "The notes grow old.", "After a swap somebody has to press F10.")),
    category("part", "Which part", "What the feature covers.", "The list that was read ends at RAID controllers of the series 10", ["card", "raid"],
             option("part-network", "Network or Fibre Channel card", "Settings and firmware.", "Nothing is left to do."),
             option("part-raid", "RAID controller", "Settings and firmware, except four things.", "Resetting it, its volumes, its key and its mode wait for a person."),
             option("part-supply", "Power supply", "Firmware only.", "It has no settings to give back.")),
    category("license", "License", "The feature has to be licensed.", "For servers with iDRAC10 all three licenses have it; for iDRAC9 ask Dell", ["index"],
             option("lic-ten", "A server with iDRAC10", "Core, Enterprise and Datacenter.", "Listed for all three in Dell's licensing guide."),
             option("lic-nine", "A server with iDRAC9", "Which licenses have it was not found.", "Look it up before you rely on it.")),
    category("paper", "What to write down yourself", "For the four things the machine leaves out.", "Do it while the server is well", ["person", "disks"],
             option("paper-yes", "How the disks belong together", "Volumes, key and mode.", "A quarter of an hour now."),
             option("paper-no", "Nothing", "It will be all right.", "Until the controller dies and the person who set it up has left.")),
]
