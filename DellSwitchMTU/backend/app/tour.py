"""The tour: two bridges, one small bell that always rings, and a file that never comes."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-ping-works-and-the-file-does-not"
_SWITCHES = ["switch-1", "switch-2"]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short drive under two bridges, to see why a test can come back with good news when nothing works.", standard="Seven stops between a server and its storage, with one setting that was forgotten.",
            expert="A jumbo frame blackhole, step by step."),
    beats=[
        beat("two-ways", "A server, its storage, and two ways", "A server, a storage box, and two ways", ["server", *_SWITCHES, "array"], dict(
            novice="The server on the left writes its files into the storage box on the right. The two boxes between them are switches. Half of everything goes over each, so that one may fail.",
            standard="A server writes to a storage array over two switches, half over each. The squares on the right are the file that should arrive.", expert="Host, two fabrics, array."), ms=18_000),
        beat("the-bridge", "How high is the bridge", "Large packets, and a bridge for each way", ["server", *_SWITCHES], dict(
            novice="A file travels in packets. The yellow bar shows how large one is, 9,000 bytes here. The line above it is the largest that this switch lets through. As long as the bar stays under the line, all is well.",
            standard="The bar is a packet of 9,000 bytes, and the line is what the switch lets through, 9,216. Both switches have been set to it.", expert="9,000 under 9,216 on both."), whole=True, ms=20_000),
        beat("all-arrives", "In June everything arrives", "Both bridges are high enough", ["array", "small-ping", "packets"], dict(
            novice="The whole file arrives. A ping, which is a tiny packet that asks for an answer, comes back as well.", standard="All 1,000 MB arrive in 111,608 packets, and the ping comes back.", expert="1,000 / 0 / 0."), whole=True, ms=16_000),
        beat("one-forgotten", "One replaced, and nobody set it", "One switch is replaced, and nobody sets it", ["switch-2", "array"], dict(
            novice="The second switch is a replacement from the shelf with older software. Its bridge is low, and nobody has raised it. The packets that go this way are too tall, and they are gone. Half the squares are orange. Later the first "
                   "switch is replaced in the same way.",
            standard="The replacement runs an older release and lets 1,532 bytes through. Half the file vanishes there. Later the first switch is replaced in the same way.", expert="Fabric B at 1,532. Fabric A follows."), whole=True, ms=30_000,
             question=question(L, dict(novice="The storage box answers a ping, the disk is there on the screen, and every copy hangs. What do you try next?",
                                       standard="The array answers a ping, the disk is visible, and every copy hangs. What do you try next?", expert="Ping fine, LUN visible, writes hang. Next?"),
                               [(dict(novice="Another ping, perhaps from a different computer", standard="Another ping, from a different server", expert="Ping from elsewhere"), False),
                                (dict(novice="A ping as large as the file's packets, which nobody may cut", standard="A ping of 8,972 bytes that must not be cut", expert="DF ping, 8,972"), True),
                                (dict(novice="A new cable, because something must be broken", standard="A new cable", expert="Swap the cable"), False)],
                               dict(novice="Everything that works is small, and everything that hangs is large. So the test has to be large too.",
                                    standard="All that works is small, and all that fails is large. Only a test of the same size can show it.", expert="Size is the variable, so test at size."))),
        beat(SIGNATURE_STEP_ID, "The ping works, and the file does not", "The ping works, and the file does not", [*_SWITCHES, "array", "small-ping"], dict(
            novice="Both bridges are low now. Look at the right. The small ping is green, as it was in June. The server finds the storage, signs in and sees its disk. Everybody who tests it says that the network is fine. And not one square of "
                   "the file is there. The switch drops what is too tall, and nobody tells the server. Good news and no file: that is what one low bridge looks like.",
            standard="Both switches stop at 1,532. Nothing of the file arrives, and the small ping is as green as it was in June. Finding the array, signing in and listing the disk work too, because all of that is small. The switch drops the large "
                     "packets, and the server is never told.",
            expert="0 / 0 / 1,000 with ICMP, discovery and login all green. Silent drop at the hop."), whole=True, ms=38_000),
        beat("the-large-one", "The test that finds it", "A ping as large as the file's packets", ["large-ping", "small-ping", *_SWITCHES], dict(
            novice="The large ping doesn't come back. Together the two answers say it all: the way is there, and it is too low. Send it over each way, because half of them can be right.",
            standard="The ping of 8,972 bytes gets no answer, and the small one does. So the way is there and too low somewhere. Test each way by itself, since one can work and the other not.", expert="Small passes, 8,972 with DF fails."),
             whole=True, ms=22_000),
        beat("the-price", "What large packets ask of you", "Every place is set, and then the server", [*_SWITCHES, "server", "large-ping"], dict(
            novice="In the end every place is set, and the server comes last. That is the price of large packets: nobody on the way may be forgotten, now or at the next replacement. If you don't know all the switches between you and your "
                   "storage, stay with small packets. They need six times as many, and they always arrive.",
            standard="Set every switch first and the server last, and send the large ping after each replacement. If some switches on the way aren't yours, stay at 1,500. It takes 6.1 times as many packets, and it works under every bridge.",
            expert="9,216 on every hop, hosts last, recheck on every swap. Otherwise 1,500."), whole=True, ms=28_000),
    ],
)
