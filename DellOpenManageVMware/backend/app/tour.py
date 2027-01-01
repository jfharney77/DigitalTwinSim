"""The tour of Dell's integration for vCenter: up to the server that is emptied while everything runs."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-glass-at-a-time"

_ROW = [f"server-{i}" for i in range(1, 9)]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past eight servers, to see how they can all be renewed while everything on them goes on working.",
            standard="Seven stops past a cluster of eight servers, from the old firmware to the new, and to the day it no longer works.", expert="Rolling firmware update on an 8-node cluster."),
    beats=[
        beat("eight-servers", "Eight servers, 112 computers", "Computers inside a computer", _ROW, dict(
            novice="Eight servers stand side by side. Each blue square in them is a virtual machine, which is a computer made of software. The mail runs on one, the payroll on another. Each server has "
                   "room for twenty and runs fourteen.",
            standard="Eight servers form one cluster. Each blue cell is a virtual machine, 14 on every server, where 20 would fill it.", expert="8 hosts, 14 VMs each, 70%."), ms=22_000),
        beat("a-restart", "Why anything has to stop", "New firmware needs a restart", ["program", "mark-1", "mark-2", "mark-3"], dict(
            novice="The servers' own built-in software is out of date. A new version takes a restart, just as it does on a phone. But a restart would switch off all fourteen machines on that server, in "
                   "the middle of the day.",
            standard="All eight have old firmware. The update needs a restart, and a restart stops every virtual machine on the server.", expert="Reboot needed on all 8 hosts."), ms=20_000),
        beat("moving", "A machine can move", "A machine can move while it runs", ["server-3", "server-6", "lane"], dict(
            novice="Here is what helps. VMware can carry a running machine over to another server. It leaves server 3, travels over the network at the bottom, and arrives in server 6, in yellow, still working.",
            standard="VMware moves a running virtual machine over the network to another server without stopping it. It needs one thing: a free place there.", expert="Live migration; needs destination capacity."), whole=True),
        beat("before-it-starts", "Tuesday, nine o'clock", "All eight are old", _ROW, dict(
            novice="Everybody is at work and 112 machines are running. Dell's program starts with server 1. It needs that server empty, and it can only use the room that the other seven have left.",
            standard="112 virtual machines are running, and every server is 70% full. The program wants server 1 empty for an hour.", expert="112 VMs, 70% load. Host 1 is next."), whole=True, ms=26_000,
             question=question(L, dict(novice="All eight are 70% full. Server 1 has to be empty for an hour. How full are the other seven in that hour?",
                                       standard="Eight servers are 70% full, and one has to be emptied. How full do the other seven get?", expert="8 hosts at 70%, one out: load on the rest?"),
                               [(dict(novice="About 80%, because its work is shared among seven", standard="80%, two machines more on each", expert="80%"), True),
                                (dict(novice="140%, because one of them has to take it all", standard="One gets to 140%, so it cannot be done", expert="140% on one host"), False),
                                (dict(novice="70% as before, because its machines are switched off for the hour", standard="Still 70%, because its machines stop for an hour", expert="70%, VMs are down"), False)],
                               dict(novice="Fourteen machines shared among seven servers are two more for each. From 14 to 16 of 20 places is from 70% to 80%.",
                                    standard="14 machines over seven servers are two each: 16 of 20 places.", expert="70 × 8 / 7 = 80."))),
        beat(SIGNATURE_STEP_ID, "One at a time", "The first server is emptied", ["server-1", *_ROW[1:], "lane", "machines"], dict(
            novice="Look at server 1: it is empty. Its fourteen machines are the yellow squares, two in each of the others. They never stopped. Now it can take its new software and restart, and nobody "
                   "is waiting for it. In an hour they come home, and server 2 has its turn. The count at the top right still says 112.",
            standard="Server 1 is empty, and its 14 virtual machines, in yellow, are spread over the other seven. Those are 80% full. The server restarts with nobody on it, and the count of running "
                     "machines is still 112. Then its machines come back, and the next one goes.",
            expert="Evacuate, flash, reboot, return, next. 7 hosts at 80%, 112 VMs up throughout."), whole=True, ms=38_000),
        beat("all-new", "Eight hours later", "All eight are new", ["mark-1", "mark-8", "machines"], dict(
            novice="By a quarter past five all eight are new. It took eight ordinary working hours, and no one was asked to stop anything.",
            standard="Eight servers, an hour each, in the middle of a working day. No virtual machine has stopped.", expert="8 h elapsed, 8 of 8 compliant."), whole=True, ms=18_000),
        beat("no-room", "What it costs", "A year later there is no room", ["server-1", *_ROW[1:], "others"], dict(
            novice="One year on. The empty room looked like waste, so it was filled. Now four machines find no place next door, in orange, and server 1 can't be emptied. Nothing gets updated at all. The "
                   "price of the quiet Tuesday was the room that stood empty. Under the map on the first page you can find the limit for your own servers.",
            standard="At 90% four virtual machines find no place, server 1 never gets empty, and the job stops. The price of updating like this is one server's worth of room that is kept free all year. For "
                     "eight servers the limit is 87.5%, and for two it is half.",
            expert="At 90% evacuation fails and nothing is patched. Keep N+1: (n-1)/n."), whole=True, ms=30_000),
    ],
)
