"""What the SP325 speakerphone twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Dell's figures, in meters.
CABLE_M = 0.75
REACH_M = 2.5
#: The circle in which a voice still comes over well. Illustrative.
NEAR_M = 1.5
#: The room. Illustrative: chairs every 0.9 m from 0.5 m on, a table 1.2 m deep,
#: heads 0.2 m behind its edge, the laptop 0.3 m from the edge.
FIRST_SEAT_M = 0.5
SEAT_STEP_M = 0.9
TABLE_DEPTH_M = 1.2
HEAD_BEHIND_M = 0.2
LAPTOP_FROM_EDGE_M = 0.3
SEATS_A_SIDE = 5

_READ = "2026-12-30"
_SHEET = ("Dell Pro Wired Speakerphone SP325, data sheet, copy at Bechtle",
          "https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/261a53e948c148bcafc549c2b42b9edc/speakerphone-dell-pro-filaire-sp325-fiche-technique-1")
_UK = ("Dell UK shop, Dell Pro 3 Wired Speakerphone SP325", "https://www.dell.com/en-uk/shop/dell-pro-wired-speakerphone-sp325/apd/520-bbmp/audio")
_SG = ("Dell Singapore shop, Dell Pro 3 Wired Speakerphone SP325", "https://www.dell.com/en-sg/shop/dell-pro-wired-speakerphone-sp325/apd/520-bbmm/audio")
_CDW = ("CDW, Dell Pro SP325 speakerphone", "https://www.cdw.com/product/dell-pro-sp325-speakerphone-usb-c/8457235")

FACTS = [
    from_other("Dell's data sheet: a cable of 75 cm with a USB-C plug, and an adapter for USB-A in the box. No battery and no Bluetooth.", *_SHEET, _READ),
    from_other("Four microphones that listen in all directions, \"up to 2.5m\".", *_SHEET, _READ),
    from_other("125 mm across, 39 mm deep, about 295 g, protected against dust and splashes (IP64). One 60 mm loudspeaker. Certified for Microsoft Teams and Zoom. Three years of warranty.", *_SHEET, _READ),
    from_dell("Dell's UK shop lists it as \"Dell Pro 3 Wired Speakerphone\", with a wired USB-C link, a cable of 750 mm and nothing about a battery. Read in a copy from 2026-11-02.", *_UK, _READ),
    from_dell("Dell's shop in Singapore still offered it on 2026-12-21, and no page says that it is being withdrawn. The US shop's old address for it now leads to other devices.", *_SG, _READ),
    from_other("A US dealer asks $157.99. The page gives no date.", *_CDW, _READ),
    worked_out("The laptop lies 30 cm from the table's edge and the speakerphone on the middle line, 30 cm further in. Of the cable's 75 cm that leaves just under 69 along the table."),
    worked_out("From the first seat, 0.5 m from the end, the speakerphone gets to 1.19 m. The last seats are at 4.1 m, and their heads are 3.0 m away from it. From the middle seat the furthest head is 1.97 m away."),
    illustrative("A table of 4.6 by 1.2 m with five seats on each long side, heads 20 cm behind the edge, and an inner circle of 1.5 m in which voices still come over well. In a room that echoes that circle is "
                 "much smaller. The twin of the wireless model, the SL525, works it out."),
    illustrative("That nobody had charged the wireless model, and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellSpeakerphoneSP325.md, and why.
CHANGES = [
    "The signature beat is the step in which the two change seats and not the last one, because the answer to the tour's question has to be the signature step. The last step says that it is so every day.",
    "Moving the laptop by a single chair already brings everyone within 2.5 m. The spec doesn't mention it, and the twin says so beside the middle seat.",
    "The shop price in Canada is left out. That page now shows other devices, and so does the US one. The twin gives a US dealer's price.",
    "Whether a longer USB cable works, and whether Dell supports it, is still open. No page says anything about it.",
    "The table's length is drawn to scale. Its depth, the laptop and the speakerphone are not.",
]
