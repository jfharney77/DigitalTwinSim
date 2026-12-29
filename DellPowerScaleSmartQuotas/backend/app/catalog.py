"""What there is to choose around SmartQuotas, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("kind", "Kind of limit", "What happens at the line.", "The root user and system work can pass any of them", ["team", "others", "over-limit"],
             option("hard", "Hard", "The folder takes no more.", "The save fails at once, even in the middle of a night's work."),
             option("soft", "Soft", "May be passed for a time.", "After the grace period saving stops. People get time to tidy up."),
             option("advisory", "Advisory", "Only sends a message.", "Nothing is ever refused."),
             option("count-only", "Only counting", "No limit, just a figure.", "A good first month: find out who uses what before setting limits.")),
    category("promise", "How much to promise", "The choice this twin is about.", "Nothing in the software stops the sum from passing what was bought", ["others", "tank"],
             option("covered", "Only what is there", "160 GB for each of 1,000 people here.", "Can't run out through people within their limits. Most of the disks stand empty."),
             option("overcommitted", "More than is there", "500 GB for each here.", "Cheaper for years. Somebody has to watch the sum.")),
    category("alarm", "When the alarm rings", "The only thing that watches the sum.", "It must leave more time than new nodes take to arrive", ["bell", "administrator"],
             option("at-75", "At 75 percent", "Dell's example.", "Here it leaves 50 TB."),
             option("at-60", "At 60 percent", "Earlier, and the order comes earlier too.", "Here it leaves 80 TB.")),
    category("counting", "What counts against the limit", "The same folder can be measured in two ways.", "Pick one and tell people which", ["tank"],
             option("files-only", "The files alone", "What people expect.", "A 500 GB limit holds 500 GB of files, and takes more than that on the disks."),
             option("on-disk", "What lies on the disks", "Protection included.", "The sum of the limits can be compared with what was bought. People get less than the number says.")),
    category("shown", "What people are shown", "The free space a folder reports.", "Neither of them tells the whole truth", ["folder-says"],
             option("own-limit", "What is left of their limit", "Clear and personal.", "It still shows plenty on the day the disks are full."),
             option("whole-cluster", "The free space of the cluster", "True for the disks.", "People see far more than they may use.")),
    category("growth", "More room", "What to do when the alarm rings.", "New nodes join while the cluster runs, but they have to be there first", ["on-order", "bay"],
             option("order-nodes", "Order nodes", "The lasting answer.", "Takes weeks. Eight in this story."),
             option("lower-limits", "Lower the limits", "Works today.", "People who are above the new line can save nothing until they delete something."),
             option("clear-out", "Ask people to delete", "Free, and slow.", "Reports show who holds the most.")),
]
