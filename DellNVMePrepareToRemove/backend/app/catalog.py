"""What there is to choose and to check before a fast drive leaves a running server."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("way-out", "How the drive leaves", "The choice this twin is about.", "The lamp is the only sign that it is safe", ["hand", "status-lamp", "fast-drive"],
             option("ask-first", "Ask first", "Prepare to Remove, then wait for the blinking.", "Stop the programs that use the drive before you press."),
             option("just-pull", "Pull at once", "Some systems survive it.", "Whatever was on its way is lost. VMware calls it a precaution against mistakes."),
             option("shut-down", "Shut the server down", "Always possible.", "The only way for the drive that the system runs from.")),
    category("helper-program", "The helper", "Dell's iDRAC Service Module.", "Has to be installed before the day it is needed", ["helper", "idrac"],
             option("installed", "Installed on every server", "The button works.", "Put it into the image that new servers get, and check now and then that it runs."),
             option("missing", "Not installed", "The button has no effect.", "The steps have to be done by hand in the operating system.")),
    category("host", "The operating system", "Who has to let go.", "Version 6 of the helper runs on all three", ["operating-system"],
             option("windows", "Windows Server", "Listed by Dell.", "Take the volume offline first."),
             option("linux", "Linux", "Listed by Dell.", "Unmount the file system first."),
             option("esxi", "VMware ESXi", "Listed by Dell, after VMware's own steps.", "Turn off the machines on the drive, unmount its store and detach the drive.")),
    category("use", "What is on the drive", "Decides whether the request is accepted.", "A busy drive is refused", ["memory", "fast-drive"],
             option("data-idle", "Data, and nobody is using it", "Accepted.", "The case in which the lamp blinks."),
             option("data-busy", "Data in use", "Refused until the program is stopped.", "Stopping it is your part. The button doesn't do it."),
             option("boot", "The operating system itself", "Refused.", "Many servers start from a separate small card for this reason.")),
    category("drive-kind", "What kind of drive", "Whether something stands between it and the system.", "The button is for fast drives in the front bays", ["fast-drive", "old-disk", "raid-card"],
             option("nvme-direct", "A fast drive on the processor", "Has to be asked first.", "Its controller leaves with it."),
             option("behind-card", "A disk behind a controller card", "The card stays and answers for it.", "In a RAID group the card also has a second copy."),
             option("slot-card", "A drive that is a card in a slot", "Not supported by this button.", "Shut the server down.")),
    category("queue", "Other work of the management chip", "The request runs at once or not at all.", "Can't be put on a schedule", ["waiting-jobs", "event-log"],
             option("queue-empty", "Nothing is waiting", "The button can be used.", "The result is in the log."),
             option("queue-full", "A job is waiting", "The button is greyed out.", "Let the job finish or remove it.")),
]
