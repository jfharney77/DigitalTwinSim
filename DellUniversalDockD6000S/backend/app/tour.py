"""The dock's tour: up to the step where one letter is sent and the rest of the picture stays where it is."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "only-what-moved"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a dock that brings three screens to any laptop through a plug made for memory sticks.",
            standard="Seven stops through the D6000S, which gets its pictures as small parcels of data and not from the graphics chip.", expert="D6000S: display over USB data."),
    beats=[
        beat("the-wrong-socket", "Pictures through the wrong socket", "A screen without the graphics chip", ["gpu", "usb", "chip"], dict(
            novice="On the left is a laptop, in the middle the dock, on the right three screens. They are joined by a plain USB cable. The graphics chip, which makes the laptop's pictures, has no line "
                   "to it. So how do the pictures get across?",
            standard="Laptop, dock, three screens, and between them an ordinary USB cable. The graphics chip has no line out, which is why any laptop will do. The picture has to come another way.",
            expert="No GPU output in the path. Any USB host works."), ms=22_000),
        beat("a-copy", "A copy lives in the dock", "The dock is given one whole picture", ["copy", "chip", "screen-1", "screen-2", "screen-3"], dict(
            novice="A program on the laptop sends one whole picture, and the dock keeps it. From then on the dock shows it to the screens by itself, again and again, without asking the laptop.",
            standard="The driver sends the picture whole, once, and the dock keeps a copy. It refreshes the screens from that copy by itself.",
            expert="Full frame once, then dock-side scan-out."), whole=True),
        beat("a-quiet-page", "Reading costs nothing", "A finished page, and nothing moves", ["picture", "copy", "need", "screen-1"], dict(
            novice="While you read, nothing travels at all. Now think of what comes next: you start to type. A large screen like this shows nearly five hundred million points in a second.",
            standard="On a still page nothing is sent. Next, somebody types on a 4K screen that shows 497.7 million points a second.",
            expert="Static: zero traffic. Next: typing on a 4K60 head, 497.7 Mpx/s."), whole=True, ms=26_000,
             question=question(L, dict(novice="You type a sentence. How many of those points have to be sent to the dock?", standard="While you type, how much of the 497.7 million points a second is sent?",
                                       expert="Typing: what share of the pixels goes over USB?"),
                               [(dict(novice="All of them, because the screen is painted anew sixty times a second", standard="All of it, sixty times a second", expert="All"), False),
                                (dict(novice="About a quarter, for the window you are typing in", standard="About a quarter", expert="The window: a quarter"), False),
                                (dict(novice="About one in a thousand, for the patch around each new letter", standard="About one in a thousand", expert="About 0.1%"), True)],
                               dict(novice="Only the patch around each letter is new. The dock has all the rest and paints it by itself.",
                                    standard="Each stroke repaints a small patch. Everything else is in the dock's copy already.", expert="Dirty patches only; the rest is in the dock's framebuffer."))),
        beat(SIGNATURE_STEP_ID, "Only what moved", "Somebody types", ["picture", "driver", "cpu", "copy"], dict(
            novice="Find the one yellow square on the left. That is where the letter appeared. The program picks it out, the processor squeezes it, and it goes through the cable as a tiny parcel. In the "
                   "dock the same square turns yellow: the patch is set in. Everything blue has stayed where it was. That is how three large screens fit through a small plug.",
            standard="One yellow cell on the left, the same cell in the dock. The driver sends the patch and the dock sets it into its copy. That is 0.5 of 497.7 million points, and the meter in the "
                     "middle hardly shows it. This is how three screens fit through a USB plug.",
            expert="One dirty tile, encoded, sent, blitted. 0.1% of the pixels, 0.012 Gb/s raw."), whole=True, ms=36_000),
        beat("a-film", "A corner that never rests", "A film in a quarter of the screen", ["picture", "need", "copy"], dict(
            novice="A film in one corner is a different matter. That corner is new 24 times a second. There is still room in the cable, but the processor is now always at it.",
            standard="A film in a quarter of the screen needs a quarter of the cable before squeezing. It works, and it keeps the processor busy.",
            expert="FHD24: 1.2 Gb/s raw, continuous encode."), whole=True, ms=20_000),
        beat("everything-moves", "When everything moves", "A long page is scrolled fast", ["picture", "cpu", "need", "screen-1"], dict(
            novice="Scroll fast, and all the squares are yellow. The meter is full, and more than full: it would take more than twice what the cable can carry. Now the processor has to squeeze hard, sixty "
                   "times a second. For games or for cutting films this is the wrong box.",
            standard="Now every point is new: 11.9 Gb/s for a cable of 5. The processor must squeeze it all, sixty times a second. For films, drawing or games, take a dock that lets the graphics chip "
                     "through.",
            expert="11.9 into 5 Gb/s, on the CPU. Wrong tool for motion."), whole=True),
        beat("no-driver", "And without the driver", "The laptop starts again", ["driver", "copy", "screen-1", "screen-2", "screen-3"], dict(
            novice="And when the laptop starts, the program isn't running yet. Nobody sends anything, and the screens stay black until the system is up. Try your own desk under the map on the first "
                   "page.",
            standard="Until the operating system has loaded the driver, the dock has nothing to show. A guest who may not install it sees nothing either. Try your own desk under the map on the first "
                     "page.",
            expert="No driver, no video: pre-boot and locked-down guests."), whole=True),
    ],
)
