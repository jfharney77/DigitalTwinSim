"""The all-in-one's tour: up to the press of the button, and what does not cross over."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-press-and-it-is-yours"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk around a computer that can lend its screen to somebody else, to see what is lent and what isn't.",
            standard="Seven stops around the QB24250, from its ports to an afternoon when a visitor has its screen.", expert="QB24250: HDMI-in, source button, limits."),
    beats=[
        beat("one-body", "A computer behind its own glass", "A computer inside its own screen", ["aio", "screen", "computer"], dict(
            novice="This is an all-in-one. It looks like a monitor, and the whole computer is built in behind the glass. It keeps a desk tidy. It also ties the screen to one computer.",
            standard="The Dell Pro 24 All-in-One Plus, a desktop computer behind a 24-inch screen. The strip at the top will show who uses that screen, hour by hour.",
            expert="QB24250. Top strip: panel hours by source."), ms=20_000),
        beat("the-way-in", "A socket that points inwards", "One port that lets a picture in", ["hdmi-in", "video-out", "button", "switch"], dict(
            novice="Picture sockets nearly always send a picture out. The first one on this machine's back takes one in. A small button under the screen chooses between that and the computer inside.",
            standard="HDMI-in takes a picture from outside, of up to 1,920 x 1,080. A button on the bottom edge chooses which of the two the panel shows.",
            expert="HDMI-in 1.4 at 1080p, source toggle below the panel."), ms=20_000),
        beat("the-morning", "Five hours of its own", "The morning belongs to its own computer", ["screen", "computer", "own-keyboard", "day"], dict(
            novice="A receptionist works here from eight until one. Five squares of the day are yellow. In the afternoon nobody needs this computer.",
            standard="In the morning the screen shows its own computer, for five of the day's ten hours.", expert="5 of 10 h local."), whole=True, ms=18_000),
        beat("beside-a-dark-screen", "A visitor with a small screen", "An afternoon beside a dark screen", ["laptop-screen", "screen", "day"], dict(
            novice="A colleague comes with a laptop for the afternoon. Without a way in, the big screen stays dark and the colleague peers at the small one. In a moment we plug the laptop in "
                   "and press the button. Before that, a question.",
            standard="Without an input the visitor works beside a dark screen for four hours. Next, the same afternoon with a cable in the port and a press of the button.",
            expert="No input: 4 h on the laptop panel. Next, HDMI-in."), whole=True, ms=25_000,
             question=question(L, dict(novice="The laptop's picture is on the big screen. Someone types on the big machine's own keyboard. Where do the letters go?",
                                       standard="The all-in-one shows a laptop's picture. Someone types on the all-in-one's own keyboard. Where do the letters go?", expert="Guest video on the panel, local keyboard: which host gets the keys?"),
                               [(dict(novice="To the laptop, because that is what the screen shows", standard="To the laptop", expert="The guest"), False),
                                (dict(novice="To the computer inside, which can't be seen just now", standard="To the computer inside", expert="The local PC"), True),
                                (dict(novice="To both of them", standard="To both", expert="Both"), False)],
                               dict(novice="The cable carries a picture from the laptop to the screen and nothing the other way. The keyboard is still plugged into the machine it always belonged to.",
                                    standard="HDMI carries a picture one way. The keyboard hangs on the all-in-one's USB port, and that leads to the computer inside.", expert="Video in, no USB upstream."))),
        beat(SIGNATURE_STEP_ID, "One press, and it is yours", "One cable, one press", ["laptop", "hdmi-in", "switch", "screen", "button"], dict(
            novice="Here is one cable and one press. Follow the blue line from the laptop, through the socket, to the big screen. The visitor has it for four hours, and four squares of the day turn "
                   "blue. Now look at the yellow line at the lower left. The machine's own keyboard still leads to the computer inside. The picture was lent, and the keyboard was not.",
            standard="One HDMI cable and one press of the button. The laptop's picture, in blue, runs through HDMI-in to the panel, and four of the five dark hours are used. The yellow line at the lower left "
                     "has not moved: the machine's keyboard still leads to its own computer.",
            expert="HDMI in, one toggle: 4 h recovered. Local HID stays local."), whole=True, ms=36_000),
        beat("own-keys", "Bring your own keys", "The keyboard stays where it was", ["own-keyboard", "computer", "laptop-keys"], dict(
            novice="If the visitor types on the big keyboard, the letters land in a computer nobody can see. So the visitor uses the laptop's own keys. The camera and the touch screen stay behind "
                   "as well.",
            standard="Letters typed on the machine's keyboard go to the hidden computer. The visitor needs the laptop's keys, or a keyboard of its own. Touch and camera do not cross over either.",
            expert="No KVM function: guest needs its own HID, webcam and audio."), whole=True, ms=21_000),
        beat("plan-for-dark", "What nobody has written down", "If its computer fails, plan for dark", ["computer", "switch", "screen"], dict(
            novice="It would be good if the screen could go on for years after the computer behind it has died. Nobody at Dell says so, and on an older model it did not. If that is what you want, buy a "
                   "monitor and a small computer separately.",
            standard="Dell's pages don't say whether the input works when the computer inside can't start, and an owner of an older model found that it didn't. Anyone who counts on a long life for the screen "
                     "should buy a separate monitor.",
            expert="Host-down operation undocumented, reported failing on a 7460. For panel longevity buy a monitor."), whole=True, ms=25_000),
    ],
)
