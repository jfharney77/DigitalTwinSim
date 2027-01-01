"""What the WB5023 twin rests on, and how each thing is known."""

from __future__ import annotations

from fractions import Fraction

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

Size = tuple[int, int]

#: The largest picture the camera gives, and what most calls send.
PICTURE: Size = (2560, 1440)
CALL: Size = (1920, 1080)
#: A 4K picture, for comparison.
PICTURE_4K: Size = (3840, 2160)
MAX_ZOOM = 4
#: One square on the map stands for this many points across and down.
SQUARE: Size = (128, 72)

#: Zoom at which the cut is exactly as large as the frame that is sent.
FREE_ZOOM = Fraction(PICTURE[1], CALL[1])

_GUIDE = ("Dell Pro Webcam WB5023 product guide",
          "https://www.delltechnologies.com/asset/en-in/products/electronics-and-accessories/technical-support/dell-pro-webcam-wb5023-product-guide.pdf")
_SHOP = ("Dell shop page, Dell Pro Webcam WB5023", "https://www.dell.com/en-us/shop/clientaudiovideo/apd/dell-pro-webcam-wb5023-2k-qhd/phk58/-")
_MOVING = ("Dell support, Dell Webcam Unwanted Moving or Zoom In-out When Using AI Autoframing", "https://www.dell.com/support/kbdoc/en-in/000203050/&")
_SIBLING = ("Dell support, WB7022 UltraSharp Webcam Usage and Troubleshooting Guide", "https://www.dell.com/support/kbdoc/en-us/000189066")
_USER = ("Dell Pro Webcam WB5023 user's guide, a copy on a price-comparison site", "https://gzhls.at/blob/ldb/8/4/2/2/85a0b056564f99d1df279c86eb8bbd4c188a.pdf")
_REVIEW = ("Notebookcheck, Dell Pro 2K Webcam WB5023 review",
           "https://www.notebookcheck.net/Dell-Pro-2K-Webcam-WB5023-review-Zoom-and-Teams-certified-webcam-with-HDR-and-AI-Auto-Framing.654152.0.html")

FACTS = [
    from_dell("Digital zoom of up to 4 times, a view of 65 or 78 degrees, autofocus, and pictures of \"2K QHD\" at 24 or 30 a second and \"Full HD\" at up to 60.", *_GUIDE,
              "2026-12-30"),
    from_other("In pixels these are 2,560 × 1,440 and 1,920 × 1,080. USB 2.0 carries no more than Full HD at 60 a second.", *_REVIEW, "2026-12-30"),
    from_other("If the user is within 2 meters, the camera follows one person. Lens, sensor, microphone, light, clip and tripod thread are the parts Dell labels.", *_USER,
               "2026-12-30"),
    from_other("\"There are few seconds of delay between the subject moving and the camera adjusting the framing.\"", *_REVIEW, "2026-12-30"),
    from_dell("Framing can wander when the user is more than 2 m away or looks down, so that the eyes are not seen.", *_MOVING, "2026-12-30"),
    from_dell("On the 4K model WB7022, framing works only while the camera is set to its full picture at 24 or 30 a second, and \"Auto Framing zoom-in will stop working at "
              "Full-HD resolution\". Nothing of the kind was found for the WB5023.", *_SIBLING, "2026-12-30"),
    from_dell("$119.99 in the United States. The sensor is named, a Sony STARVIS, and its number of points is not.", *_SHOP, "2026-12-30"),
    worked_out("At zoom z the cut holds 2,560 × 1,440 / z² points. A Full HD frame needs 1,920 × 1,080. The two are equal at 1,440 / 1,080, which is 1.33. At 4 times the cut is "
               "640 × 360, a ninth of the frame."),
    worked_out("That framing and zoom cut a piece out of the picture is inferred: the zoom is digital and no drawing shows a moving part. If the sensor has more "
               "points than the 2,560 × 1,440 it reports, more of the zoom is free than shown here."),
    worked_out("\"Made up\" means that the frame has more pixels than the cut has points. How Dell's chip fills the difference is not published. It does not matter "
               "whether the camera or the call program does the resizing: the count is the same."),
    worked_out("Going from 78 to 65 degrees narrows the view 1.27 times. If the camera does that by cutting too, which Dell does not say, it uses up most of the free 1.33."),
    illustrative("The person in the story, where they lean, and the two buyers."),
]

#: What was built differently from product_specs/DellProWebcamWB5023.md, and why.
CHANGES = [
    "Steps 4 and 5 are zoomed by hand and not by the framing. Dell says of the 4K model WB7022 that its framing stops zooming in at Full HD, so the WB5023's "
    "framing may well stop at 1.33 too. Dell does not say so for this model.",
    "The spec's side panel for calls at 2,560 × 1,440 is a line in every step's readings and a choice in the what-if panel, because its total is different.",
    "Dell's labelled drawing of the camera exists only in a PDF, so the page has no picture to compare with.",
]
