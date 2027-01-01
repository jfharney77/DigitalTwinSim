"""What the SmartQuotas twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out, worked_out  # noqa: F401

#: Dell's own example: 1,000 people, 500 GB each, 200 TB bought, an alarm at 75 percent.
PEOPLE = 1000
LIMIT_GB = 500
BOUGHT_TB = 200
ALARM = 0.75

#: Invented for the story.
PROTECTION = 0.25      #: spare data on top of every file
TEAM = 100             #: people in the one project that fills its folders
YEAR_ONE_GB = 80       #: what a person uses on average after a year
ALARM_GB = 120         #: and when the alarm rings
TEAM_AFTER_GB = 20     #: what each of the team keeps after clearing out
DELIVERY_WEEKS = 8
FULL_AFTER_WEEKS = 3

PROMISED_TB = PEOPLE * LIMIT_GB / 1000
ROOM_FOR_FILES_TB = BOUGHT_TB / (1 + PROTECTION)

_PAPER = ("Dell PowerScale OneFS SmartQuotas, white paper H10575",
          "https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h10575-wp-powerscale-onefs-smartquotas.pdf")
_FORUM = ("Dell Community, SmartQuotas disk size reported to users",
          "https://www.dell.com/community/en/conversations/isilon/smartquotas-disk-size-reported-to-users/647f540af4ccf8a8ded73240")

FACTS = [
    from_dell("Dell's own example buys 200 TB and \"allocates 500 GB to each of 1,000 users\", which it calls \"effectively thin provisioning 500 TB\". An alarm "
              "tells the administrator to add nodes when the 200 TB is 75 percent full.", *_PAPER, "2026-12-29"),
    from_dell("A hard limit can't be passed, a soft one can be passed until a grace period ends, and an advisory one only reports. Besides these there are quotas "
              "that only count.", *_PAPER, "2026-12-29"),
    from_dell("Users can be shown the room their own limit leaves, in place of the free space of the whole cluster.", *_PAPER, "2026-12-29"),
    from_dell("A quota can count what lies on the disks, protection included, or only the files.", *_PAPER, "2026-12-29"),
    from_dell("Up to 500,000 quotas in a cluster from OneFS 8.2 on. The root user and system work can pass a limit. A folder that holds files can't be moved to a "
              "place with other limits.", *_PAPER, "2026-12-29"),
    from_dell("Showing the limit as the size of a shared folder is an option of hard limits, according to an answer on Dell's forum.", *_FORUM, "2026-12-29"),
    worked_out("1,000 people times 500 GB is 500 TB, two and a half times the 200. With a quarter on top for protection, 200 TB on the disks holds 160 TB of "
               "files, or 160 GB a person."),
    from_dell("Dell says a cluster can get slower once it is more than 95% full, and advises keeping 10% free. The twin leaves that out and lets it fill to the last "
              "terabyte.",
              "Dell PowerScale OneFS best practices",
              "https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-best-practices", "2026-12-30"),
    illustrative("Protection takes a quarter on top of the files. The real share depends on the number of nodes and on the setting, and compression can win some back."),
    illustrative("Who uses how much and when, the team of 100, the eight weeks for new nodes, and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerScaleSmartQuotas.md, and why.
CHANGES = [
    "The spec asked what a person sees in their folder. Dell's paper says it can be the room left under their own limit, so the map has a block for it: it still "
    "reads 378 GB on the day the cluster is full.",
    "The thousand glasses are drawn as two, one for the team of 100 and one for the other 900, as wide as their share, because a map can't show a thousand levels.",
    "The empty place and the ordered nodes are kept; the time to delivery, eight weeks, is invented, since no Dell page read gives one.",
    "In step 5 the 48 TB are cleared by the team that filled its folders, so that the figures of step 5 follow from who holds what.",
]
