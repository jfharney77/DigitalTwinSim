"""What there is to decide around Retention Lock, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("kind", "Kind of lock", "Chosen for each folder tree.", "A tree is one kind or the other", ["backup-lock", "test-lock"],
             option("strict", "Strict, called compliance", "Nobody takes the lock off.", "A mistake lasts as long as its date."),
             option("mild", "Mild, called governance", "The lock can be taken off again.", "A mistake can be put right, and a thief with enough rights can do the same.")),
    category("period", "How long", "The date on each file.", "12 hours to 70 years, and only ever longer", ["backup-lock"],
             option("month", "30 days", "Long enough if a break-in is noticed within weeks.", "A slip of the same size is over in 30 days."),
             option("one-year", "One year", "For yearly reports.", "The store must have room for a year of backups."),
             option("seven-years", "Seven years", "For records that the law wants kept.", "Room for seven years, and no second thoughts.")),
    category("limit", "Longest period of the tree", "What catches a typing error.", "Must be set before the lock that it should refuse", ["longest-period", "test-script"],
             option("close-limit", "Slightly above the longest rule", "Dell's own advice.", "A date far beyond it is refused, and the backup job reports an error."),
             option("wide-limit", "Many years, to be on the safe side", "No job ever fails because of it.", "It lets the wrong word through.")),
    category("who-locks", "Who sets the lock", "By the backup program or by the store.", "Not every backup program works with the automatic way", ["backup-program"],
             option("program-locks", "The backup program", "Each backup gets its own date.", "The program's settings are where a slip is made."),
             option("auto-lock", "The store, after a waiting time", "Every new file is locked by itself.", "There is no choosing: every file in that tree is locked.")),
    category("room", "Room to spare", "Locked data can't make way.", "A full store takes no backup", ["store", "more-disks", "can-free"],
             option("spare-third", "Keep a third free", "Time to notice a mistake.", "Paid for and mostly empty."),
             option("extra-shelf", "Add disks when it is needed", "Loses nothing.", "Has to be bought in a hurry.")),
    category("people", "Who must agree", "The strict kind asks for two people.", "The second is the security officer", ["administrator", "clock", "second-clock"],
             option("two-people", "Administrator and security officer", "Needed to set up the strict kind.", "They should be two different people, and both reachable."),
             option("one-person", "Administrator alone", "Enough for the mild kind.", "One stolen password is then enough as well.")),
]
