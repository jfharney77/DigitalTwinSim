"""What there is to connect and to decide around Data Protection Advisor."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("backup-programs", "Backup programs to read from", "Where the right-hand side of the comparison comes from.", "Reports don't work the same for each of them", ["backup-list"],
             option("dell-backup", "Dell's own", "PowerProtect Data Manager, Avamar and NetWorker.", "One report on machines not backed up fills only for NetWorker and stays empty for Avamar."),
             option("other-backup", "Other makers' programs", "Commvault, NetBackup, IBM TSM and more.", "The reason to have this product: one place for all of them.")),
    category("machine-lists", "Lists of machines", "What the backups are compared with.", "A machine on no list stays unnoticed", ["vmware-list", "branch"],
             option("main-vmware", "The main site's VMware", "The first list to connect.", "It knows virtual machines only."),
             option("all-vmware", "Every VMware there is, branches too", "Closes the gap this twin ends with.", "Somebody has to know that the branch has one.")),
    category("stock", "The firm's own inventory", "A list that comes from the people who buy the machines.", "Needs a report that somebody builds", ["inventory"],
             option("no-inventory", "Leave it out", "Less work.", "Physical machines and forgotten branches stay unseen."),
             option("cmdb", "Load it regularly", "The widest comparison.", "The same machine may carry two names. Someone has to match them.")),
    category("reports", "Reports", "What people get to read.", "An empty list may mean that the report can't see your backup program", ["report", "advisor"],
             option("share-report", "Success of each machine", "A share, with colours.", "In the paper's example orange starts below 98% and red below 95%. Both can be changed."),
             option("gap-report", "Machines without a backup", "The report this twin is about.", "Test it once with a machine that is known to have none.")),
    category("alarms", "Who is told, and when", "A report helps only if somebody reads it.", "The Advisor tells people and repairs nothing", ["advisor"],
             option("weekly-mail", "A list by mail every week", "For a firm that changes slowly.", "A new machine can be without a backup for a week before anyone hears of it."),
             option("alert", "An alarm at once", "For firms where machines appear every day.", "Expect many alarms about test machines.")),
    category("decision", "What happens to a machine that was found", "People decide this.", "Each choice should be written down", ["backup-list"],
             option("add-it", "Give it a backup", "Done in the backup program.", "It takes room on the backup storage."),
             option("leave-it", "Leave it without, on purpose", "For test machines.", "It stays on the list as known.")),
]
