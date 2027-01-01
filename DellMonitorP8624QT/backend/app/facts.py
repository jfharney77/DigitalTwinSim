"""What the P8624QT twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The picture of the 86-inch screen, in millimetres and in dots.
SCREEN_INCH = 85.6
SCREEN_W_MM, SCREEN_H_MM = 1895.04, 1065.96
DOTS_HIGH = 2160
#: An A4 page and a capital letter of 11-point type on it.
PAGE_W_MM, PAGE_H_MM = 210.0, 297.0
CAPITAL_MM = 2.8
#: The example class: rows of five, by distance from the screen in metres.
ROWS_M = (2.0, 3.5, 5.0, 6.5, 8.0, 9.5)
SEATS_PER_ROW = 5
#: How large a letter has to look, in minutes of arc: to read easily, and at the very least.
EASY_ARCMIN, LIMIT_ARCMIN = 15, 10
ANSI_EASY_ARCMIN, ANSI_LIMIT_ARCMIN = 20, 16

_SHEET = ("Dell 86 4K Interactive Touch Monitor P8624QT data sheet (German)",
          "https://www.delltechnologies.com/asset/de-de/products/electronics-and-accessories/technical-support/dell-86-4k-interactive-touch-monitor-p8624qt-datasheet.pdf")
_GUIDE = ("Dell P8624QT User's Guide, a copy on a price-comparison site", "https://gzhls.at/blob/ldb/b/1/6/d/99905a5b4c9492cc54e6ecba2ca8aedcbb5b.pdf")
_SHOP = ("Dell 86 4K Interactive Touch Monitor (P8624QT), US shop page", "https://www.dell.com/en-us/shop/dell-86-4k-interactive-touch-monitor-p8624qt/apd/210-bjzj/monitors-monitor-accessories")
_SMALLER = ("Dell Pro 75 Plus 4K Touch Monitor (P7525QT), US shop page", "https://www.dell.com/en-us/shop/p/APD/210-BRNF/")
_RULE = ("Conceptron, Legibility of projected information", "https://conceptron.com/articles/legibility_of_projected_information.html")

FACTS = [
    from_dell("85.6 inches from corner to corner, 3840 x 2160 dots. The picture is 1,895 mm wide and 1,066 mm high, and one dot is 0.4935 mm. 350 cd/m2, 87 kg, two 20 W speakers, "
              "a holder for a small computer and a USB-C port that gives up to 90 W.", *_SHEET, "2026-12-29"),
    from_other("Up to 20 fingers and up to 4 pens at once. On the front there are touch keys, a power button and its light.", *_GUIDE, "2026-12-29"),
    from_dell("$6,399.99, and \"temporarily out of stock\". (Seen in a stored copy of 2026-10-18.)", *_SHOP, "2026-12-29"),
    from_dell("The 75-inch P7525QT is newer: $3,999.99, 400 cd/m2, the same number of dots, and also \"currently unavailable\". (Seen in a stored copy of 2026-12-17.)", *_SMALLER, "2026-12-29"),
    from_other("How large a letter has to look: a US military standard asks for 15 minutes of arc from the main seat and 10 from the furthest. An ANSI standard asks for at least 16 and "
               "advises 20 to 22.", *_RULE, "2026-12-29"),
    from_other("Normal eyesight, 20/20, means seeing strokes one minute of arc wide.",
               "Webvision, Visual Acuity",
               "https://www.webvision.pitt.edu/?p=156", "2026-12-30"),
    from_other("In the typeface Arial a capital is 1,467 units high of the 2,048 in the type size, and a line is 2,355.",
               "Capsize font metrics 3.5.0, Arial",
               "https://registry.npmjs.org/@capsizecss/metrics/-/metrics-3.5.0.tgz", "2026-12-30"),
    worked_out("So a capital in 11-point Arial is 2.8 mm high on paper, and a line of text takes about 1.6 times the height of a capital."),
    worked_out("An A4 page as high as the screen is 3.6 times its size on paper, so a capital is 10 mm high and about 20 dots. Fifteen minutes of arc is 4.4 mm for every metre of distance, so 10 mm "
               "reads easily to 2.3 m, and to 3.45 m at the limit."),
    illustrative("Six rows of five, 2 to 9.5 m away, everybody straight in front, and the two customers."),
]

#: What was built differently from product_specs/DellMonitorP8624QT.md, and why.
CHANGES = [
    "The two curves across the room are drawn as two bars under the seats, on the same scale of metres, because the shared map has no curves.",
    "The article does not say whether its figures are for capitals or for small letters. The twin measures capitals, which is the kinder choice for the screen; for small letters the seats run out sooner.",
    "The page lets the reader change the rule to the stricter ANSI figures, as the spec asked.",
    "Seats at the side, which see narrower letters, are left out, and so are reflections and bright windows.",
    "It is not settled whether Dell still makes this model. Its page says temporarily out of stock, and the newer 75-inch model was unavailable as well.",
    "No picture address was found, so there is no comparison with Dell's own picture.",
]
