"""What the Data Domain Retention Lock twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's outer limits for any lock.
SHORTEST_HOURS = 12
LONGEST_YEARS = 70

#: The store and its contents in the story, in TB. Illustrative.
STORE_TB = 100
BACKUPS_TB = 40
TEST_TB = 50
#: What has come in by the day the store is full: backups already locked, and backups still in their waiting time.
NEW_LOCKED_TB = 8
NEW_WAITING_TB = 2

DAYS_PER_YEAR = 365.25
WEEKS_PER_YEAR = DAYS_PER_YEAR / 7

_READ = "2026-12-30"
_FAQ = ("Dell, Data Domain: Retention Lock Frequently Asked Questions",
        "https://www.dell.com/support/kbdoc/en-au/000079803/data-domain-domande-frequenti-su-retention-lock?lang=en")
_ENABLE = ("Dell, Data Domain: How to enable compliance or governance",
           "https://www.dell.com/support/kbdoc/en-ph/000427580/how-to-enable")
_DENIED = ("Dell, Backup application integrated with Retention Lock may experience backup failures",
           "https://www.dell.com/support/kbdoc/000207411")

FACTS = [
    from_dell("There are two kinds of lock, chosen for each folder tree. Governance is the milder: its locks \"can be reverted if necessary\". Compliance is the strict one: \"It is not "
              "possible to revert a retention lock against files in MTrees using compliance mode\".", *_FAQ, _READ),
    from_dell("\"Once set, the retention period for a specific file cannot be reduced.\" It can be made longer, up to the longest period of its folder tree. No lock is shorter "
              "than 12 hours or longer than 70 years.", *_FAQ, _READ),
    from_dell("\"It is possible to completely fill a DD with files locked using compliance mode.\" Then Dell's support can't free space either. What is left is waiting, adding "
              "storage, or reinstalling from a USB stick, which erases everything.", *_FAQ, _READ),
    from_dell("Every folder tree has a shortest and a longest period, and both must be set. A lock outside them is refused.", *_FAQ, _READ),
    from_dell("When a backup program asks for a date beyond the longest period, \"setting of the lock will be denied\" and its job fails. Dell advises a longest period slightly "
              "above the longest backup rule.", *_DENIED, _READ),
    from_dell("Files can be locked by themselves once a waiting time has passed. When a lock runs out, the store deletes nothing by itself: the backup program has to do it.",
              *_FAQ, _READ),
    from_dell("The strict kind keeps a second clock. If the two drift apart by two weeks within a year, the file system switches itself off.", *_FAQ, _READ),
    from_dell("The strict kind needs a second person, the security officer, before it can be set up. Destroying the file system is not allowed on such a store.", *_FAQ, _READ),
    from_dell("Setting up the strict kind restarts the system once.", *_ENABLE, _READ),
    worked_out("40 TB of backups and 50 TB of test data are 90 TB under lock. Seven years are 365 weeks, 52 times the seven weeks that were meant."),
    illustrative("The store of 100 TB and all that lies in it, the dates, the slip of the hand, and the two customers. How often such a slip happens is not known."),
]

#: What was built differently from product_specs/DellDataDomainRetentionLock.md, and why.
CHANGES = [
    "A sixth step was added. Dell's articles settle the spec's first open question: a lock longer than the folder tree's longest period is refused, so a sensible limit would "
    "have stopped the slip. Whether that limit can be lowered later on a strict tree was not found, so the step uses a new tree.",
    "In the fifth step the 8 TB of new locked backups and the 2 TB still in their waiting time are named, so that 98 and 2 have a cause.",
    "What a backup program shows when the store is full was not found, and the twin doesn't say.",
    "How the lock treats a copy in the cloud was not found, and the twin leaves it out.",
]
