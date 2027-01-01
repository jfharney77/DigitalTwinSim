"""What the D6000S twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: One 4K screen, the size this dock can drive.
WIDTH, HEIGHT = 3840, 2160
POINTS = WIDTH * HEIGHT
PER_SECOND = 60
#: The third screen runs at half the rate.
THIRD_PER_SECOND = 30
BITS = 24
CABLE_GBPS = 5
#: What people do, as points that change in a second. Invented, apart from the sizes.
FILM_PER_SECOND = 24
FILM_POINTS = (WIDTH // 2) * (HEIGHT // 2)
STROKES_PER_SECOND = 5
STROKE_POINTS = 100_000

_SHEET = ("Dell Universal Dock D6000S spec sheet",
          "https://www.delltechnologies.com/asset/en-us/products/electronics-and-accessories/technical-support/dell-universal-dock-d6000s-spec-sheet.pdf")
_KB = ("How to Use and Troubleshoot Dell Universal Dock D6000", "https://www.dell.com/support/kbdoc/en-bo/000132058/how-to-use-and-troubleshoot-dell-universal-dock-d6000")
_DOCKS = ("Guide to Dell Docking Stations", "https://www.dell.com/support/kbdoc/en-gy/000124295/guide-to-dell-docking-stations")
_PLUGABLE = ("Plugable, What is DisplayLink technology?", "https://plugable.com/blogs/news/what-is-displaylink-technology")
_UD22 = ("Dell Universal Dock UD22 product guide",
         "https://www.delltechnologies.com/asset/en-us/products/electronics-and-accessories/technical-support/dell-universal-dock-ud22-product-guide.pdf")
_BESTBUY = ("Dell D6000S, at Best Buy", "https://www.bestbuy.com/product/dell-d6000s-usb-c-or-usb-a-universal-docking-station-black/J3K4L67T7J/sku/12830529")
_TODAY = "2026-12-30"

FACTS = [
    from_dell("Two DisplayPort sockets and one HDMI. Over USB-C up to three screens, two at 60 pictures a second and the third at 30; over USB-A up to two. It needs the DisplayLink driver "
              "and gives the laptop up to 65 W, over USB-C only.", *_SHEET, _TODAY),
    from_dell("Dell on the D6000, the model it was made from: the squeezing uses \"the CPU process power but not\" the graphics card, the way to the dock \"is capped at USB 3.1 Gen1 (5Gbps)\", "
              "and \"video is not available outside the operating system\".", *_KB, _TODAY),
    from_dell("Dell counts the D6000S among its universal docks beside the D6000 and the UD22. For a laptop of any maker its guide suggests the UD22 or the D6000.", *_DOCKS, _TODAY),
    from_other("\"Only changes to the screen content need to be transmitted\", and the dock's chip keeps the current picture in a memory of its own. Lag may show in games and film editing. "
               "Protected films may stay dark. Newer chips let the graphics chip do most of the squeezing.", *_PLUGABLE, _TODAY),
    from_dell("The UD22 works with the driver and also without it, then with two screens.", *_UD22, _TODAY),
    from_other("Sold at about 250 dollars. Dell's own shop page for it now shows other accessories, so ask before you order many.", *_BESTBUY, _TODAY),
    worked_out("3,840 x 2,160 x 60 is 497.7 million points a second for one 4K screen. With 24 bits each that is 11.9 Gb/s, and the cable carries 5."),
    worked_out("A film in a quarter of the screen changes 1,920 x 1,080 points 24 times a second: 49.8 million, or 1.2 Gb/s before squeezing."),
    from_other("The squeezing \"is adaptive, adjusting dynamically based on the content and available USB bandwidth\".", *_PLUGABLE, "2026-12-31"),
    illustrative("That fast scrolling over a whole screen may stutter. Dell gives no figure for how strongly the driver squeezes, so the twin shows what comes before."),
    illustrative("Typing: 5 strokes a second, each repainting 100,000 points. The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellUniversalDockD6000S.md, and why.
CHANGES = [
    "The tour asks how much has to be sent while somebody types, and not which work costs most, because the question has to be answered by the next beat, and that is the one about typing.",
    "Whether Dell still sells the dock stays open. No Dell page calls it ended, Dell's guide to docks still lists it, and two shops sell it, but Dell's own shop address for it now shows other "
    "accessories.",
    "Dell's words on the processor, the 5 Gb/s and the dark start-up screen are about the D6000. No page says them of the D6000S by name, and the facts say so.",
]
