"""What the Telecom Infrastructure Automation Suite twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The network in this story.
SERVERS = 10_000
#: Servers that somebody has changed by hand over the months.
ODD = 39
#: Servers changed by hand in the month after the program was told to report only.
LATER = 12
#: The one setting the story is about, in seconds.
OLD_VALUE, NEW_VALUE = 2, 5
MINUTES_A_LOOK = 5

_PAPER = ("ACG Research on the Dell Telecom Infrastructure Automation Suite, published by Dell",
          "https://delltechnologies.com/asset/en-au/solutions/service-provider-solutions/industry-market/dtias-acg-research-paper.pdf")
_BRIEF = ("Dell Telecom Infrastructure Automation Suite, solution brief",
          "https://delltechnologies.com/asset/zh-hk/solutions/service-provider-solutions/briefs-summaries/dtias-solution-brief.pdf")
_BLOG = ("Dell blog, What do automation and martial arts have in common?", "https://www.dell.com/en-us/blog/what-do-automation-and-martial-arts-have-in-common")
_OLD = ("Dell Bare Metal Orchestrator, solution brief",
        "https://www.delltechnologies.com/asset/en-ie/solutions/service-provider-solutions/briefs-summaries/bare-metal-orchestrator-solution-brief.pdf")
_GUIDE = ("Dell Telecom Infrastructure Automation Suite 2.4, Software Development Kit Guide",
          "https://www.dell.com/en-us/infohub/articles/dell-telecom-infrastructure-automation-suite-2-4-software-development-kit-guide")
_NEWS = ("SDxCentral, Dell adds telecom automation for CSPs", "https://www.sdxcentral.com/articles/interview/dell-adds-telecom-automation-for-csps-bolsters-red-hat-blocks/2024/02/")
_ARGO = ("Argo CD documentation, Automated Sync Policy", "https://argo-cd.readthedocs.io/en/latest/user-guide/auto_sync/")

FACTS = [
    from_dell("Joined with Argo CD, a free program that watches a stored plan, the suite \"can automate the detection and remediation of configuration drift\". Drift means that a server no "
              "longer is as the plan says.", *_PAPER, "2026-12-30"),
    from_dell("The suite sets up servers, systems and cloud software from descriptions of what is wanted. They are written in the open format TOSCA.", *_BRIEF, "2026-12-30"),
    from_dell("It holds a golden configuration, which is a copy of how things should be, and shows what differs from it.", *_BLOG, "2026-12-30"),
    from_other("Out of the box Argo CD only reports a change made by hand: such changes \"will not trigger automated sync\". Putting them back is a switch called self-heal.", *_ARGO, "2026-12-30"),
    from_dell("The older Bare Metal Orchestrator \"automatically detects and re-mediates server configuration drift\", for up to 75,000 servers, also from HPE and Supermicro.", *_OLD, "2026-12-30"),
    from_other("\"Think of this as BMO evolving into the automation suite,\" a Dell manager said. BMO is the Bare Metal Orchestrator.", *_NEWS, "2026-12-30"),
    from_dell("The newest edition seen is 2.4, from November 2025.", *_GUIDE, "2026-12-30"),
    worked_out(f"{ODD + 1} of {SERVERS:,} servers are 0.4%. To look at each of the {SERVERS:,} by hand, at {MINUTES_A_LOOK} minutes a server, takes 833 hours."),
    illustrative(f"The {SERVERS:,} masts, the {ODD} servers changed by hand, the mast in the valley, its waiting time of {OLD_VALUE} and {NEW_VALUE} seconds, the round once a month and the two networks "
                 "on the use-case page."),
]

#: What was built differently from product_specs/DellTelecomAutomationSuite.md, and why.
CHANGES = [
    "The spec wasn't certain that today's suite puts a server back by itself. A paper that Dell publishes says that it can when it is joined with Argo CD. Argo CD's own pages say that this is a "
    "switch, and off at first. The twin says both.",
    "A sixth step was added, in which the program only reports. It shows the price of the other choice: repairs last, and so does everything else that was changed by hand.",
    "The program goes round once a month in this story. If it looks all the time, a repair by hand lasts moments and not until the morning.",
    "That the suite grew out of the Bare Metal Orchestrator is no longer inferred. A Dell manager said so.",
    "Open: whether one server can be left out for a while, which would suit the night shift. No page that was read says so.",
    "Open: whether the suite is still sold under this name. Dell's pages about it now lead to general pages. No page that was read gives an end of sale.",
]
