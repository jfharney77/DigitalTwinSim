"""The VEP 1400's tour: up to the firewall that came through the cable, and the day the cores ran short."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "it-came-through-the-cable"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a box that can change its trade, and the price of having several at once.",
            standard="Seven stops through a VEP 1400, from an empty box to a crowded one.", expert="VEP 1400: VNF deployment and CPU contention."),
    beats=[
        beat("the-cupboard", "Three devices, three jobs", "Three devices in a cupboard", ["cupboard"], dict(
            novice="On the left is the network cupboard of a shop, with three devices. One finds the way to head office, one keeps strangers out, one makes the line seem faster. Every change "
                   "there has meant that somebody drives to the shop.",
            standard="A shop's cupboard with a router, a firewall and a device for a faster line. Each change has meant a visit.",
            expert="Legacy closet: three appliances, a visit for every change."), ms=20_000),
        beat("sixteen-seats", "A box without a trade", "A box with no trade of its own", ["cores", "layer", "sockets"], dict(
            novice="The new box in the middle is a small computer with network sockets. The sixteen squares are its cores, the parts that do the work. By itself it is neither a router "
                   "nor a firewall. It becomes one when a program sits down on some of the squares.",
            standard="The Virtual Edge Platform is a small computer with network sockets. Its 16 cores are the squares. It becomes a router or a firewall by running a program on them.",
            expert="uCPE: 16 cores, hypervisor, sockets. Function is software."), whole=True),
        beat("first-program", "It finds head office", "The first program finds head office", ["way", "cores", "office"], dict(
            novice="The first program was on the box from the factory. It takes four squares, in blue, and connects the shop with head office at the bottom right. The old router is "
                   "unplugged. Now it is March, and the shop needs a new firewall.",
            standard="The factory-loaded routing program takes four cores, in blue, and the shop is connected with head office. Now it needs a new firewall.",
            expert="SD-WAN up on four cores. Next: a firewall."), whole=True, ms=25_000,
             question=question(L, dict(novice="The shop needs a firewall. What has to travel to the shop?", standard="What has to travel to the shop to give it a firewall?",
                                       expert="Adding a firewall to the site takes what?"),
                               [(dict(novice="A technician with a new device", standard="A technician with a device", expert="An appliance and a visit"), False),
                                (dict(novice="Only a program, down the line", standard="A program, over the line", expert="An image over the WAN"), True),
                                (dict(novice="A technician with more parts for the box", standard="A technician with a part for the box", expert="A card and a visit"), False)],
                               dict(novice="The box already has everything except the program, and a program fits through a cable.",
                                    standard="The hardware is there. Only the program is missing, and head office can send that.", expert="VNF pushed remotely; hardware already on site."))),
        beat(SIGNATURE_STEP_ID, "It came through the cable", "A firewall arrives through the cable", ["cores", "firewall", "sockets", "office"], dict(
            novice="Follow the yellow line from head office. The firewall comes in at the network socket, like any other data, and sits down on six squares. The old firewall box in the cupboard "
                   "is unplugged. The shop has a new device, and nobody carried it in. On the left the count of trips still says one.",
            standard="The yellow line is the firewall on its way: from head office through the socket onto six cores. The shop has gained a device, and the count of trips "
                     "still says one.",
            expert="Firewall VNF over the WAN, six cores, no second visit."), whole=True, ms=34_000),
        beat("nearly-full", "Two seats left", "The third program follows", ["cores", "faster", "asked"], dict(
            novice="In April comes the third program, in green. The cupboard is empty. Fourteen squares are taken. On a normal day that is plenty.",
            standard="The third program follows, in green. 14 of 16 cores are taken, and on a quiet day that is enough.",
            expert="Three VNFs, 14 of 16 cores."), whole=True, ms=18_000),
        beat("the-crowded-day", "The day it isn't enough", "An attack, and the firewall takes more", ["crowd", "cores", "way", "faster", "asked"], dict(
            novice="In June somebody attacks. The firewall now wants ten squares, and two of them come from its neighbours. Their bars are orange: the way to head office is slower, though "
                   "nobody touched it. Three devices in a cupboard couldn't have hurt one another like that.",
            standard="In an attack the firewall wants 10 cores. All three together want 18, and there are 16. The other two fall to three each, in orange. Three separate "
                     "devices would not have shared that pain.",
            expert="18 demanded on 16: neighbours at 75%. Shared fate, which appliances never had."), whole=True, ms=28_000),
        beat("fixed-seats", "Fixed seats, and their price", "The same attack with fixed shares", ["layer", "cores", "firewall"], dict(
            novice="The shop can give every program its own seats. Then the neighbours are safe. But the firewall has to manage with six where it wants ten, and two free squares stand empty "
                   "beside it. Before you buy, add up what your programs want on a bad day.",
            standard="With fixed shares the neighbours are safe, the firewall is held at 6 of 10, and two free cores can't help it. Before buying, add up what "
                     "the programs want on a bad day.",
            expert="Pinned: isolation at the cost of two stranded cores and a starved firewall. Size for peak demand."), whole=True, ms=28_000),
    ],
)
