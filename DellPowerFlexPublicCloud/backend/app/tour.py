"""The tour: two copies, one dark zone, and the room that was kept for it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-room-kept-for-the-bad-day"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through storage in a rented cloud, on the day one of its sites loses power.",
            standard="Seven stops through a pool of storage in three zones, before, during and after the loss of one.", expert="PowerFlex multi-AZ through one AZ failure."),
    beats=[
        beat("three-sites", "Three sites", "One region, three zones", ["zone-a", "zone-b", "zone-c"], dict(
            novice="A program runs in a rented cloud. Its data is kept in three separate sites, called zones A, B and C. Each has its own power, so that one can fail alone.",
            standard="One application and three availability zones in the same region, each a site with its own power and network.",
            expert="One region, three AZs, one fault set each."), ms=18_000),
        beat("six-servers", "Six servers, 180 squares", "Two rented servers in each", ["server-a1", "server-a2"], dict(
            novice="Two rented computers in each zone, with thirty terabytes of drives in each. One square is one terabyte. Dell's software makes all six look like one big disk.",
            standard="Two servers to a zone, 30 TB in each, 180 TB in all. PowerFlex joins them into one pool, and a square is one terabyte.",
            expert="2 SDS per AZ, 30 TB each, pooled."), ms=20_000),
        beat("a-blue-third", "A third that stays empty", "A third is set aside", ["server-b1", "server-b2", "kept"], dict(
            novice="No data yet, and a third of the squares is already blue. Nothing may be written there. They cost as much as the others.",
            standard="60 of the 180 TB are set aside before anything is stored. Dell asks for enough empty space to make up for the largest group that can fail together.",
            expert="60 TB of spare configured up front."), whole=True, ms=20_000),
        beat("written-twice", "Every piece twice", "Everything is written twice", ["one-block", "zone-a", "zone-b", "zone-c"], dict(
            novice="Now there are 60 terabytes of data, written twice. The strip at the bottom follows one piece: a copy in A, a copy in B. It is never twice in the same zone.",
            standard="60 TB of data take 120 TB of copies. The strip follows one block, in zones A and B. For every block the two zones are different.",
            expert="60 TB of data, mirrored across fault sets."), whole=True),
        beat("zone-a-dark", "A whole site goes dark", "Zone A goes dark", ["zone-a", "program", "one-block"], dict(
            novice="Zone A loses power, and two servers with it. The program doesn't stop, since each piece is still somewhere else. But the piece in the strip has only one copy now, and so have most of the "
                   "others. The software starts to look for places to put new ones.",
            standard="Zone A is gone with 40 TB of copies. Nothing is unreadable, and 40 of the 60 TB of data are down to one copy. The software now has to find room for the second ones.",
            expert="AZ down: no data loss, 40 TB degraded. Next: where to re-mirror."), whole=True, ms=28_000,
             question=question(L, dict(novice="Suppose the owner had found the blue squares wasteful and filled them with more data, copied twice like the rest. How much of it would now get its second copy back?",
                                       standard="Suppose the empty third had been filled with data too. How many of the lost copies could be made again now?",
                                       expert="With the spare filled, how much could be re-mirrored?"),
                               [(dict(novice="All of it, because the software finds room somewhere", standard="All of them", expert="Everything"), False),
                                (dict(novice="Half, because two of the three sites are still there", standard="About half of them", expert="Half"), False),
                                (dict(novice="None, because there would be no empty square left to write to", standard="None of them", expert="Nothing"), True)],
                               dict(novice="A new copy needs an empty square. Without the blue ones, every square in the two zones that are left would already be full.",
                                    standard="The servers in B and C would be full of their own copies. Nothing could be written until zone A came back.",
                                    expert="Zero free capacity in the surviving fault sets, so no rebuild."))),
        beat(SIGNATURE_STEP_ID, "The room kept for the bad day", "The second copies are back", ["one-block", "kept", "rebuild", "zone-b", "zone-c"], dict(
            novice="The green squares are the new copies. There are forty, and they fit exactly into the blue room that was left in zones B and C. After about two hours every piece has two copies again, "
                   "and nobody fetched a backup. The squares that looked wasted for months were waiting for these two hours.",
            standard="The 40 TB of lost copies are written again into the 40 TB kept empty in B and C, in about 2 hours and 3 minutes at Dell's measured rate. The block in the strip now lives in B and C. "
                     "This is what the empty third was rented for.",
            expert="40 TB re-mirrored into 40 TB of surviving spare, about 2 h at 5,439 MB/s. Redundant again on two fault sets."), whole=True, ms=36_000),
        beat("the-standing-bill", "The price", "Zone A comes back, empty", ["kept", "zone-a", "program"], dict(
            novice="Zone A is back and the blue room is empty again. For two days it was used up, and a second bad day would have found no room. And in every quiet month you pay for three "
                   "terabytes to use one. If your data can simply be loaded again from a backup, one zone is cheaper and good enough.",
            standard="The spare room is back. Between the rebuild and the return there was none, so a second loss would have left blocks with one copy. The standing price is 3 TB rented for 1 TB of data. "
                     "Whoever can wait for a restore should take one zone. Fill it further under the map on the first page.",
            expert="Spare restored. 3:1 raw to usable, and no spare while an AZ is out. If a restore is acceptable, run single-AZ."), whole=True, ms=28_000),
    ],
)
