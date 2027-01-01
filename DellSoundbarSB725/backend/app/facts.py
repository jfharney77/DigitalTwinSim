"""What the SB725 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Loudness of an ordinary conversation at the listener's ear, half a meter away. You and the bar both start there.
TALK_DB = 65
EAR_M = 0.5
#: How many decibels speech loses each time the distance doubles, averaged over 28 offices, and the range found.
OFFICE_DECAY = 5.1
DECAY_RANGE = (2.7, 7.4)
#: Speech below this no longer bothers a colleague, by the measure the study uses.
FOLLOW_DB = 45
#: What a shut door takes away.
DOOR_DB = 35
#: Where the twelve colleagues sit, in meters from your chair.
SEATS = (2, 3, 5, 7, 9, 11, 13, 16, 19, 22, 25, 28)

_UK = ("Dell UK, Dell Pro 7 Conferencing Soundbar (SB725)", "https://www.dell.com/en-uk/shop/dell-pro-premium-conferencing-soundbar-sb725/apd/520-bbly/pc-accessories")
_BLOG = ("Dell, Dell Expands Audio Portfolio with Four Exciting New Additions", "https://www.dell.com/en-us/blog/dell-expands-audio-portfolio-with-four-exciting-new-additions")
_SHI = ("SHI, Dell Pro Premium Conferencing Soundbar SB725", "https://www.shi.com/product/50457364/Dell-Pro-Premium-Conferencing-Soundbar-SB725")
_REVIEW = ("Tom's Guide, Dell SB725 review", "https://www.tomsguide.com/computing/peripherals/dell-pro-premium-conferencing-soundbar-sb725-review")
_STUDY = ("Room acoustic measurements in 28 open-plan offices, arXiv 2501.15744", "https://arxiv.org/html/2501.15744v1")

FACTS = [
    from_dell("\"Dual-directional AI noise cancellation distinguishes human voices and reduces background distractions.\" The microphone reaches about 2.3 m.", *_UK, "2026-12-30"),
    from_dell("The cancellation works \"on both ends of the call\". The bar costs from $89.99 and holds by magnets to more than 50 of Dell's monitors.", *_BLOG, "2026-12-30"),
    from_dell("It is 297 mm wide, weighs about 253 g and hangs on one USB-A plug. Dell gives 90 dB for the loudness, with no distance.", *_UK, "2026-12-30"),
    from_other("A reseller's sheet gives the distance: 90 dB at 0.5 m.", *_SHI, "2026-12-30"),
    from_other("On a test call the other side heard neither loud music on the desk nor a mechanical keyboard, and only the reviewer's voice with people around.", *_REVIEW, "2026-12-30"),
    from_other("The same reviewer finds that it \"would be disruptive to others working around you\", that it could let them in on private information, and that it suits a room of one's own.",
               *_REVIEW, "2026-12-30"),
    from_other("In 28 offices speech lost 5.1 dB on average each time the distance doubled, between 2.7 and 7.4. The study counts speech below 45 dB as no longer bothering anybody.",
               *_STUDY, "2026-12-30"),
    from_other("A conversation is about 60 dB at three feet, which is 0.9 m.", "OSHA Technical Manual, Noise", "https://osha.gov/otm/section-3-health-hazards/chapter-5", "2026-12-31"),
    worked_out("From 0.9 m to half a meter is a little less than half the distance, so 60 dB become 64 to 65. The twin counts 65."),
    from_other("A maker of doors for offices names a sliding one rated at 36 dB and a wooden one for private rooms at 47.",
               "Criterion Industries, Specifying acoustic doors", "https://www.criterionindustries.com.au/blogs/blog/specifying-acoustic-doors-a-practical-guide", "2026-12-31"),
    illustrative("The door of the story is a good one that shuts tight and holds back 35 dB. A light door holds back less."),
    worked_out("65 dB at 0.5 m, less 5.1 dB for each doubling, falls to 45 dB at about 7.6 m. At 71 dB that is about 17 m, and at 59 dB about 3.4 m."),
    illustrative("The twelve colleagues and where they sit, between 2 and 28 m away. A real room has walls, screens and carpets that change who hears what."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellSoundbarSB725.md, and why.
CHANGES = [
    "The spec let speech lose 6 dB for each doubling of the distance, from memory. A study of 28 offices measured 5.1 dB on average, so the twin uses that, and speech carries further.",
    "With the bar turned up, the spec had 8 colleagues hearing both sides. Your own voice gets no louder, so 4 more hear the caller alone: 4, 4 and 4. The middle row of the ledger therefore reads "
    "\"one side only\".",
    "The distance for the 90 dB, open in the spec, is on a reseller's page: 0.5 m. Dell's own page still doesn't give it.",
    "That the program works both ways, open in the spec, is now on two of Dell's pages. How well it cleans the caller's side was not tested in the review.",
]
