"""What the AW3226Q twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: How often each screen can show a new picture in one second.
THIS_HZ = 165
FAST_HZ = 240
BEYOND = FAST_HZ - THIS_HZ

#: What Dell's shop asked on the day it was read, in dollars.
THIS_PRICE = 649.99
FAST_PRICE = 999.99

WIDE, TALL = 3840, 2160
DOTS = WIDE * TALL

#: New pictures a second in each of the story's five evenings.
DESK = 60
HEAVY = 40
HELPED = 110
LIGHT = 240
FILM = 24

_LIST = ("Dell, best 4K gaming monitors", "https://www.dell.com/en-us/lp/best-4k-gaming-monitors")
_FAST = ("Dell shop, Alienware 32 4K QD-OLED AW3225QF",
         "https://www.dell.com/en-us/shop/computer-monitors/apd/alienware-32-4k-qd-oled-gaming-monitor/aw3225qf_monitor/-")
_SHEET = ("Dell's AW3226Q fact sheet, copy at mobiFlip", "https://www.mobiflip.de/wp-content/uploads/2026/09/aw3226q-fact-spec-sheet.pdf")
_PCWORLD = ("PCWorld, Alienware AW3226Q review", "https://www.pcworld.com/article/3261900/alienware-aw3226q-review.html")
_TOMS = ("Tom's Hardware, GeForce RTX 5080 review, 4K results", "https://www.tomshardware.com/pc-components/gpus/nvidia-geforce-rtx-5080-review/4")
_LANOC = ("LanOC, RTX 5080 Founders Edition review", "https://lanoc.org/review/video-cards/nvidia-rtx-5080-founders-edition?start=5")
_DP = ("Tom's Hardware, DisplayPort vs. HDMI", "https://www.tomshardware.com/features/displayport-vs-hdmi-better-for-gaming")
_DLSS = ("TechSpot, DLSS 3 examined", "https://www.techspot.com/article/2546-dlss-3/")

FACTS = [
    from_dell("The AW3226Q is listed at 31.5 inches, 165 Hz and $649.99, with an estimated value of $699.99.", *_LIST, "2026-12-30"),
    from_dell("Dell's own faster 32-inch screen, the AW3225QF: 3840 x 2160 at 240 Hz over HDMI 2.1 or DisplayPort 1.4, $999.99, three years of cover "
              "with burn-in included.", *_FAST, "2026-12-30"),
    from_other("3840 x 2160, up to 165 Hz, 0.03 ms from grey to grey, 250 cd/m² in normal use and 1,000 at the peak on 3% of the picture. Two HDMI 2.1 "
               "sockets and one DisplayPort 1.4. Three years of cover, burn-in included.", *_SHEET, "2026-12-30"),
    from_other("The reviewer finds 165 Hz slower than a 240 Hz OLED seen the same week and says that the difference can be seen. For most people "
               "165 Hz is called fantastic, and competitive players are sent to faster screens. Text is crisp, and there are no speakers. The $350 Alienware AW2726DM, with fewer dots, also reaches 240 Hz.", *_PCWORLD, "2026-12-30"),
    from_other("On a GeForce RTX 5080, Black Myth: Wukong and Final Fantasy XVI \"both land around the 40 FPS mark at native 4K\". They are the two "
               "slowest of 16 games.", *_TOMS, "2026-12-30"),
    from_other("Over another reviewer's set of games the same card averaged 162.8 pictures a second at 4K, just under what this screen can show.", *_LANOC, "2026-12-30"),
    worked_out("240 less 165 is 75 places a second, 31% of the faster screen's, that this one doesn't have. The price is $350 lower."),
    worked_out("A new picture needs 6.1 ms to be drawn down the screen at 165 Hz and 4.2 ms at 240 Hz. So the faster screen finishes even a slow "
               "game's picture 1.9 ms sooner."),
    worked_out("3840 times 2160 is 8,294,400 dots. With 30 bits a dot and 165 pictures a second that is 41 Gb/s, before the pauses between pictures."),
    from_other("DisplayPort 1.4 carries up to 25.92 Gb/s of data. It can also compress the picture.", *_DP, "2026-12-31"),
    worked_out("41 Gb/s don't fit into 25.92, so over that socket the full picture has to be compressed."),
    from_other("DLSS 3 makes its pictures \"without game engine input\", and the wait between hand and picture grows. So the pictures in between don't react to the hand.", *_DLSS, "2026-12-31"),
    illustrative("60 new pictures a second at the desk, 110 in the heavy game with the card's help, and 240 in the light one. The film has 24. The two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellAlienwareAW3226Q.md, and why.
CHANGES = [
    "The spec compared the screen with a 240 Hz kind and named none. Dell sells one in the same size, the AW3225QF, so that is the screen beside it here.",
    "The price is $649.99, as Dell's shop had it on 2026-12-30, and not the $699 of the review.",
    "The film strip became two grids with the same rows, one for each screen, so that the same 40 pictures can be seen on both.",
    "Which games run above 165 pictures a second at this size stays open. The charts of the reviews could not be read, only one average of 162.8.",
]
