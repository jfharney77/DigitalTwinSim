"""What the PERC initialization twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The story: one array of eight disks, watched for its first week. Illustrative.
DISKS = 8
STORY_GB = 6000
WEEK_HOURS = 7 * 24
#: The moment the array is drawn at: the evening of the second day.
LOOK_AT_HOUR = 48
#: After how many hours the impatient owner restarts the server. Illustrative.
RESTART_AFTER = 40
#: Rows of the array drawn on the map.
ROWS = 20

#: Minutes for each GB of a full initialization, from the iDRAC8 guide.
FULL_FASTEST, FULL_SLOWEST = 1.0, 2.0
#: What one owner saw on eight disks: a share done after some hours. The story takes both for its own array.
SEEN_AS_DELIVERED = (0.04, 6)
SEEN_RAISED = (0.20, 9)

_READ = "2027-01-01"
_PERC10 = ("Dell PERC 10 User's Guide, virtual disk initialization", "https://dl.dell.com/topicspdf/poweredge-rc-h740p,poweredge-rc-h840_Users-Guide_en-us.pdf")
_IDRAC8 = ("Dell iDRAC8 User's Guide, page 201 (copy at manualslib.com)", "https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=201")
_THREAD = ("Dell community, PERC H710 slow initialization", "https://www.dell.com/community/en/conversations/poweredge-hddscsiraid/perc-h710-slow-initialization/647f99aef4ccf8a8ded1bed8")
_ARTICLE = ("Dell article 000064995, PERC 10 full initialization, changed 12 December 2024",
            "https://www.dell.com/support/kbdoc/en-ie/000064995/poweredge-perc10-full-initialization-silently-partially-initialize-a-virtual-disk")

FACTS = [
    from_dell("A fast initialization \"overwrites the first and last 8 MB of the virtual disk\" and \"takes only 2-3 seconds to complete, but it is followed by BGI, which takes a longer time to complete.\" BGI is the "
              "background initialization.", *_PERC10, _READ),
    from_other("An older guide gives the fast kind 30 to 60 seconds, and says the background work starts five minutes after it. The story says \"a minute\".", *_IDRAC8, _READ),
    from_dell("\"During full initialization, the host cannot access the virtual disk.\" Afterwards no background work is needed.", *_PERC10, _READ),
    from_other("\"Full initialization can take up to 1-2 minutes per GB.\" The guide is about ten years old. No figure for the newest controllers or for flash was found.", *_IDRAC8, _READ),
    from_dell("\"If the system reboots during a full initialization, the operation aborts and a BGI begins on the virtual disk.\"", *_PERC10, _READ),
    from_dell("\"You cannot disable BGI permanently. If you cancel BGI, it automatically restarts within five minutes.\"", *_PERC10, _READ),
    from_dell("Background work \"typically causes some loss in performance until the operation completes.\" Dell gives no figure, and so the map gives none.", *_PERC10, _READ),
    from_dell("\"Any change in the BGI rate does not take effect until the next BGI run.\"", *_PERC10, _READ),
    from_dell("An owner of eight SAS disks on a PERC H710 had 4% after six hours. With the rate at 90% in place of 30%, and after a new start, it was 20% after nine hours. Later the work was reported to slow down again.",
              *_THREAD, _READ),
    from_dell("\"Systems shipped from Dell are initialized with Fast Initialization.\"", *_ARTICLE, _READ),
    from_dell("Two old firmware versions of the PERC 10, 50.5.0-1750 and 50.5.1-2633, ended a full initialization too early on disks over 2 TB and said nothing. Dell names 50.5.0-2819 as repaired.", *_ARTICLE, _READ),
    worked_out("6,000 GB at one minute each are 100 hours, and at two minutes 200, more than the 168 hours of a week. 4% in six hours makes 150 hours for the whole, and 20% in nine hours makes 45. 900 GB at one minute each are 15 hours, a long night."),
    illustrative("An array of 6,000 GB, RAID 5 on eight hard disks, and its first week. The pace of the owner in the forum is taken over for it, and for other sizes in proportion."),
    illustrative("After a restart the background work begins at the top again. Dell says that it begins and doesn't say where."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellPERCInitialization.md, and why.
CHANGES = [
    "The fast kind takes 2 to 3 seconds by the PERC 10 guide and 30 to 60 by the older iDRAC8 guide. The story keeps the spec's minute and shows both in the facts; on a ledger in hours either one is nothing.",
    "The PERC 10 guide adds something the spec didn't have: a new rate counts only from the next run. So the step with the raised rate also stops the work and starts it again, as the owner in the forum did.",
    "The sign that says \"ready\" and the needle with a figure were left out. No page read says what the controller shows in that week or how much speed is missing, so the map only says \"slower\".",
    "The seven disks of data and the sum are drawn once as a large row, and the 168 hours as a calendar, so that the ledger can be seen on the map.",
    "What happens if a disk dies in the first week was not found, and the twin says so and doesn't guess.",
]
