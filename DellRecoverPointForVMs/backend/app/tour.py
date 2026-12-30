"""The RecoverPoint for VMs tour: back to the minute before, and the day that shortens the way back."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-minute-before"
_BACK = "Back to the minute before the mistake"
_BUSY = "One busy day uses up all four"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through software that can take a computer back to an earlier minute, and a look at how many minutes it has.",
            standard="Seven stops along the way of a write, up to the minute before a mistake and the day that uses up the history.",
            expert="RP4VMs: any-PIT recovery, and the window under a change-rate spike."),
    beats=[
        beat("a-machine-at-work", "A machine at work", "A computer that is a file", ["machine"], dict(
            novice="At the top left is a computer that takes bookings for a hospital. It is a virtual machine, which means it is software on a larger server. All day it "
                   "saves things. Everything else in this picture is there because one of those saves could be a mistake.",
            standard="Top left, a hospital's booking system: a virtual machine on a VMware server, writing all day. The rest of the picture protects it.",
            expert="Production VM, top left. Replica and journal, right."), ms=20_000),
        beat("two-places", "Each save is made twice", "Every write goes to two places", ["splitter", "near-helper", "far-helper"], dict(
            novice="Next to it a small program passes on a second copy of everything that is saved. Two helpers carry it to another building. That takes seconds.",
            standard="Each write is copied on the server and carried by two helper machines to the other site. The copy is at most 25 seconds behind by default.",
            expert="Splitter, vRPA pair, async at 25 s."), ms=20_000),
        beat("the-tape", "A recording of fixed length", "The journal is full, and that is normal", ["journal", "reach", "oldest"], dict(
            novice="Here is the recording. One square is a gigabyte, one row an ordinary day. After four days it is full, and from then on the newest writes replace the "
                   "oldest. The bar on the left says how far back you can go: four days.",
            standard="The journal holds 80 GB of writes in order. At 20 GB a day that is four days. It is full, and it is meant to be: the newest replace the oldest.",
            expert="80 GB at 20 GB a day: four-day window, FIFO."), whole=True, ms=24_000,
             question=question(L, dict(novice="On Friday at 14:32 somebody deletes a table by mistake. It is noticed at three o'clock. How much of the day's work is lost?",
                                       standard="A table is deleted at 14:32 on Friday and missed at 15:00. How much work on it is lost?",
                                       expert="Logical delete at 14:32, detected 15:00. Data loss on the table?"),
                               [(dict(novice="All of it since last night, as with a backup", standard="Everything since last night", expert="Since the last backup"), False),
                                (dict(novice="About a minute, if someone asks for the right moment", standard="About a minute", expert="≈ 1 min"), True),
                                (dict(novice="The table is gone for good, because the copy deleted it as well", standard="All of it, because the copy followed the delete",
                                      expert="All: the replica applied the delete"), False)],
                               dict(novice="The copy did follow the mistake. But the journal knows the order of all the writes, so the last ones can be taken off again.",
                                    standard="The copy did apply the delete. The journal can undo it, and everything after 14:31 with it.",
                                    expert="The replica did apply it; the journal undoes back to 14:31."))),
        beat(SIGNATURE_STEP_ID, "The minute before", _BACK, ["journal", "copy", "asked"], dict(
            novice="Somebody asks for Friday, 14:31. The software takes the newest writes off the copy again, one after the other, the deleted table among them, until "
                   "the copy looks as it did at that minute. The table is there. It can be taken out and put back on the working machine. Look at the journal: "
                   "going back has used up nothing.",
            standard="The copy is opened at 14:31. Every write since then has been undone on it, the delete included, so the table is there to be taken out. "
                     "The working machine was never stopped, and the journal holds exactly what it held before.",
            expert="Image access at 14:31: undo from the head to the requested point. Production untouched, history unchanged."), whole=True, ms=36_000),
        beat("a-busy-day", "One day as long as four", _BUSY, ["journal", "reach", "machine"], dict(
            novice="On Saturday the machine writes four times as much as usual. All the squares are now yellow, which means they are all from today. The journal is as full as "
                   "ever. The bar on the left has dropped from four days to one.",
            standard="Saturday's rebuild writes 80 GB, as much as four ordinary days. The journal reads full as before, and it now holds one day.",
            expert="80 GB in a day: window from four days to one, occupancy flat."), whole=True, ms=26_000),
        beat("too-late", "The same minute, asked for too late", _BUSY, ["asked", "oldest", "copy"], dict(
            novice="Suppose the missing table had been noticed only now. Friday, 14:31 is still the right minute, and it isn't on the tape any more. This is the price: "
                   "what is kept is a number of gigabytes. Nobody can promise you a number of days.",
            standard="Asked for on Saturday night, Friday 14:31 is out of reach: the oldest moment kept is Saturday 00:00. The journal promises gigabytes, and the machine "
                     "decides how many days that is.",
            expert="PIT outside the window is refused. Size by GB at peak rate, state the SLA in days."), whole=True, ms=24_000),
        beat("size-it", "Size it for the busiest day", _BUSY, ["journal", "reach"], dict(
            novice="So the journal has to be big enough for the busiest days, and the software should be told how many days you need, so that it can warn you. Under the "
                   "map on the first page you can try sizes. The size it comes with is ten gigabytes.",
            standard="Size the journal for the busiest days you must cover, and set the window you require, so that you are told when it is missed. Try it under the map on "
                     "the first page, starting from the 10 GB a new copy gets.",
            expert="Peak-rate sizing plus required protection window alert. Default is 10 GB."), whole=True, ms=20_000),
    ],
)
