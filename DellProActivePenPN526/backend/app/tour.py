"""The PN526's tour: three pens and thirty laptops, up to the pen that every screen notices."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-pen-every-screen"
_ALL = ["laptops-aes", "laptops-mpp", "laptops-usi"]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a laptop pen, to find out why a good pen can do nothing at all on a good laptop.",
            standard="Seven stops with three pens and thirty laptops, up to the pen that all of them notice.", expert="PN526: protocol coverage across a mixed fleet."),
    beats=[
        beat("the-whole-pen", "A pen without ink", "The tip sends a signal", ["pen"], dict(
            novice="Along the top lies a laptop pen, cut open. There is a battery at one end, and at the other a tip that sends out a weak signal. Under it are thirty laptops of three kinds. The pen will "
                   "leave a line only where a screen notices the signal.",
            standard="The pen lies along the top, cut open: tip on the left, battery on the right. Below are thirty laptops in three groups. The pen marks a screen only by its signal.",
            expert="Pen on top, fleet below. No ink, only a transmitter."), ms=20_000),
        beat("a-screen-listens", "Each screen listens for one kind", "A screen listens for one kind", ["glass-aes", "glass-mpp", "glass-usi", *_ALL], dict(
            novice="Each group of laptops has a listening layer behind its glass. It is made for one kind of signal, and that cannot be changed later. In between, in the middle row, are the five kinds "
                   "there are in this story.",
            standard="The touch layer of each group detects one kind of signal: AES, MPP or USI. The middle row shows the five kinds this story knows.",
            expert="One digitizer protocol per group. Row two: the five protocols."), whole=True, ms=24_000),
        beat("the-first-pen", "Eighteen laptops say nothing", "A pen that knows AES", ["sig-aes1", "sig-aes2", *_ALL], dict(
            novice="The first pen writes on the green dozen. On the orange laptops there is no line and no message. Whoever sits there thinks that the pen or the laptop is broken, and both are fine.",
            standard="A pen for AES writes on 12 laptops. The other 18 give no line and no error, which is why this is so often taken for a broken pen.",
            expert="12 of 30. The mismatch is silent."), whole=True),
        beat("still-twelve", "A better pen changes nothing yet", "A pen for two kinds, out of its box", ["signal-board", "sig-mpp", "laptops-mpp"], dict(
            novice="This pen knows two kinds. The blue box in the middle row reads idle: the pen knows it and is not sending it. It left the factory set to the first kind, so the count is still twelve.",
            standard="The older PN579X knows MPP too, in blue, but it comes set to AES. The count stays at 12 until somebody changes it.",
            expert="PN579X boots in AES. MPP known, idle."), whole=True, ms=20_000),
        beat("two-seconds", "Two buttons, two seconds", "Both buttons, held for two seconds", ["button-low", "button-high", "laptops-mpp", "laptops-usi"], dict(
            novice="Holding both buttons for two seconds changes the pen over, and the second dozen turns green. The six Chromebooks on the right are still orange.",
            standard="With both buttons held for two seconds the PN579X changes to MPP, and 24 laptops write. Six Chromebooks are left.",
            expert="Toggled to MPP: 24 of 30. Six USI left."), whole=True,
             question=question(L, dict(novice="What would make a pen write on the six Chromebooks?", standard="What do the six Chromebooks need?", expert="Fix for the six USI units?"),
                               [(dict(novice="Holding the buttons down again, for longer", standard="Another press of both buttons", expert="A second toggle"), False),
                                (dict(novice="A fresh battery, so that the signal is stronger", standard="A new battery", expert="More power"), False),
                                (dict(novice="A pen that can send the kind they listen for", standard="A pen that knows USI", expert="A USI-capable pen"), True)],
                               dict(novice="This pen knows two kinds, and theirs is a third. A stronger signal of the wrong kind is still the wrong kind.",
                                    standard="The PN579X knows AES and MPP. The Chromebooks listen for USI, and neither buttons nor batteries can add a kind.",
                                    expert="No USI in the PN579X. Only another pen helps."))),
        beat(SIGNATURE_STEP_ID, "One pen, and every screen notices it", "One pen, and every screen notices it", ["pen", "signal-board", *_ALL], dict(
            novice="Here is the PN526. It can send all five kinds, and every laptop finds its own among them. All thirty are green. Nobody has to know what the laptop in front of them listens for, "
                   "and nobody has to call the help desk. The laptops have not changed. Each still listens for one kind only.",
            standard="The PN526 sends five kinds, and all 30 laptops notice it. The screens are as they were, each with one kind. The pen has learned all of them, so nobody needs to know "
                     "which laptop is which.",
            expert="Five protocols in the pen, one per digitizer: 30 of 30, no pairing of pens to laptops."), whole=True, ms=36_000),
        beat("nine-months", "What it costs", "Nine months later", ["battery", "months", "laptops-mpp"], dict(
            novice="Nine months on, the middle dozen is orange again. On their kind of signal a battery lasts up to eight months, against twelve on the others. The pens are empty, and as before no "
                   "screen says so. Keep a drawer of AAAA batteries, and if all your laptops are of one kind, buy a pen for that kind.",
            standard="On MPP a battery lasts up to 8 months, against 12. In month nine those 12 pens are empty, again without a message. A drawer of AAAA batteries is part of the purchase, and an "
                     "office with one kind of laptop doesn't need this pen.",
            expert="8 against 12 months on MPP: 18 of 30 in month 9. Uniform fleet: buy single-protocol."), whole=True, ms=28_000),
    ],
)
