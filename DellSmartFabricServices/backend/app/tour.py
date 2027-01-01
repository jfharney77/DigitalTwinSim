"""The tour: switches that need nobody, until somebody needs something from them."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nothing-typed-today"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a rack whose network sets itself up, and past the one device that it doesn't understand.",
            standard="Eight stops at two switches that make their own settings, and at what that costs.", expert="SFS: automation, CLI subset, exit."),
    beats=[
        beat("one-rack", "A rack with two switches", "Two switches and eight servers", ["switch-1", "switch-2", "servers"], dict(
            novice="At the bottom are eight servers in a rack. Above them are two switches, the boxes that all the network cables go into. Each server is plugged into both, in case one fails.",
            standard="Eight servers, each connected to both switches of the rack.",
            expert="8 nodes, dual-homed to a leaf pair."), ms=16_000),
        beat("five-hundred", "Five hundred small things", "What has to be set", ["settings"], dict(
            novice="Before data can flow, the switches must be told a great many small things. In this example it is 500. They are the squares at the top, five to a square. Nothing has been set yet, so all of them are dark.",
            standard="The rack needs 500 settings in this example, five to a square. None has been made yet.",
            expert="500 settings assumed, none made."), whole=True, ms=16_000),
        beat("by-hand", "The ordinary way", "Set up by hand", ["person", "settings"], dict(
            novice="This is how it is usually done. A person types all of them, and every square turns blue. It takes a day, and it is easy to get one wrong.",
            standard="In ordinary mode a person types all 500, in blue. All commands work.",
            expert="Full Switch mode: 500 typed."), whole=True, ms=16_000),
        beat("by-themselves", "The switches do it", "The same rack sets itself up", ["switch-1", "switch-2", "settings", "mode"], dict(
            novice="Now the switches are told, with one command each, to do it themselves. They find each other and look at who is plugged in. Yellow squares are settings they have made: 495 of 500. One square is blue, the five that a "
                   "person had to type. Weeks later a server breaks, and a new one is plugged in at the same place.",
            standard="One command on each switch, and they make 495 of the 500 settings, in yellow. Five were typed. In March a server fails, and a new one is plugged in at the same place.",
            expert="SFS on: 495 automated, 5 typed. Then a node is replaced."), whole=True, ms=26_000,
             question=question(L, dict(novice="How many settings does somebody have to type for the new server?", standard="How many settings are typed for the replacement?", expert="Keystrokes for the new node?"),
                               [(dict(novice="About 60, its share of the 500", standard="About 60, an eighth of 500", expert="About 60"), False),
                                (dict(novice="Five, the same as on the first day", standard="Five, as on the first day", expert="5 again"), False),
                                (dict(novice="None, because the switches notice it", standard="None", expert="0"), True)],
                               dict(novice="The new server says on the cable what it is. The switches know that kind and set its sockets. The five from the first day are still there and needn't be typed again.",
                                    standard="The switches recognise the server on the cable and set its ports themselves. The five typed settings belong to the switches and stay.", expert="Discovered over LLDP, onboarded automatically."))),
        beat(SIGNATURE_STEP_ID, "Nothing typed today", "A server is replaced, and nobody types", ["servers", "person", "switch-1", "switch-2"], dict(
            novice="The yellow square among the servers is the new one. It was carried in, screwed down and plugged in. The switches saw it, knew what it was and gave it the settings of the old one. Look at the person at the top left: nothing "
                   "typed today. Nobody who knows about networks had to come in. That is what these switches are bought for.",
            standard="The new server was recognised at the cable and has the settings of the old one. The person at the top left typed nothing today, and the settings above are as they were. Whoever carries a server can replace one.",
            expert="Node swapped, discovered, onboarded. 495 / 5 / 0 unchanged, zero typed."), whole=True, ms=36_000),
        beat("five-that-dont-fit", "Something nobody has foreseen", "An old device wants something else", ["old-device", "commands", "settings"], dict(
            novice="At the bottom right an old telephone system is connected. It needs five settings of its own. A person would type them in a minute, but in this mode only a short list of commands works, and these aren't on it. The square "
                   "turns orange. The switches do nearly everything, and the last little bit nobody can do.",
            standard="An old telephone system needs five settings that aren't on the short list of commands. Nobody can make them while the mode is on. One square turns orange.",
            expert="Legacy device outside the SFS model: 5 settings unsupported."), whole=True),
        beat("the-lever", "The way back is steep", "Back to ordinary mode", ["lever", "settings", "person"], dict(
            novice="The lever at the bottom left turns the mode off. Every command works again. But all the yellow squares are gone, because the settings were deleted, and a person has typed all 500 again. That is a high price for five.",
            standard="Turning the mode off brings all commands back and deletes every setting. All 500 have been typed again, for the sake of five.",
            expert="Exit is destructive: 500 typed to gain 5."), whole=True, ms=20_000),
        beat("a-switch-of-its-own", "The cheaper way out", "A small switch of its own", ["own-switch", "old-device", "settings"], dict(
            novice="It is easier to leave the rack alone and give the old device a small switch of its own. Its five settings are typed there. If you have one odd device, do this. If you have dozens, stay with ordinary switches. Try your own "
                   "numbers under the map on the first page.",
            standard="The old device gets a small ordinary switch, and its five settings are typed there. That works for one odd device or two. A network full of them should stay in ordinary mode.",
            expert="Isolate the exception behind a small switch. Many exceptions: stay in Full Switch mode."), whole=True, ms=22_000),
    ],
)
