"""The tour of a direct backup: the porter goes home, and something is left on the platform."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "no-porter"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a company's nightly backup, to see what happens when the machine in the middle is no longer needed.",
            standard="Seven stops through a backup that goes from the array straight to the store, and what it leaves behind.", expert="Storage Direct: hostless block backup, and the NAS gap."),
    beats=[
        beat("the-data", "What changed today", "One day's changes", ["volumes", "shares"], dict(
            novice="On the left is the machine that holds a company's data. Yellow squares are changes in volumes, which servers use like disks. Blue squares are changes in "
                   "shared folders. All of it should be copied tonight to the machine on the right.",
            standard="A PowerStore array with a day's changes: 2,000 GB in volumes and 400 GB in file shares. The Data Domain store on the right should have them by morning.",
            expert="2,400 GB nightly delta, block and file, bound for a Data Domain."), ms=20_000),
        beat("ask-first", "Freeze, then ask", "Freeze it, then ask what is missing", ["snapshot", "older", "tonight"], dict(
            novice="The array takes a snapshot, which is a note of how things stand this second. Then it can ask the store what it has seen before. Pieces that are there "
                   "already don't need to travel.",
            standard="A snapshot holds the data still. Then the two machines work out together which pieces the store lacks, and nothing else has to cross the network.",
            expert="Snapshot plus source-side dedupe."), whole=True),
        beat("the-porter", "The porter in the middle", "The old way, through a server", ["volumes", "shares", "server", "tonight"], dict(
            novice="This is the usual way, though. A server in the middle carries everything, all 2,400 gigabytes. The array can now send its volumes by itself, so the firm plans "
                   "to switch this server off.",
            standard="In the usual way one server carries all 2,400 GB. The firm turns on the direct way for the array and decides to retire the server the same day.",
            expert="Host-based today. Plan: enable Storage Direct, decommission the host."), whole=True, ms=26_000,
             question=question(L, dict(novice="The direct way is turned on and the server is switched off. What is no longer saved?",
                                       standard="After the server is switched off, what is no longer saved?", expert="Host retired: what loses protection?"),
                               [(dict(novice="Nothing. The array now sends everything itself", standard="Nothing", expert="None"), False),
                                (dict(novice="The volumes, because they are too large to go alone", standard="The volumes", expert="Block"), False),
                                (dict(novice="The shared folders, because the direct way doesn't take them", standard="The file shares, on the same array", expert="The NAS shares"), True)],
                               dict(novice="The direct way takes volumes only. Folders on the same machine still need somebody to carry them.",
                                    standard="Dell's direct backup takes volumes and groups of volumes. File systems are not supported.", expert="Block only; no file systems."))),
        beat(SIGNATURE_STEP_ID, "No porter", "The porter is sent home", ["volumes", "shares", "known", "tonight"], dict(
            novice="The yellow line goes from machine to machine with nobody in between. Only 500 gigabytes travel, because the store had the green ones already. The server is dark "
                   "and isn't missed by the volumes. It is missed by the folders, in orange. They live on the same machine, and still nobody carries them.",
            standard="The volumes go straight across: 500 GB travel, 1,500 are there already, and no server has a hand in it. The 400 GB of file shares have lost their only way. A "
                     "report on the volumes will say that all is well.",
            expert="Block: 500 GB sent, 1,500 deduped, no host. NAS: 400 GB unprotected, and the block jobs all read green."), whole=True, ms=36_000),
        beat("two-ways", "Two ways, side by side", "The server is back, for the shares", ["server", "shares", "volumes", "tonight"], dict(
            novice="So the server comes back for the folders alone. Everything is saved. It costs a second way that somebody has to keep an eye on, and a server that can't be sold.",
            standard="The server returns for the shares. Nothing is missing, and the price is plain: two ways of saving, and a server that stays on the books.",
            expert="Block direct, NAS via host. Two workflows to run."), whole=True),
        beat("what-it-is-worth", "What it is worth", "The server breaks down at two", ["server", "volumes", "shares"], dict(
            novice="At two in the morning the server breaks. Before, that would have cost the whole night. Now the yellow line keeps running, and only the folders wait.",
            standard="When the server fails, five sixths of the night's changes are saved all the same. Before, a failure cost all of them.",
            expert="Host failure now costs 400 of 2,400 GB, where it was all."), whole=True, ms=20_000),
        beat("a-warning", "When everything is new", "Four times the usual traffic", ["volumes", "known", "tonight", "older"], dict(
            novice="One night all the squares are yellow. Nothing is known to the store, so four times as much travels. Somebody has scrambled the data. The array will copy that just as "
                   "faithfully. Keep older copies, and have someone look at the numbers.",
            standard="If the store suddenly recognises nothing, the data has probably been encrypted. The direct way copies that faithfully too. Watch the nightly amount, and keep copies "
                     "from before.",
            expert="Dedupe collapse signals encryption. It is still copied: keep older restore points."), whole=True),
    ],
)
