"""The KB740's tour: up to the moment when hands and eyes part, and what it takes to be safe from it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "hands-and-eyes-apart"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short morning with one keyboard and three computers, to see where the words go.",
            standard="Seven stops at a desk with three screens and one keyboard, up to the moment when it writes on the wrong one.", expert="KB740: shared input across three hosts."),
    beats=[
        beat("one-for-three", "One keyboard, three screens", "One keyboard in front of three screens", ["keyboard", "pc", "laptop", "tablet"], dict(
            novice="This is a desk seen from above, drawn as blocks. There are three computers at the back and one small keyboard in front. The keyboard has been introduced to all three, "
                   "one with a small plug and two by radio.",
            standard="A desk from above: a PC, a laptop and a tablet, and one KB740 in front of them. It is paired with all three, by a USB receiver and twice by Bluetooth.",
            expert="Three hosts, one KB740."), ms=20_000),
        beat("the-key-and-the-lights", "One key moves it on", "A key to change, and three lights", ["change-key", "lights"], dict(
            novice="This is the key that moves the keyboard to the next computer. Beside it are three tiny lights, one for each. The right one comes on for a moment and then goes out.",
            standard="The change key moves on to the next device. One of three small lights says which, and then it goes out again.",
            expert="Mode key and three transient LEDs."), ms=20_000),
        beat("both-on-the-pc", "Eyes and hands on the same screen", "Ten lines on the PC", ["eyes", "pc", "receiver", "keyboard"], dict(
            novice="Two things point at the PC. The blue arrow is where the person looks, and the yellow line is where the text goes. While both end at one screen, all is well.",
            standard="Blue shows where the eyes are, yellow where the text goes. Both end at the PC, and ten lines are where they belong.",
            expert="Gaze and focus agree: 10 of 10."), whole=True, ms=20_000),
        beat("the-same-hands", "One press, another computer", "One key, and the laptop has the hands", ["eyes", "laptop", "bluetooth-1", "keyboard"], dict(
            novice="One press, and the same hands write on the laptop. Nothing was moved or plugged in. This is what the keyboard is for.",
            standard="One press, and the same keys write on the laptop. That is the gain: three machines, and the desk space of one keyboard.",
            expert="Host 2 selected, 10 of 10."), whole=True, ms=26_000,
             question=question(L, dict(novice="The keyboard is connected to the laptop. A message comes up on the tablet, and you look at it and start to type. Where do the words go?",
                                       standard="The keyboard is connected to the laptop. You look at the tablet and type. Where do the words go?", expert="Host 2 active, user facing host 3: where does input go?"),
                               [(dict(novice="To the tablet, because the message there is waiting for an answer", standard="To the tablet, where a message is open", expert="Host 3, it has the open prompt"), False),
                                (dict(novice="To the laptop, because nobody pressed the key", standard="To the laptop", expert="Host 2, unchanged"), True),
                                (dict(novice="To both, because the keyboard knows them both", standard="To both, since both are paired", expert="Both paired hosts"), False)],
                               dict(novice="Only the key changes the computer. The keyboard can't see where you look or what is on the screens.",
                                    standard="Only the change key moves it. Being paired with a device is not the same as writing on it.", expert="The mode key is the only selector."))),
        beat(SIGNATURE_STEP_ID, "The hands and the eyes part", "The eyes move on, and the hands don't", ["eyes", "laptop", "tablet", "keyboard"], dict(
            novice="Now look at the two lines. The blue arrow has gone over to the tablet, and the yellow line still ends at the laptop. Six lines fly past the eyes and land on the "
                   "screen beside them, in orange. The keyboard isn't broken. Nobody told it that the eyes had moved on.",
            standard="The blue arrow has moved to the tablet, and the yellow line has stayed with the laptop. Six lines land there, in whatever was open. With three keyboards the hands "
                     "would have had to move too. Here nothing reminds them.",
            expert="Gaze on 3, focus on 2: 6 lines misdirected, no feedback at the hands."), whole=True, ms=36_000),
        beat("what-it-costs", "Six lines to clear away", "Noticed after six lines", ["tablet", "laptop"], dict(
            novice="The tablet stays empty, and so it is noticed. The key is pressed, and the rest arrives. But the six orange lines have to be found and taken out, and if they went into a chat, "
                   "somebody has already read them.",
            standard="It shows because the tablet stays empty. Four lines are saved. The other six take about a minute each to clear away, if nobody has read them.",
            expert="Recovery about 1 min a line; a sent message can't be recovered."), whole=True, ms=22_000),
        beat("three-keyboards", "The way to be safe, and its price", "The same morning with three keyboards", ["desk", "pc", "laptop", "tablet"], dict(
            novice="With a keyboard for every screen this can't happen. It takes three times the space, as the bar at the bottom shows. If you share one, make a habit of looking up after the first word. "
                   "Try it in the panel under the map on the first page.",
            standard="A keyboard for each screen makes the mistake impossible and takes three times the desk. If you share one, looking up after the first line saves most of the damage. "
                     "The panel under the map shows how much.",
            expert="One per host removes the failure at 3× footprint. Otherwise shorten the time to notice."), whole=True, ms=26_000),
    ],
)
