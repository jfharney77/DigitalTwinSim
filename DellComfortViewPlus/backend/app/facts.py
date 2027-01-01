"""What the ComfortView Plus twin rests on, and how each thing is known.

The band, the ratio and the limits are from Dell's own monitor guide. The twin shows
what is measured. It says nothing about what the light does to anybody's eyes.
"""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The band that is measured, and all the blue it is compared with, in nanometres.
BAND = (415, 455)
ALL_BLUE = (400, 500)
#: The ratio's upper limits for categories 1, 2 and 3, in percent.
LIMITS = {1: 20, 2: 35, 3: 50}
#: The drawn panels, each at the upper limit of its category.
ORDINARY, PLUS, BEST = 50, 35, 20
#: What the yellow setting and the brightness control leave in the story.
YELLOW_LEAVES = 0.5
DIMMED = 0.5

_GUIDE = ("Dell P2225H User's Guide at ManualsLib, page 10", "https://www.manualslib.com/manual/3427866/Dell-P2225h.html?page=10")
_STARS = ("Dell, Eye comfort monitors", "https://www.dell.com/en-us/lp/dell-eye-comfort-monitors")
_TUV = ("TÜV Rheinland, Low blue light certification", "https://www.tuv.com/world/en/low-blue-light-certification-for-electrical-products.html")
_PRESET = ("Dell S2421H User's Guide at ManualsLib, page 39", "https://www.manualslib.com/manual/2537992/Dell-S2421h.html?page=39")
_REVIEW = ("TFTCentral, review of the Dell U2722DE", "https://tftcentral.co.uk/reviews/dell-u2722de")

FACTS = [
    from_other("The ratio in Dell's guide: \"The ratio of light in the range from 415nm-455nm compared to 400nm-500nm\". Category 1 lies below 20%, category 2 from 20 to 35%, category 3 from 35 to 50%. The P2225H is in category 2.",
               *_GUIDE, "2026-12-30"),
    from_other("ComfortView Plus brings the ratio \"from <50% to <35%\", is on from the start and works \"without compromising color\", says Dell.", *_GUIDE, "2026-12-30"),
    from_other("The certificate holds when the monitor is at its factory or default settings. Dell calls the light in question \"potentially harmful\"; that is Dell's wording, and this twin takes no side on it.", *_GUIDE, "2026-12-30"),
    from_dell("The star ratings: three stars for less than 50%, four for less than 35%, five for \"less than 20% / 35%\" together with more than 120 pictures a second, more colours and a sensor for the light in the room.", *_STARS, "2026-12-30"),
    from_dell("Dell also writes \"60% more\" is reduced than by other brands. The note that should explain it wasn't in the text that could be read, so the twin doesn't use the number.", *_STARS, "2026-12-30"),
    from_other("TÜV Rheinland describes two ways. Software turns the blue pixels down and \"will cause a significant yellow cast\". Hardware uses other luminous materials or a coating, \"without affecting the display effect\". This page "
               "gives the band as 415 to 460 nm, 5 more than Dell's guide.", *_TUV, "2026-12-30"),
    from_other("The older ComfortView is a setting in the menu that lowers the blue light. Monitors with ComfortView Plus don't have it.", *_PRESET, "2026-12-30"),
    from_other("A reviewer found that Dell had moved the peak of the blue, measured at 455 nm on a U2722DE, \"without impacting the colour temperature\".", *_REVIEW, "2026-12-30"),
    illustrative("The twin assumes that turning the brightness down weakens all the blue alike, so that the ratio stays as it is. No measurement of that was found."),
    worked_out("Of 100 parts of blue 50 lie in the band with an ordinary panel and 35 with this one: 15 parts, or 30%, fewer. At half the brightness 35 become 17.5, which is another half."),
    illustrative("Each panel is drawn at the upper limit of its category; a real one may lie well below. The shape of the hills is drawn by hand and isn't a measured curve. The yellow setting is assumed to take half of all the blue."),
]

#: What was built differently from product_specs/DellComfortViewPlus.md, and why.
CHANGES = [
    "The tour's question asks where the 15 parts went, because the signature stop answers it. The spec's question, about the ratio and the brightness, is answered on the last stop.",
    "TÜV Rheinland's page and a review now carry the claim that the blue is moved and that a menu setting turns the page yellow. The spec had neither from a page.",
    "The spec has two sliders in one menu. Dell's guide says that monitors with ComfortView Plus don't have the older setting, so the map shows it as not there on those steps.",
    "No effect on eyes or sleep is claimed or denied anywhere, and no advice is given.",
]
