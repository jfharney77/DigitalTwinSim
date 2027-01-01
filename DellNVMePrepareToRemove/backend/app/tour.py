"""The tour: a handle, a hand that is too quick, and a lamp that says when."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "blink-means-now"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk to the front of a running server, where somebody is about to pull out a drive.",
            standard="Seven stops from a drive with a handle to the lamp that says when to pull it, and to a button with nobody behind it.", expert="Surprise removal against orderly removal of NVMe."),
    beats=[
        beat("a-handle", "A drive with a handle", "A drive right on the processor", ["processor", "fast-drive"], dict(
            novice="On the right is the front of a server with one of its drives. It has a handle, and it can be taken out like a drawer. It is connected straight to the processor beside it.",
            standard="A fast NVMe drive at the front of a server. It has a handle, and it hangs directly on the processor.",
            expert="Hot-plug NVMe on CPU lanes."), ms=20_000),
        beat("no-card", "No card in between", "An older disk has a card in front of it", ["raid-card", "old-disk", "fast-drive"], dict(
            novice="At the bottom is an older disk, and a card stands in front of it. If the disk goes, the card stays and speaks for it. The fast drive above has nobody who could do that.",
            standard="An older disk has a controller card in front of it that stays when the disk goes. The fast drive has nothing of the kind.",
            expert="The controller persists for SAS and SATA, not for NVMe."), whole=True),
        beat("still-writing", "Not everything has arrived", "The server is writing", ["memory", "processor", "fast-drive"], dict(
            novice="A program is writing. The green squares on the drive have arrived. The yellow ones in the middle are still in the server's memory, although the program thinks they are safe.",
            standard="900 of 1,000 writes are on the drive. The other 100 are still in memory, and the program has been told that they are done.",
            expert="100 dirty writes, acknowledged."), whole=True, ms=20_000),
        beat("too-quick", "A hand is too quick", "Somebody pulls the drive", ["hand", "fast-drive", "memory"], dict(
            novice="Somebody pulls the drive, and the hundred in memory are lost. Now let us go back to the start and do it properly.",
            standard="The drive is pulled, and 100 writes are lost. The next attempt starts from the beginning again.",
            expert="Surprise removal: 100 lost. Reset."), whole=True, ms=26_000,
             question=question(L, dict(novice="You stand in front of a running server and have to change a fast drive. What tells you that you may pull it?",
                                       standard="What tells you that a fast drive may be pulled from a running server?", expert="Safe to pull: which sign?"),
                               [(dict(novice="Its lamp is dark, so it is off", standard="Its lamp is dark", expert="LED off"), False),
                                (dict(novice="Its lamp blinks after somebody has sent the request", standard="Its lamp blinks after the request", expert="LED pattern after the request"), True),
                                (dict(novice="The server is quiet and seems to do nothing", standard="The server is quiet", expert="Low load"), False)],
                               dict(novice="A dark lamp can mean many things, and a quiet server can still have writes in its memory. Only the blinking after the request comes from the system that has let go.",
                                    standard="A dark lamp or a quiet server says nothing about writes in memory. The blinking after a request does.",
                                    expert="Only the safe-to-remove pattern follows a completed detach."))),
        beat(SIGNATURE_STEP_ID, "Blinking means now", "Asked first, and the lamp blinks", ["idrac", "helper", "fast-drive", "status-lamp"], dict(
            novice="Follow the blue lines. The program has been stopped, and the last writes have landed: every square on the drive is green. Then the button on the left is pressed. It asks the helper inside the "
                   "operating system. The helper looks whether anybody still uses the drive, and lets go. Only then the lamp at the top right begins to blink. It means that the system is done with "
                   "this drive.",
            standard="The program is stopped and everything has landed. The button sends its request to the helper in the operating system, and the helper checks that the drive is idle and releases it. "
                     "Then the lamp blinks. It is the operating system that says so, by way of the lamp.",
            expert="Quiesced, idle check by iSM, detach, LED pattern. 1,000 of 1,000 on media."), whole=True, ms=36_000),
        beat("pulled-again", "The same hand, the same drive", "Pulled, and the server runs on", ["hand", "fast-drive"], dict(
            novice="The same hand pulls the same drive. Nothing is lost, and the server goes on working.",
            standard="The same drive is pulled, nothing is lost, and the server runs on.", expert="Orderly removal, zero loss."), whole=True, ms=20_000),
        beat("nobody-behind", "A button with nobody behind it", "The helper was never installed", ["idrac", "helper", "status-lamp"], dict(
            novice="On this server nobody ever installed the helper. The button is pressed and nothing comes of it, and the drive goes on writing. So the time to think of this button is long before the drive "
                   "has to go. If the lamp doesn't blink, don't pull.",
            standard="Without the helper the request isn't carried out, and the lamp doesn't blink. Install it before the day it is needed. If the lamp doesn't blink, don't pull. The panel under the map has the other "
                     "cases, such as a busy drive.",
            expert="No iSM, no detach. Deploy iSM in the image; no LED pattern, no pull."), whole=True, ms=28_000),
    ],
)
