"""The tour: one day in front of a lens, up to the click that nobody had to think of."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nobody-had-to-remember"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along the upper edge of a laptop's screen, to see who opens and shuts the camera's eye.",
            standard="Seven stops at a camera shutter that moves by itself, and at the two cases in which one has to know who moves it.", expert="Automated shutter: exposure, permission, override."),
    beats=[
        beat("the-eye", "The eye in the screen's edge", "A lens, and a day with three calls", ["lens", "day"], dict(
            novice="At the top is a camera's lens, drawn very large. Below is one working day, in cells of five minutes. The yellow parts are three calls. In all the rest nobody needs the camera.",
            standard="A lens above and a working day below. Three calls take 90 of its 480 minutes.", expert="Lens, and 90 of 480 min in calls."), ms=18_000),
        beat("two-who-may-move-it", "Two that may move the shutter", "Who may move the shutter", ["shutter", "permit", "call-program", "f9"], dict(
            novice="In front of the lens is a tiny shutter with a motor. A program can move it, if you have said yes to that once. And the key F9 can shut it, whatever a program says.",
            standard="The shutter obeys programs that have your permission, and the key F9, which is above all of them.", expert="Permitted apps, and the F9 override."), whole=True, ms=20_000),
        beat("bare-all-day", "Bare all day", "A laptop with nothing over the lens", ["lens", "light", "wasted"], dict(
            novice="Here is a laptop with no cover at all. The lens is bare all day, and most of the strip is orange. The light says that the camera is off. One has to believe it.",
            standard="With no cover the lens is bare for nothing for 390 minutes. That the camera is off is something one has to believe.", expert="390 min idle exposure."), whole=True, ms=18_000),
        beat("opened-once", "Opened once, and forgotten", "A slider, opened at ten and forgotten", ["hand", "shutter", "wasted"], dict(
            novice="A slider for a finger is better, for two hours. At ten it is opened for the first call. Then nobody thinks of it again, and the lens is bare until evening. On the next laptop the shutter has a motor. "
                   "A call is just ending there.",
            standard="A slider helps until the first call. Then it is forgotten, and 270 minutes are orange. Next comes the laptop whose shutter moves by itself, at the end of a call.",
            expert="Manual slider: 270 min idle exposure after first use. Next: automated."), whole=True, ms=28_000,
             question=question(L, dict(novice="On the laptop with SafeShutter the last call ends, and nobody touches anything. What happens to the lens?",
                                       standard="With SafeShutter, a call ends and nobody touches anything. What happens to the lens?", expert="Session ends, no user action: lens state?"),
                               [(dict(novice="It stays bare until somebody presses a key", standard="It stays bare until a key is pressed", expert="Exposed until F9"), False),
                                (dict(novice="The shutter closes by itself, because the program has let go of the camera", standard="The shutter closes by itself", expert="Shutter closes with the session"), True),
                                (dict(novice="It stays bare, and only the small light goes out", standard="Only the light goes out", expert="LED off, lens exposed"), False)],
                               dict(novice="The shutter follows the program: open while it uses the camera, shut when it lets go.", standard="The shutter follows the program for calls, and closes when it lets go of the camera.",
                                    expert="The shutter tracks the app's camera session."))),
        beat(SIGNATURE_STEP_ID, "Nobody had to remember", "SafeShutter, and the call is over", ["call-program", "permit", "shutter", "lens", "day"], dict(
            novice="The program lets go of the camera. There is a click, and the lens is covered. Look at the strip: yellow for the three calls, and green for all the rest. There is no orange left. Nobody has moved "
                   "anything, and nobody has thought of it. And it is no promise by a program. There is a piece of plastic in front of the lens, and you can see it.",
            standard="The call ends, the program lets go, and the shutter closes with a click. The strip is yellow in the calls and green everywhere else. Bare for nothing: zero minutes, and nobody had to do anything. "
                     "The lens is covered by a thing that one can see.",
            expert="Zero idle exposure with zero user action, and it's physical."), whole=True, ms=36_000),
        beat("it-does-not-ask", "It doesn't ask why", "Another program wants the camera", ["other-program", "permit", "shutter", "light"], dict(
            novice="Now another program turns the camera on, with no call. It has your permission from some time ago, and so the shutter opens for it too. Only the small light tells you. So look through the list of "
                   "programs that have your yes.",
            standard="Any program with permission opens the shutter, call or no call. The light is the only sign. Keep the list of permitted programs short.", expert="Permission is the trust boundary; LED is the only cue."),
             whole=True, ms=24_000),
        beat("the-last-word", "The key with the last word", "F9 is pressed in the morning and forgotten", ["f9", "shutter", "hand", "day"], dict(
            novice="If you want to be sure, press F9. Then the shutter stays shut, whatever a program wants. The blue parts are the price of forgetting that key: three calls in which the others see black. If you are "
                   "hardly ever in a call, a simple slider does as well, and you needn't pay for a motor.",
            standard="F9 keeps the shutter shut against every program. Forgotten, it makes three calls black, in blue. For somebody who is hardly ever on camera a simple slider does the same job.",
            expert="F9 is absolute and forgettable. For rare callers a manual slider is enough."), whole=True, ms=26_000),
    ],
)
