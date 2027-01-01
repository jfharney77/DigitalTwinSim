"""What the AIOps Incident Management twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The makers' demonstration.
MESSAGES = 1700
ALERTS = 29
INCIDENTS = 3
SHOWN_ALERTS, SHOWN_EVENTS = 10, 169  # the one incident their video opens

#: The rule of the makers' example.
REGION_LIKENESS = 75
WINDOW_MIN = 65
WINDOW_MAX_MIN = 24 * 60

_DEDUP = ("Moogsoft Cloud documentation, Deduplicate events to reduce noise", "https://docs.moogsoft.com/moogsoft-cloud/en/deduplicate-events-to-reduce-noise--.html")
_CORR = ("Moogsoft Cloud documentation, Alert correlation example", "https://docs.moogsoft.com/moogsoft-cloud/en/alert-correlation-example.html")
_WINDOW = ("Moogsoft documentation, Correlation time window", "https://docs.moogsoft.com/en/correlation-time-window.html")
_TERMS = ("Dell APEX AIOps Incident Management, page of terms", "https://www.dell.com/en-us/lp/legal/apex-ai-ops-incident-management")
_SD = ("Dell APEX AIOps Incident Management, service description", "https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-apex-aiops-incident-management-sd-en.pdf")
_BLOG = ("Dell blog, IT Operations Needs a New Wardrobe", "https://www.dell.com/en-us/blog/it-operations-needs-a-new-wardrobe/")

FACTS = [
    from_other("About 1,700 events from three monitoring tools became 29 alerts and then 3 incidents. It is the makers' demonstration and not a customer.", *_DEDUP, "2026-12-30"),
    from_other("One of the three incidents holds 10 alerts and 169 events. The other two are not described.", *_DEDUP, "2026-12-30"),
    from_other("Two events are the same when source, class and check match completely, and the service too if the event names one.", *_DEDUP, "2026-12-30"),
    from_other("In the makers' example alerts join when their region is at least 75% alike, so \"us-east2\" goes with \"us-east-2\", and when they name the same service.", *_CORR, "2026-12-30"),
    from_other("The time in which alerts can join is 65 minutes unless somebody changes it. A later one opens a new incident.", *_CORR, "2026-12-30"),
    from_other("An alert in the second half of that time prolongs it by half its length, up to 24 hours in all.", *_WINDOW, "2026-12-30"),
    from_dell("The service is sold for a year at a time, paid in advance, and can't be cancelled within the year. It correlates events from many sources and filters noise.", *_SD, "2026-12-30"),
    from_dell("Dell's page of terms for it was refreshed on 2026-10-27 and names no end of sale.", *_TERMS, "2026-12-30"),
    from_dell("It comes from Dell's purchase of Moogsoft. Dell speaks of more than 99% less noise at customers and gives no method.", *_BLOG, "2026-12-30"),
    from_other("\"Dell Technologies has acquired Moogsoft on September 17, 2023.\" The makers' pages cited here still stand under the old name.",
               "Moogsoft, letter to its customers", "https://www.moogsoft.com/dell-technologies-acquires-moogsoft", "2026-12-31"),
    worked_out("1,700 to 29 is 98% less, 29 to 3 is another 90%."),
    worked_out("How alike two names are is counted here as the share of letters that need no change: 8 of 9 for \"us-east2\", 6 of 9 for \"us-west-1\". The makers do not say on these pages how "
               "they count."),
    illustrative("The night itself: a sign-in that fails, a slow web shop and a stuck mail service. Which alert came when, how the other 1,531 messages are shared out, and the steps in which the rule is changed."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellAIOpsIncidentManagement.md, and why.
CHANGES = [
    "The spec wanted to wait until it is known whether Dell still sells this service. No page read names an end of sale, and Dell's page of terms was refreshed in October 2026, but no page of Dell's shop offers it "
    "either. The twin says what was found and gives no price.",
    "The spec's last step is two steps here. First the looser rule makes two tickets of three troubles. Then the shared ticket is closed too early. The tour needs a step after the one with the claim.",
    "The makers describe one of their three incidents, with 10 alerts and 169 events, and the twin's first trouble has these figures. The other two troubles are invented.",
    "The tour asks what two tickets instead of three mean before the reader sees which troubles were joined.",
]
