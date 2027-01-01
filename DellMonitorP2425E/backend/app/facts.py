"""What the P2425E twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Both screens, in dots and in millimetres of glass.
WIDTH = 1920
LINES = 1200
SISTER_LINES = 1080
DOT_MM = 0.270
GLASS_MM = 324.0
SISTER_GLASS_MM = 296.46

#: The height of a sheet of A4, a picture of 16 to 9, and a row of a spreadsheet at the ordinary size.
A4_MM = 297
FILM_LINES = WIDTH * 9 // 16
ROW_LINES = 20

#: Illustrative: what the menus of a spreadsheet program and the bar with the clock take at the ordinary size of letters.
MENU_LINES = 240

_US = ("Dell Pro 24 Plus 16:10 USB-C Hub Monitor, P2425E, US product page", "https://www.dell.com/en-us/shop/p/APD/210-BLXD/")
_UK = ("The same monitor on Dell's British shop",
       "https://www.dell.com/en-uk/shop/dell-pro-24-plus-16-10-usb-c-hub-monitor-p2425e/apd/210-bmjf/monitors-monitor-accessories")
_SISTER = ("Dell Pro 24 Plus Monitor, P2425H, British product page", "https://www.dell.com/en-uk/shop/dell-24-monitor-p2425h/apd/210-bmff/")
_A4 = ("Markus Kuhn, University of Cambridge, International standard paper sizes", "https://www.cl.cam.ac.uk/~mgk25/iso-paper.html")
_ROW = ("Microsoft Q&A, Excel row height logic calculation", "https://learn.microsoft.com/en-us/answers/questions/257675/excel-row-height-logic-calculation")

FACTS = [
    from_dell("The P2425E has 1,920 x 1,200 dots at 100 Hz on 24.07 inches. Its glass shows 518.4 x 324 mm, and a dot is 0.270 mm.", *_US, "2026-12-30"),
    from_dell("Its flatter sister, the P2425H, has 1,920 x 1,080 dots at 100 Hz on 23.8 inches. Its glass shows 527.04 x 296.46 mm, and a dot is 0.2745 mm.",
              *_SISTER, "2026-12-30"),
    from_dell("One USB-C cable brings the picture and gives a laptop up to 90 W. The monitor itself uses 15 W in ordinary use and 190 W at the very most.", *_US, "2026-12-30"),
    from_dell("$349.99 in the United States, where the page said \"currently unavailable\" in the middle of December.", *_US, "2026-12-30"),
    from_dell("It could be put in the basket in Britain in late November, for £188.40 with tax.", *_UK, "2026-12-30"),
    from_dell("The flatter P2425H stood at £134.32 with tax on the British page in late December, without stock.", *_SISTER, "2026-12-30"),
    from_other("A sheet of A4 is 210 x 297 mm.", *_A4, "2026-12-31"),
    from_other("A row of an Excel table is about 15 points high at the ordinary size. At 96 dots to the inch that is 20 lines.", *_ROW, "2026-12-31"),
    illustrative("The film and the colleague's screen are 16 wide to 9 high."),
    illustrative("The menus of a program and the bar with the clock take 240 lines together at the ordinary size of letters. It depends on the program. Count yours and "
                 "try it under the map."),
    worked_out("1,200 less 240 leaves 960 lines, or 48 rows. 1,080 less 240 leaves 840, or 42 rows. So 11.1% more lines give 14.3% more rows. A sheet of A4 needs "
               "297 / 0.270 = 1,100 lines. A film needs 1,920 x 9 / 16 = 1,080, which leaves 120. The taller glass is 9 mm narrower and 28 mm higher."),
    illustrative("The two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellMonitorP2425E.md, and why.
CHANGES = [
    "Menus take 240 lines here and 200 in the spec. With 240 every part of the screen is a whole number of table rows at 100% and at 125%, so the map can draw one stripe for each row. "
    "The gain is then 14.3% and not 13.6%, and at 125% there are 36 rows and not 38.",
    "The sheet of A4 stands between the two screens as a yardstick, because it is too wide to be drawn in front of both.",
    "How many lines menus really take is still open. Nobody has measured it for this twin.",
]
