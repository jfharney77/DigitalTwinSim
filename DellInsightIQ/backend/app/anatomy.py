"""The same ten minutes twice: as twenty readings on the left and as one entry on the right, with what can still be said below. Drawn, not a picture of the program."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import BUSY_ABOVE, ENTRY_S, FACTS, FINE_HOURS, READING_S, READINGS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("fine", "chart", "Ten minutes, reading by reading", (2, 2, 40, 27), dict(
        novice="One column for each reading, every half minute. The height is how many requests stood in line at this one drive. Orange columns are a long line, green ones a short one or none.",
        standard=f"{READINGS} readings of the requests waiting at one drive, five to a square. Orange is above {BUSY_ABOVE:.0f}, which counts as busy here, and green is below. The interval of {READING_S} seconds is an assumption.",
        expert="Queue depth of one drive at the sample interval, 5 per cell. Orange above the threshold of 10."), grid=[READINGS, 10]),
    _r("press", "squeeze", "The press, after one day", (47, 2, 12, 27), dict(
        novice="A step that runs by itself. When readings are a day old, it makes one entry out of ten minutes of them and throws the readings away. What went through can't be brought back.",
        standard=f"Downsampling: readings older than {FINE_HOURS} hours are combined into entries of ten minutes. The lowest and the highest value are kept.",
        expert="Downsampling to 10-minute buckets at 24 h, min and max retained.")),
    _r("entry", "entry", "The same ten minutes, one entry", (64, 2, 34, 27), dict(
        novice="All that is left later. Three figures, and no word about how long anything lasted.",
        standard="One entry of the history. It stands for ten minutes and holds a combined value with its lowest and highest reading.",
        expert="One 10-minute rollup.")),
    _r("lowest", "entry", "Lowest", (65, 6, 10, 22), dict(
        novice="The best moment of the ten minutes.",
        standard="The smallest of the readings, unchanged by the press.",
        expert="Minimum of the bucket."), parent="entry", gauge="up"),
    _r("highest", "entry", "Highest", (76, 6, 10, 22), dict(
        novice="The worst moment. It is kept just as it was, and without it nobody would know that there had been any trouble.",
        standard="The largest of the readings, unchanged by the press. It proves that there was a peak and says nothing about its length.",
        expert="Maximum of the bucket. Exact amplitude."), parent="entry", gauge="up"),
    _r("mean", "entry", "Mean", (87, 6, 10, 22), dict(
        novice="The line spread evenly over ten minutes. A short bad moment almost vanishes in it.",
        standard="The combined value, taken here as the plain mean. Reports usually draw only this one.",
        expert="Average of the bucket, as drawn in long-range charts."), parent="entry", gauge="up"),
    _r("certain", "seconds", f"The {ENTRY_S} seconds: what can still be said", (2, 34, 57, 20), dict(
        novice="The same ten minutes as twenty fields of half a minute, sorted. Orange was surely busy, green was surely quiet, and about the dark ones nobody can say. This isn't part of the program. It is drawn here to count.",
        standard="Drawn here, not a part. Twenty fields of 30 seconds, sorted and not in order of time: orange surely busy, green surely quiet, dark for those that could have been either.",
        expert="Derived, not a part: samples certainly above, certainly below, or undetermined given the retained statistics."), grid=[READINGS, 1]),
    _r("saved", "file", "Saved by hand", (64, 34, 15, 20), dict(
        novice="A file into which somebody has copied the fine readings while they were still there. Nobody does this by itself.",
        standard="An export of the fine readings, made within 24 hours. It isn't touched by the press or by the store running full.",
        expert="Exported raw samples.")),
    _r("letter", "letter", "The complaint", (83, 34, 15, 9), dict(
        novice="Somebody writes that the storage was slow for a while. They mostly write days later. Drawn here, not a part of the program.",
        standard="Drawn here, not a part. A user asks how long the trouble lasted, and usually more than a day afterwards.",
        expert="The ticket. Not a part.")),
    _r("bin", "waste", "The end of the store", (83, 45, 15, 9), dict(
        novice="Where the shelf ends. When it is full, the oldest entry drops off to make room for the newest.",
        standard="The history lives in a store of limited size. By a user's account the oldest entries go when it is full.",
        expert="Datastore limit, oldest first.")),
]

ANATOMY = IdeaAnatomy(
    id="insightiq", name="InsightIQ", tagline="A program that keeps the history of a PowerScale storage cluster",
    height=56, left_caption="Today", right_caption="Later",
    kind_labels={"chart": "readings", "squeeze": "the press", "entry": "one entry of the history", "seconds": "a count, not a part", "file": "a saved file", "letter": "the question", "waste": "the end of the store"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="PowerScale is a storage system made of many machines that work as one. InsightIQ watches it and writes down how it is doing, all day long. That would soon fill any disk. So after one day it presses every ten minutes into one entry. "
               "It is careful about the worst moment: the highest reading is kept exactly as it was. But an entry of three figures can't tell whether the bad moment was a single one or went on and on. People who complain nearly always want to know that, and they nearly "
               "always come later than a day.",
        plain="InsightIQ records how a PowerScale storage system is doing. After a day it squeezes every ten minutes into one entry with the lowest, highest and mean value. You can still see how bad it was, but not how long it lasted.",
        standard="InsightIQ is Dell's program for the performance history of a PowerScale cluster. Fine readings are kept for 24 hours. After that ten minutes become one entry, and the lowest and the highest value stay with it. So the height of a peak can be read "
                 "off long afterwards. Its length can only be narrowed down, unless somebody saved the fine readings on the same day.",
        technical="Performance monitoring for PowerScale. Samples older than 24 h are downsampled to 10-minute buckets with min and max retained. From min, max and mean the number of samples above a threshold can be bounded and not determined. Export raw data "
                  "inside the window if duration matters.",
        expert="IIQ: raw for 24 h, then 10-minute min/max rollups. Amplitude survives, duration is only bounded."),
    stats=[Stat(label="Fine readings", value="kept for 24 hours"), Stat(label="After that", value="one entry for ten minutes"), Stat(label="Kept in the entry", value="lowest and highest"),
           Stat(label="Watches", value="PowerScale clusters, down to the drive"), Stat(label="Newest version", value="6.4; the guide was written for 4.1.3"), Stat(label="In this story", value="a reading every 30 seconds, busy above 10 waiting")],
)
