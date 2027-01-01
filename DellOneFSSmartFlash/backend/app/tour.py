"""The tour: a table, a basket under it, and a first day on which nothing is faster."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "empty-on-the-first-day"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk around one storage machine, to see why something new and expensive can make no difference on its first day.", standard="Seven stops at one storage node, before SmartFlash and after it.", expert="L3 cache from cold to warm to reboot."),
    beats=[
        beat("table-and-corridor", "A table and a corridor", "A small table and a long corridor", ["reads", "memory", "disks"], dict(
            novice="People ask this machine for things, one square for each question. What lies on the small table in the middle is handed over at once. Everything else has to be fetched from the disks on the right, and that takes fifty times as long.",
            standard="100 reads, a small fast memory, and slow disks. A disk takes fifty times as long as the memory.", expert="L2 at 0.1 ms, HDD at 5."), ms=20_000),
        beat("the-basket", "A basket under the edge", "What falls off the table", ["memory", "sieve", "flash"], dict(
            novice="The table is full, so something falls off whenever something new comes. SmartFlash hangs a basket under it. What is in the basket can be had again, almost as fast as from the table.",
            standard="What the memory has to drop is caught on flash, after a filter has looked at it. From there it is read in 0.2 ms.", expert="Evictions land in L3 through a filter."), whole=True, ms=20_000),
        beat("before", "Last week, without it", "A node without it", ["reads", "disks", "wait"], dict(
            novice="This was last week. Of 100 questions 80 needed a walk down the corridor, and people waited 4 milliseconds on average. So flash drives were ordered, and on Monday morning they're in the machine and switched on.",
            standard="Without the flash, 80 of 100 reads go to a disk, and the average wait is 4.02 ms. On Monday morning the flash goes in and is switched on.", expert="20 / 0 / 80, 4.02 ms. L3 enabled Monday."), whole=True, ms=28_000,
             question=question(L, dict(novice="The flash went in this morning. Somebody measures at once and finds no difference at all. What do you say?",
                                       standard="The flash went in this morning. Somebody measures at once and finds no difference. What do you say?", expert="L3 enabled minutes ago, no gain. Your answer?"),
                               [(dict(novice="It must be broken, send it back", standard="It is broken", expert="Faulty"), False),
                                (dict(novice="It is too small, order more of it", standard="It is too small", expert="Undersized"), False),
                                (dict(novice="Ask me again in a few days", standard="Ask again in a few days", expert="It's cold. Retest warm"), True)],
                               dict(novice="It can only hold what has fallen off the table. On the first morning nothing has.", standard="It holds only what memory has dropped since it was switched on. At first that is nothing.", expert="Eviction-filled, no prefill."))),
        beat(SIGNATURE_STEP_ID, "Empty on the first day", "Switched on, and empty", ["flash", "reads", "wait"], dict(
            novice="Here is Monday morning. The basket hangs in its place, and it is empty. Of 100 questions 80 still go down the corridor, and the wait is the same as last week to the last digit. Nothing is wrong with it. It doesn't know yet what people want, "
                   "and it can only learn by watching what falls off the table. So don't judge it on the day it arrives.",
            standard="The flash is fitted, paid for and switched on, and it is empty. The first 100 reads are exactly as slow as last week, 4.02 ms. It is filled only by what memory drops, so it learns from the work itself. Measure it after some days, and tell "
                     "people so before the first day.",
            expert="Cold cache: 20 / 0 / 80, identical mean. Baseline now, benchmark later."), whole=True, ms=38_000),
        beat("some-days-later", "Some days later", "After some days of ordinary work", ["flash", "reads", "wait"], dict(
            novice="Now the basket is full, and 60 of the questions are blue. The wait is down to 1.14 milliseconds. Look at the few orange squares: those 20 walks are nearly all that is left of the waiting.",
            standard="Full, the flash answers 60 of 100, and the wait falls to 1.14 ms. The 20 that still go to a disk are 1.00 of that.", expert="Warm: 1.14 ms, 88% of it HDD."), whole=True, ms=22_000),
        beat("not-for-films", "Not for films", "Somebody copies films", ["sieve", "disks", "reads"], dict(
            novice="Films are turned away at the sieve, because a disk reads long rows well. So if you have mostly films or backups, leave SmartFlash out. And if everything lies on flash already, you don't need it either.",
            standard="Long rows are never kept, because disks are good at them. For films and backups SmartFlash is wasted money, and nodes with flash only don't need it.", expert="No gain for streaming or all-flash nodes."), whole=True, ms=24_000),
        beat("the-morning-after", "The morning after a restart", "The node has just restarted", ["memory", "flash", "wait"], dict(
            novice="Last, a restart. The table is swept clean, and the basket still has everything. People wait 2 milliseconds and not 5. Useless on its first day and at its best on this one: that is what you would be buying.",
            standard="After a restart the memory is empty and the flash is still full. The wait is 2.12 ms and would be 5.00 without it. Buy it for work that comes back to the same files, large enough for one and a half times what is in daily use.",
            expert="Reboot: 2.12 against 5.00 ms. Size L2 plus L3 at 150% of the working set."), whole=True, ms=26_000),
    ],
)
