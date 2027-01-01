"""What the WB526 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The picture the camera takes and sends.
PICTURE = (2560, 1440)
POINTS = PICTURE[0] * PICTURE[1]
#: How far it is tipped to look at the desk.
TILT_DEGREES = 60

#: The story: an A4 sheet lying across, its near and far edge as the camera has them, and how high it stands in the picture.
SHEET_MM = (297, 210)
NEAR_EDGE, FAR_EDGE, SHEET_HEIGHT = 1792, 896, 960
#: Points a small letter should have across. Tests with readers found four to be the least.
LETTER_NEEDS = 5
#: Height in millimeters of a small letter in Arial, in print of this many points.
LETTER_MM = {14: 2.6, 10: 1.8, 6: 1.1}

_GUIDE = ("Dell Pro 5 Webcam 2K WB526 user's guide, a copy at a dealer", "https://cdn.iceshop.nl/objects/mmo_148400043_1783011703_1193_3731819.pdf")
_BLOG = ("Dell blog, Dell Pro webcams", "https://www.dell.com/en-us/blog/dell-pro-webcams-ai-imaging-secure-login-smarter-collaboration/")
_TOMS = ("Tom's Hardware, Dell Pro 5 Webcam 2K review", "https://www.tomshardware.com/peripherals/webcams/dell-pro-5-webcam-2k-review")
_PCG = ("PC Gamer, Dell Pro 5 Webcam review", "https://www.pcgamer.com/hardware/webcams/dell-pro-5-webcam-review/")
_TYPE = ("Legge and Bigelow, Does print size matter for reading?", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3428264")
_READING = ("Legge and Cheung, Psychophysics of reading: implications for displaying text",
            "https://legge.dl8.umn.edu/sites/legge.psych.umn.edu/files/2020-08/Legge%20Cheung%202004%20Psychophysics%20of%20reading-%20Implications%20for%20displaying%20text.pdf")

FACTS = [
    from_other("For Document View, \"tilt the webcam down 60 degrees toward your desk\". Then take a picture, \"adjust the 4 dots to align with the document boundaries\" "
               "and apply. If the sheet is moved, do it again.", *_GUIDE, "2026-12-30"),
    from_other("2K QHD at 30 pictures a second, Full HD at 30, HD at 30 or 60. A view of 65 or 78 degrees.", *_GUIDE, "2026-12-30"),
    from_dell("$119.99. It has a Sony sensor and signs you in to Windows by your face. Document View is on this one and on the 4K model, the Pro 7.", *_BLOG, "2026-12-30"),
    from_other("It tips forward by up to 90 degrees, and Document View can be set to come on by itself at 60. The cable is fixed and stiff enough to move the camera.", *_TOMS, "2026-12-30"),
    from_other("\"If you accidentally tug on the wire a little, the webcam will slide\". This review gives 60 pictures a second at 2,560 × 1,440. Dell's guide says 30, and the "
               "twin follows the guide.", *_PCG, "2026-12-30"),
    worked_out("2,560 × 1,440 is 3,686,400 points. The sheet in the story has a near edge of 1,792 points and a far edge of 896 and stands 960 high. That is 1,290,240 points, 35% of the picture."),
    worked_out("An A4 sheet is 297 mm wide, so there are 6 points to the millimeter at the near edge and 3 at the far edge."),
    worked_out("A straight A4 sheet is less wide than the picture, so it fills 80% of it at most. That the software makes it that large, and still sends 2,560 × 1,440, is assumed. "
               "Dell doesn't say."),
    from_other("A small letter without a stem, such as an x, is 0.52 of the type size in Arial and 0.45 in Times New Roman.", *_TYPE, "2026-12-31"),
    worked_out("A type size of one point is 0.353 mm, so a small letter in Arial is 2.6 mm high in 14-point print, 1.8 mm in 10-point and 1.1 mm in 6-point."),
    from_other("Reading needs a grid of at least 4 by 4 points for each letter, by tests with readers.", *_READING, "2026-12-31"),
    illustrative("That five points across are needed here and not four, to be on the safe side."),
    illustrative("The slant of the sheet, how much of the picture the person and the hand fill, and the two buyers."),
]

#: What was built differently from product_specs/DellWebcamWB526.md, and why.
CHANGES = [
    "The panel for trying your own sheet asks what the camera does, and its ledger has the same three rows as the trace. What decides about reading is in the sentence beside it: pulling the sheet straight never changes it.",
    "The spec has the straightened sheet fill the whole picture. An A4 sheet has another shape than the picture, so here it fills 80% and a bar stays free at each side. "
    "With a hand on it, 70%.",
    "The points under the hand follow from that: 1.13 million are left, where the spec says 1.10.",
    "The spec asked whether the sheet arrives the right way up for the others. Neither Dell's guide nor the two reviews say, so the twin leaves it open.",
    "The spec's inches are millimeters here: 6 points to the millimeter at the near edge and 3 at the far one.",
    "The monitor isn't drawn. A bar shows how far the camera is tipped, because blocks can't be drawn at a slant.",
]
