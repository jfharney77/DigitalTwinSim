"""What the InsightIQ twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: One entry of the history, in seconds, and how old readings are before they are pressed into one.
ENTRY_S = 600
FINE_HOURS = 24
#: Invented: a reading every 30 seconds, and what the ten minutes looked like, in requests waiting at one drive.
READING_S = 30
READINGS = ENTRY_S // READING_S
PEAK_READINGS = 3
PEAK, QUIET = 42.0, 0.5
#: Invented: above this many waiting requests a drive counts as busy here.
BUSY_ABOVE = 10.0

_GUIDE = ("Dell Info Hub, Beginner's Guide to PowerScale KPI Performance Metrics", "https://www.dell.com/en-us/infohub/articles/powerscale-beginner-s-guide-to-powerscale-kpi-performance-metrics")
_HUB = ("Dell support, PowerScale InsightIQ Info Hub", "https://www.dell.com/support/kbdoc/en-au/000220129/powerscale-insightiq-info-hub")
_FORUM = ("Dell community, InsightIQ datastore retention", "https://www.dell.com/community/en/conversations/isilon/insightiq-datastore-retention/647f965ef4ccf8a8de924956")
_READ = "2026-12-30"
_EXPORT = ("Dell community, InsightIQ, export historical disk performance data",
           "https://www.dell.com/community/en/conversations/isilon/insightiq-export-historical-disk-performance-data/647f9c62f4ccf8a8de07e449")

FACTS = [
    from_dell("\"Any data that is older than 24 hours will be subject to downsampling.\" An entry then \"represents a 10-minute period and the minimum and maximum value during that period will be retained\".", *_GUIDE, _READ),
    from_dell("\"Averages can hide the most important information, which is the variance away from the average.\"", *_GUIDE, _READ),
    from_dell("In the guide's example one drive had 42.889 requests waiting, \"which is quite high\", while the average over the drives was low.", *_GUIDE, _READ),
    from_dell("For close work the guide advises looking at 24 or 48 hours, and at a week for the general view. It was written for InsightIQ 4.1.3.", *_GUIDE, _READ),
    from_dell("The newest version is 6.4. Its manual couldn't be read here, so whether it still presses its readings in the same way is open.", *_HUB, _READ),
    from_other("A user writes in Dell's forum that InsightIQ removes the oldest history by itself when its store is full, and that this can't be changed.", *_FORUM, _READ),
    from_other("A user in Dell's forum gives a command, iiq_data_export, that exports the requests waiting at each disk from InsightIQ. Saving by hand means such an export here.", *_EXPORT, "2026-12-31"),
    worked_out(f"Ten minutes are {ENTRY_S} seconds, or {READINGS} readings. Three of them at 42 and seventeen at 0.5 add up to 134.5, and the mean is 6.7."),
    worked_out("From 42, 0.5 and 6.7 it follows that between 1 and 9 of the 20 readings were above 10. A tenth one would push the mean higher than 6.7."),
    illustrative("A reading every 30 seconds, the peak of 90 seconds, and 10 waiting requests as the line between quiet and busy. Dell's guide names no interval."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellInsightIQ.md, and why.
CHANGES = [
    "The spec counted one reading as surely busy, one as surely quiet and the other 540 seconds as unknown. The mean says more than that: at most nine readings can have been busy. So the second step shows 30, 330 and 240 seconds, "
    "and the third, with the mean alone, 0, 210 and 390.",
    "For that a line between quiet and busy was needed. It is set at 10 waiting requests and marked as invented.",
    "In the story all quiet readings are alike. Real ones differ, and then the three figures say even less.",
    "Dell's guide says that the lowest and the highest value are kept and the readings are combined. That the combined value is a plain mean is taken for granted here.",
    "\"For years\" was left out. How far back the history goes depends on the size of the store, and no figure was read.",
]
