"""NetWorker's tour: off the road of the data, and still on the road of the orders."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "carries-nothing-cannot-be-missed"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through one week of backups, to find out what a machine is good for when it carries nothing.",
            standard="Six stops through a week of NetWorker, up to the evening when somebody switches off a machine that had nothing to do.", expert="Client Direct: data path against control path."),
    beats=[
        beat("the-whole-night", "Twenty servers and a safe place", "Twenty servers and one safe place", ["servers", "store"], dict(
            novice="Below are twenty servers with the company's data. Above is the store, where a copy of everything has to be every morning. In between there are two roads, one on the left and one on the right.",
            standard="Twenty servers with 40 TB at the bottom, the store for their copies at the top, and two roads between them.", expert="20 clients, 40 TB, one Data Domain."), ms=20_000),
        beat("who-gives-orders", "The list and the keys", "The list, and the machine in the middle", ["director", "node"], dict(
            novice="The NetWorker server gives the orders and keeps the list. The storage node beside it looks after the store and has the keys to it, so to speak.",
            standard="The NetWorker server runs the schedule and keeps the index. The storage node manages the devices on the store.", expert="Server: schedule and index. Node: devices."), whole=True, ms=20_000),
        beat("twenty-hours", "Everything through one machine", "The old way, through the middle", ["servers", "node", "store"], dict(
            novice="This was the old way. All forty terabytes squeeze through the machine in the middle. It would be busy for twenty hours, and a night has eight.",
            standard="In the old way all 40 TB pass through the node. At 2 TB an hour that takes 20 hours.", expert="40 TB at 2 TB/h: 20 h."), whole=True, ms=20_000),
        beat("straight-there", "Only what is new, straight there", "Each server sends its own", ["servers", "sieve", "store", "node"], dict(
            novice="Now each server holds back what the store has already, and sends the rest straight up. Two terabytes travel in place of forty. Look at the machine in the middle: no data goes through it any more. "
                   "Its owner starts to wonder what it is still for.",
            standard="Each server sends only its new 0.1 TB, straight to the store. The node carries 0 TB, and its owner starts to wonder what it is still for.",
            expert="2 TB direct, 38 TB held back, 0 TB through the node."), whole=True, ms=28_000,
             question=question(L, dict(novice="Last night no data at all went through the storage node. Can you switch it off and save the power?",
                                       standard="Last night's backup sent no data through the storage node. Can it be switched off?", expert="0 TB via the node. Decommission it?"),
                               [(dict(novice="Yes, because it has nothing to do", standard="Yes, nothing goes through it", expert="Yes, it is off the data path"), False),
                                (dict(novice="No, because it still looks after the store", standard="No, it still manages the store's devices", expert="No, it is on the control path"), True),
                                (dict(novice="Yes, but only at night", standard="Only at night", expert="Off-hours only"), False)],
                               dict(novice="It carries no data, but it still manages the places in the store that the servers write to.",
                                    standard="Dell's guide says that the node manages the devices the servers use. Without it there is nothing to write to.", expert="Device management stays with the node."))),
        beat(SIGNATURE_STEP_ID, "It carried nothing, and nothing works without it", "The node is switched off", ["node", "servers", "bare"], dict(
            novice="Somebody has switched it off, and tonight not one server gets its copy. All twenty are orange. The road on the right is open and the store has room. But the machine with the keys is dark, so "
                   "nobody can begin. How much a machine carries tells you little about how much depends on it.",
            standard="With the node off, no new backup starts and all 40 TB go without tonight's copy. The data had stopped going through the node, and the orders had not. A graph of its traffic would have shown a machine "
                     "with nothing to do.",
            expert="No node, no devices, no saves: 40 TB unprotected. Off the data path isn't off the dependency graph."), whole=True, ms=36_000),
        beat("what-it-costs", "Two things to pay for", "The node is back", ["node", "sieve", "servers"], dict(
            novice="It is on again, and all is well. Two costs remain. You want a second machine like it, so that one may fail. And the sifting is now done by the twenty servers, a little every night, on top of their "
                   "own work.",
            standard="With the node back, the night is short again. The price is a second node for safety, and processor time on all twenty servers for finding out what the store already has.",
            expert="Buy a second node; budget client CPU for source-side dedupe."), whole=True, ms=26_000),
    ],
)
