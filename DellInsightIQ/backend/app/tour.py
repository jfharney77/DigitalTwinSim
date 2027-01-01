"""The tour: twenty readings, a press, and the question that comes too late."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "how-high-but-not-how-long"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk with ten minutes of trouble, to see what is left of them after a day, a month and longer.",
            standard="Seven stops with one peak of 90 seconds: as measured, as pressed, and as remembered.", expert="One 90 s peak through InsightIQ's downsampling, in seven stops."),
    beats=[
        beat("ten-minutes", "Ten minutes of one drive", "Ten minutes on one drive", ["fine"], dict(
            novice="Each column is one reading, taken every half minute. It shows how many requests stand in line at a single drive. Seventeen times there was hardly anybody. Three times the line was very long. For those 90 seconds people sat and waited.",
            standard="Twenty readings of the line at one drive. Three stand at 42, the others near nothing: a peak of 90 seconds.",
            expert="20 samples of queue depth, 3 at 42."), ms=22_000),
        beat("the-press", "Twenty go in, three come out", "The press at the end of the day", ["fine", "press", "entry"], dict(
            novice="A day later the twenty readings are pressed into one entry. It has the lowest, the highest and the mean. This is done so that the history doesn't fill the disk. The twenty are gone for good.",
            standard="After 24 hours ten minutes become one entry: lowest, highest and a combined value. The readings themselves are deleted.",
            expert="Downsampled at 24 h to min, max, mean."), whole=True, ms=22_000),
        beat("the-same-day", "Asked on the same day", "Somebody complains the same afternoon", ["fine", "certain", "letter"], dict(
            novice="If the complaint comes on the same day, everything can be read off. The row at the bottom is sorted: three orange fields for busy, seventeen green ones for quiet, and none that is in doubt.",
            standard="Within the first day the answer is exact: 90 seconds busy, 510 quiet.",
            expert="Raw data: 90 s, exact."), whole=True, ms=26_000,
             question=question(L, dict(novice="Now somebody says on Thursday that the storage was slow for a while on Tuesday. What can you still find out?",
                                       standard="The complaint comes two days later. What can still be read off?", expert="After downsampling, what is recoverable?"),
                               [(dict(novice="How long it was slow", standard="How long", expert="Duration"), False),
                                (dict(novice="How bad it was at the worst moment", standard="How bad at worst", expert="Peak amplitude"), True),
                                (dict(novice="Both, as on the first day", standard="Both of them", expert="Both, exactly"), False)],
                               dict(novice="The highest reading is kept, so the worst moment is still there. The readings that would show how many such moments there were have been thrown away.",
                                    standard="The entry keeps the highest value exactly. It doesn't say how many readings came near it.", expert="Max is retained, sample counts above a threshold aren't."))),
        beat(SIGNATURE_STEP_ID, "How high, but not how long", "The complaint comes two days later", ["entry", "highest", "certain", "letter"], dict(
            novice="The 42 is still there, so the user was right. Now look at the bottom row. One field is surely orange, eleven are surely green, and eight are dark. It may have been half a minute. It may have been more than four. The program remembers how high the line was, "
                   "and it has forgotten how long it stood there.",
            standard="The highest value is exact, and the length has become a range of 30 to 270 seconds. That is what the lowest, the highest and the mean allow, and no cleverness gets more out of them. The truth, 90 seconds, is somewhere in it.",
            expert="Amplitude 42 exact. Duration bounded to 30 to 270 s by min, max and mean; 240 s undetermined."), whole=True, ms=36_000),
        beat("the-calm-line", "The calm line in the report", "A report that shows only the mean", ["mean", "certain"], dict(
            novice="A monthly report draws the mean. That is 6.7, and it looks like a normal morning. The highest value is still in the store, but nobody has asked for it. So ask for it.",
            standard="In a chart of the means the peak is a 6.7, and that is below the line for busy. Have the highest value drawn beside it.",
            expert="Mean 6.7 hides the peak. Plot the max."), whole=True, ms=22_000),
        beat("in-good-time", "The only cure has a time limit", "The readings were saved in time", ["saved", "certain"], dict(
            novice="Here somebody has saved the readings on the same day. Everything can be answered again. It takes a few minutes, but they have to be the right ones: before the day is over.",
            standard="Fine readings that were exported within 24 hours keep the length as well. After that there is nothing left to export.",
            expert="Export inside the 24 h window."), ms=20_000),
        beat("the-end-of-the-shelf", "And in the end nothing", "The oldest entry falls off the end", ["entry", "bin", "certain"], dict(
            novice="The shelf isn't endless. When it is full, the oldest entry goes, and then not even the 42 is left. So the history has two edges: after a day the length is lost, and one day the rest. Try other peaks under the map on the first page.",
            standard="A full store drops its oldest entries. Two dates are worth knowing: the one after which the length is lost, and the one after which everything is. Try other peaks under the map on the first page.",
            expert="Two horizons: 24 h for duration, datastore size for everything."), whole=True, ms=22_000),
    ],
)
