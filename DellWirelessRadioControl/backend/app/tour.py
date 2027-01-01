"""The tour: a laptop with two ways in, a rule that looks at a cable, and a cable that leads nowhere."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "never-in-two-networks"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a day with one laptop, its cable and its radio.", standard="Seven stops between a cable and a radio, and a rule that lets only one of them work.", expert="Wireless Radio Control: policy, faults and blind spot."),
    beats=[
        beat("two-ways-in", "Two ways in", "Two ways into the network", ["laptop", "company", "airwaves"], dict(
            novice="In the middle is a laptop. From the left a cable reaches it, through a wall socket and a dock, from the company's network. On the right is everything it can reach by radio, and that includes the Wi-Fi of the café "
                   "downstairs.",
            standard="A laptop with a cable to the company's network on the left, and a radio for any Wi-Fi in reach on the right.",
            expert="LAN left, WLAN right."), ms=20_000),
        beat("beneath-windows", "A setting that few people know", "A setting beneath Windows", ["rule", "day"], dict(
            novice="Between the two, deep inside the laptop, is a setting that isn't in Windows. We will come to what it does. The strip at the bottom is a day of 480 minutes: desk, meetings, desk.",
            standard="Between the cable and the radio lies a setting in the BIOS. Below is a day of 480 minutes, from desk to meetings to desk.",
            expert="BIOS policy between LAN and WLAN; timeline below."), whole=True, ms=18_000),
        beat("one-foot-in-each", "One foot in each", "The radio is always on", ["lan", "radio", "airwaves", "day"], dict(
            novice="The setting is off. The cable is in, and the radio is on as well. Follow the orange line through the laptop: this is a path from the café into the company. Three quarters of the strip are orange too.",
            standard="With the setting off the laptop is in both networks for 360 of 480 minutes. The orange line is the path that leads through it.",
            expert="Dual-homed 75% of the day."), whole=True, ms=26_000,
             question=question(L, dict(novice="With the setting on, a guest in a hotel plugs in the cable on the desk. At once the laptop's Wi-Fi is gone. What happened?",
                                       standard="The setting is on. A guest plugs in the cable in a hotel room, and the Wi-Fi is gone. Why?", expert="Policy on, hotel cable in, WLAN gone. Cause?"),
                               [(dict(novice="The hotel has shut the laptop out", standard="The hotel blocked it", expert="Blocked by the AP"), False),
                                (dict(novice="The laptop turned off its own radio, because a cable is in", standard="The laptop turned off its own radio", expert="Firmware disabled the radio"), True),
                                (dict(novice="The cable disturbs the radio", standard="Interference from the cable", expert="RF interference"), False)],
                               dict(novice="The rule is as simple as a light in a refrigerator. A cable is in, so the radio goes off.", standard="A connected cable is all that the rule needs in order to turn the radio off.",
                                    expert="Wired connection detected, radios disabled."))),
        beat(SIGNATURE_STEP_ID, "Never in two networks", "Cable in, radio off", ["lan", "rule", "radio", "day"], dict(
            novice="The rule is on. It has seen the cable, and it holds the radio off. There is no orange anywhere. In the strip yellow is the cable and blue is the radio during the meetings, when the cable was out. The laptop changed from one to "
                   "the other and back, and its owner noticed nothing. That is the whole use of it: nobody has to think of it.",
            standard="The cable is in, and the rule keeps both radios off. Out comes the cable for the meetings, and the radio is back. 360 minutes on the cable, 120 on the radio, and none on both, without anybody doing anything.",
            expert="360/120/0. Enforced in firmware, no agent and no user action."), whole=True, ms=36_000),
        beat("it-overslept", "It overslept", "It slept, and the radio stayed on", ["rule", "radio", "day"], dict(
            novice="The afternoon is orange again. The laptop had slept for a moment with the cable in, and on one model with an old BIOS the radio was on when it woke up. The setting still says on, and nobody notices. Dell has put it right "
                   "with a new BIOS.",
            standard="After a hibernation at the dock, the rule wasn't obeyed any more: 180 minutes in two networks. Dell corrected this on the Dell Pro 14 Plus with BIOS 1.4.0.",
            expert="PB14255 wake-up fault, fixed in 1.4.0."), whole=True, ms=24_000),
        beat("leads-nowhere", "A cable that leads nowhere", "A cable that leads nowhere", ["socket", "rule", "radio", "airwaves", "day"], dict(
            novice="The cable ends in a box that nobody has joined to anything. The rule sees a cable and holds the radio off. There is good Wi-Fi in the room, and the laptop sits there without any network for an hour. Whoever knows the rule "
                   "pulls out the cable. Whoever doesn't calls for help. Try under the map how your own day would come out.",
            standard="The cable is connected to something that isn't connected to anything. The radio is off all the same, and the laptop is in no network for 60 minutes. The cure is to pull the cable out, if one knows the rule.",
            expert="No reachability check: link without a network means offline. Unplug."), whole=True, ms=30_000),
    ],
)
