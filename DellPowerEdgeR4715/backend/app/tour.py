"""The R4715's tour: up to the last eight cores, and to the database for which they pay."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-last-eight-cores"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a small server, to find out what you get for the most expensive processor that fits it.",
            standard="Six stops through the R4715: one database, four processors, and what each eight cores add.", expert="R4715: marginal NOPM per eight cores."),
    beats=[
        beat("the-whole-server", "One flat server, front on the left", "A small server with one processor", ["psu-1", "psu-2", "fans-1", "fans-2"], dict(
            novice="This is a server seen from above with its lid off. The drives are at the left, where you would stand in front of it. Air goes through the fans and over the processor in the middle.",
            standard="The PowerEdge R4715, one rack unit high, drives on the left and power on the right. It has one processor socket.", expert="R4715, 1U, 1S. PSUs up."), ms=20_000),
        beat("four-sizes", "Four processors fit one socket", "Four processors to choose from", ["cores-1", "cores-2", "cores-3", "cores-4", "cache"], dict(
            novice="The processor is drawn as four blocks of eight cores. You can buy it with one, two, three or all four blocks. The blue part beside them is the cache, its own fast store.",
            standard="Four processors fit, with 8, 16, 24 or 32 cores. A reviewer put each of them in this server and ran the same database.", expert="9015, 9135, 9255, 9335 on one rig."), ms=22_000),
        beat("the-first-eight", "Counting orders", "Eight cores", ["cores-1", "result"], dict(
            novice="The test plays a shop and counts the orders taken in a minute. Eight cores manage about 481,000. A full yellow bar on the right would be what the largest processor does.",
            standard="Eight cores take 480,818 new orders a minute. The bar at the right measures that against the 32-core: 42%.", expert="8c: 481k NOPM, 42.4%."), whole=True, ms=22_000),
        beat("twice-the-cache", "The third eight add the most", "Twenty-four cores, and twice the cache", ["cores-2", "cores-3", "cache", "result"], dict(
            novice="Two more blocks have been added. The third eight brought even more than the second, probably because the cache doubled at the same time. With 24 cores the shop takes a little over a "
                   "million orders a minute. One block is still missing.",
            standard="The second eight cores added 256,627 orders and the third 279,984, and the cache has doubled. Twenty-four cores do 1,017,429. One larger processor is left to try.",
            expert="+257k, then +280k with L3 doubled. 24c: 1,017k."), whole=True, ms=26_000,
             question=question(L, dict(novice="The database fits in memory. Now the 24-core is changed for the 32-core, which has a third more cores. How much more work gets done?",
                                       standard="The data fits in memory. The 24-core makes way for the 32-core, a third more cores. How much more work?", expert="24c to 32c, CPU-bound: how much more NOPM?"),
                               [(dict(novice="About a third more, the same as the cores", standard="About 33%", expert="+33%"), False),
                                (dict(novice="About a ninth more", standard="About 11%", expert="+11%"), True),
                                (dict(novice="Nothing more, because 24 cores are enough for anybody", standard="None", expert="0%"), False)],
                               dict(novice="It goes from about 1,017,000 orders to about 1,134,000. That is 116,000 more, or a ninth.",
                                    standard="1,133,714 against 1,017,429 is 11.4% more, for 33% more cores.", expert="1,133,714 / 1,017,429 = 1.114."))),
        beat(SIGNATURE_STEP_ID, "A quarter of the cores, a tenth of the work", "The last eight cores", ["cores-4", "result"], dict(
            novice="The last block is orange, because it brings so little. It is a quarter of all the cores, and a tenth of the work comes from it. The block before it brought more than twice as much. "
                   "If this is your database, the 24-core does nine tenths of the job, and there may be a better place for the money.",
            standard="The last eight cores add 116,285 orders. The eight before them added 279,984. They are a quarter of the processor and bring a tenth of its work. For a database that fits "
                     "in memory, the 24-core does 90% of what this server can ever do.",
            expert="Last 8 cores: +116k NOPM, 10.3% of the total from 25% of the cores."), whole=True, ms=36_000),
        beat("when-drives-decide", "Another database, another answer", "The last eight cores, once more", ["drives", "cores-4", "result"], dict(
            novice="Now the data is mostly on the drives at the left. The whole shop is slower. But the last eight cores bring almost a fifth of the orders this time. Whoever has more data than memory "
                   "should look at the largest processor again.",
            standard="With the work on the drives, the last eight cores bring 169,747 of 910,321 orders, 19%. That is nearly twice the share they had before. Both answers come from one report, and "
                     "it doesn't say how large its database was, so try your own before you order.",
            expert="I/O-bound: last 8 cores = 18.6%. Single source, DB size unstated."), whole=True, ms=28_000),
    ],
)
