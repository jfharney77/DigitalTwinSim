"""What the Pro Precision 5 16S twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Battery size in watt-hours, and measured minutes of office work.
SMALL_WH, SMALL_MIN = 70, 24 * 60 + 43
BIG_WH, BIG_MIN = 96, 11 * 60 + 43
AMD_MIN = 15 * 60 + 5
#: Blender's Monster scene on graphics, in samples a minute.
SMALL_SPEED, BIG_SPEED, AMD_SPEED = 572.84, 1555.53, 123.00
#: The scene of the evening, in minutes on the bigger laptop.
SCENE_MIN = 10

_SMALL = ("StorageReview, Dell Pro Precision 5 16s Intel review",
          "https://storagereview.com/review/dell-pro-precision-5-16s-intel-review-24-hours-of-battery-in-a-16-inch-workstation")
_BIG = ("StorageReview, Dell Pro Precision 7 16 Intel review",
        "https://storagereview.com/review/dell-pro-precision-7-16-intel-review-rtx-pro-3000-blackwell-in-a-tandem-oled-workstation")
_US = ("Dell Pro Precision 5 Series 16S, United States shop", "https://www.dell.com/en-us/shop/cty/pdp/spd/dell-pro-precision-pw516260-laptop")
_AU = ("Dell Pro Precision 5 Series 16S, Australian shop", "https://www.dell.com/en-au/shop/cty/pdp/spd/dell-pro-precision-pw516260-laptop")
_SHEET = ("Dell Pro Precision 5 16S data sheet, at the reseller Bechtle",
          "https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/51b378366887421e90d4bf033a48ddc2/dell-pro-precision-5-16s-u5-16-512gb-cto-datablad-2")

FACTS = [
    from_other("16S: 70 Wh, a Core Ultra X9 388H with its own Arc Pro B390 graphics, 2,560 x 1,600 IPS screen, 100 W adapter, from 4.20 lb. It ran 24 hours 43 minutes "
               "in PCMark 10 Modern Office, in Balanced mode with the screen at 50%.", *_SMALL, "2026-12-30"),
    from_other("7 16: 96 Wh, an RTX PRO 3000 graphics card, a 3,840 x 2,400 OLED screen at up to 120 pictures a second, two drives, 165 W adapter, from 4.78 lb. It ran "
               "11 hours 43 minutes in the same test. \"A discrete GPU, a 4K OLED at 120Hz, and two Gen5 drives all draw power from the same battery.\"", *_BIG, "2026-12-30"),
    from_other("The 16S with an AMD processor, in the same case and also without a graphics card, ran 15 hours 5 minutes. So the missing parts can't explain the "
               "whole difference. The same review has Blender's Monster scene: 572.84 samples a minute on the Intel 16S, 123.00 on the AMD one and 1,555.53 on the 7 16.",
               *_SMALL, "2026-12-30"),
    from_other("The review of the 7 16 gives \"the 5 series 70Wh\". The twin takes that to hold for the AMD version too.", *_BIG, "2026-12-30"),
    from_dell("Sold in the United States with 70 Wh and graphics inside the processor only, from 4.2 lb. In the copy of 2026-12-14 that was read, the choices are Intel's "
              "smaller graphics and a 1,920 x 1,200 screen, so this shop's laptop is not the one that was tested.", *_US, "2026-12-30"),
    from_dell("Batteries of 57 or 70 Wh, and four 16-inch screens, none of them called OLED. The copy that was read, of 2026-12-08, says that this shop no longer "
              "has the laptop. The United States shop still offered it a week later.", *_AU, "2026-12-30"),
    from_other("The data sheet names the graphics by processor: Arc Pro B370 in the Ultra 5 338H, Arc Pro B390 in the Ultra 7 368H and Ultra 9 388H, and plain Intel "
               "Graphics in the 336H, 366H and 386H. It lists one drive, and adapters from 65 to 105 W.", *_SHEET, "2026-12-30"),
    worked_out("70 Wh over 24.72 hours is 2.83 W on average. 96 Wh over 11.72 hours is 8.19 W, 2.9 times as much. The AMD 16S comes to 4.64 W."),
    worked_out("1,555.53 / 572.84 = 2.7. A scene that takes the 7 16 ten minutes takes the tested 16S 27."),
    illustrative("Both laptops draw evenly from start to finish, and the test uses the whole battery. The reviews give only the totals, and the test stops at a cut-off point."),
    illustrative("The scene of ten minutes, and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellProPrecision516S.md, and why.
CHANGES = [
    "The review also timed the 16S with an AMD processor: same case, no graphics card, 15 hours 5 minutes. The spec doesn't mention it. The twin does, in a step, a tour "
    "beat and the panel, because it shows that the missing parts are only a share of the difference.",
    "The spec's last step is split in two, so that the 16S running empty and the scene of the next day can each be seen.",
    "The spec asked which graphics the shop's version has. A data sheet settles it by processor: the tested Arc Pro B390 comes with the 368H and 388H, and the "
    "United States shop offered neither.",
    "Nobody has published a run of the 57 Wh battery, or of the 7 16 with its card switched off, so neither is on the page.",
    "Dell's Australian shop shows the laptop as no longer available. The United States shop sells it as new, so the twin was built.",
]
