"""The tour: to a dark screen with a live cable, and the cure that empties a battery."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "dark-is-not-off"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk around a monitor in the evening, to find out what its button really turns off.",
            standard="Seven stops at a USB-C monitor: one power supply, two ways out, and a button for one of them.", expert="Panel off against port off, metered."),
    beats=[
        beat("a-lamp", "A lamp, and its label", "A lamp with a picture in front", ["lamp", "label", "meter"], dict(
            novice="This is a monitor, seen from behind, with the lid off. At the top right of it is the lamp that lights the picture. It needs 26 watts. The label says that the monitor needs 0.3 watts when it is off.",
            standard="A monitor with its back open. The picture needs 26 W, and the label promises 0.3 W when it is off.", expert="P2724DEB: 26 W on, 0.3 W off."), ms=20_000),
        beat("one-cable", "One cable for everything", "One cable that does everything", ["supply", "lamp", "socket", "laptop"], dict(
            novice="But the same power supply has a second way out, in blue. It leads through the cable to the laptop and charges it. That is why this monitor can draw up to 210 watts.",
            standard="The power supply has two ways out: one to the lamp, and one through the USB-C cable to the laptop. That is what the 210 W on the label are for.", expert="Second load: USB-C power delivery. 210 W max."), whole=True, ms=20_000),
        beat("empty-cable", "An evening like on the label", "The monitor from the label", ["button", "meter", "hours"], dict(
            novice="With nothing on the cable, the evening is simple. Somebody presses the button, the lamp goes out, and the meter all but stops. Eight squares are yellow, and the other sixteen are grey.",
            standard="With nothing on the cable the label is right. After the button the meter shows 0.3 W, for sixteen hours.", expert="No load: 0.3 W for 16 h."), whole=True, ms=20_000),
        beat("the-meter-runs", "The next evening", "A laptop by day, taken home at six", ["meter", "button", "label"], dict(
            novice="Another evening, and it is after work. The button has been pressed, and the screen is black. Somebody walks past with a small meter, puts it between the plug and the wall, and reads 15 watts.",
            standard="Another evening. The button has been pressed, the screen is black, and a meter at the wall reads 15 W, fifty times what the label says.", expert="Next evening: panel off, 15 W at the wall against 0.3 W rated."), whole=True, ms=24_000,
             question=question(L, dict(novice="The label says 0.3 watts when the monitor is off. It is off, and the meter shows 15. Is something broken?", standard="The label says 0.3 W when off. The monitor is off, and the meter shows 15. Is it broken?",
                                       expert="Rated 0.3 W off, measured 15 W. Fault?"),
                               [(dict(novice="Yes, a monitor that is off must not draw that much", standard="Yes, it should be exchanged", expert="Yes, RMA"), False),
                                (dict(novice="No, it is feeding a laptop that hangs on its cable", standard="No, it is feeding the laptop on its cable", expert="No, the USB-C port is loaded"), True),
                                (dict(novice="No, such a cheap meter is simply wrong", standard="No, the meter is wrong", expert="No, meter error at low load"), False)],
                               dict(novice="The button turned off the lamp. This time a laptop was left on the cable, and it is being charged.", standard="The button ends the picture. A laptop was left on the cable, and the power supply goes on feeding it.",
                                    expert="Panel is off; 15 W is the laptop."))),
        beat(SIGNATURE_STEP_ID, "Dark isn't off", "The laptop stays on the cable, awake", ["supply", "socket", "laptop", "meter", "hours"], dict(
            novice="The lamp is out, and the blue way is still open. From the wall through the monitor into the laptop, 15 watts, all night long. Sixteen dark hours, and all of them are blue. In the morning the meter has counted 693, and the day "
                   "before it was 453. The screen was as black on both evenings.",
            standard="The picture is gone, and the second way is open. The laptop is awake on the cable and takes 15 W for sixteen hours. The day costs 693 Wh and not 453, and the screen looks the same. Dark is a property of the lamp.",
            expert="Port live in off mode: 15.3 W for 16 h, 693 against 453 Wh."), whole=True, ms=36_000),
        beat("the-simple-cure", "The simple cure", "The line in the menu turned off", ["menu", "socket", "laptop", "battery"], dict(
            novice="There is a line in the menu that cuts the blue way as well. Now the evening is as dark as it looks. But the laptop is still awake, and it drinks up its battery. After four hours it is empty, and in the morning it won't start.",
            standard="The line in the menu cuts the cable too. The meter is quiet, and the laptop, still awake, is empty after four hours. Saving at the monitor is paid for by the battery.", expert="Off in Off Mode: 453 Wh, battery flat after 4 h."), whole=True, ms=26_000),
        beat("the-other-end", "Look at the other end of the cable", "Charging on, and the laptop shut down", ["laptop", "socket", "battery"], dict(
            novice="What helps is at the other end. Shut down the laptop, or let it sleep. Then the cable may stay live all night, and hardly anything flows. The battery is full in the morning. Before you change anything, look up how your own "
                   "monitor is set.",
            standard="Shut down the laptop or let it sleep, and the live cable does no harm: 453 Wh and a full battery. Look up how your own monitor is set, since Dell's pages don't say how it is delivered.",
            expert="Fix the laptop's night state; leave the port on. Check the OSD default yourself."), whole=True, ms=24_000),
    ],
)
