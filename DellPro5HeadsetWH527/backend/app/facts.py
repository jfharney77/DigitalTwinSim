"""What the WH527 twin rests on, and how each thing is known.

Dell gives no figure for how much this headset quiets. The two tables below were
measured on other products and are used here for "a headset of this kind".
"""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The eight octave bands from 63 Hz to 8 kHz.
BANDS = (63, 125, 250, 500, 1000, 2000, 4000, 8000)

#: dB that the electronics take off, for three headphones measured in one study, at the
#: middle of each band. A band the study lists no active reduction for is 0.
ELECTRONICS = {
    "HP2": {63: 19.0, 125: 25.8, 250: 24.4, 500: 17.2},
    "HP1": {63: 21.7, 125: 19.8, 250: 13.7, 500: 12.2, 1000: 3.5},
    "HP3": {63: 12.1, 125: 15.5, 250: 7.6},
}
#: The two points measured on the cushion of an on-ear office headset: (Hz, dB).
CUSHION_POINTS = ((2000, 6.0), (7000, 33.0))

#: The story's own choices.
QUIET_DB = 10
FAN = (63, 125, 250)
VOICE = (250, 500, 1000, 2000)
HISS = (4000, 8000)

_AU = ("Dell Australia, Dell Pro 5 Wired ANC Headset WH527", "https://www.dell.com/en-au/shop/client-audio-video/apd/dell-pro-5-wired-anc-headset-wh527/95p2t/-")
_BLOG = ("Dell, business headsets announcement",
         "https://www.dell.com/en-us/blog/dell-raises-the-bar-for-business-headsets-with-smarter-audio-and-lasting-comfort")
_STUDY = ("Zatorska, Łuczyński and Bartnik, Convergence Time Measurement Method of Active Noise Cancelling Headphones, Acoustics 2024",
          "https://www.mdpi.com/2624-599X/6/4/60/html")
_ALLION = ("Allion Labs, ANC headphone measurement", "https://www.allion.com/anc-headphone/")
_ZONE = ("Logitech, Zone Wireless specifications", "https://hub.sync.logitech.com/zonewireless/post/specifications---zone-wireless-WIuMK8gGql8QGov")
_WIKI = ("Wikipedia, Noise-cancelling headphones", "https://en.wikipedia.org/wiki/Noise-cancelling_headphones")
_FIZZIQ = ("FizziQ glossary, Active noise reduction", "https://www.fizziq.org/en/glossary/active-noise-reduction/")
_WORDS = ("Speech intelligibility band-importance study, PubMed Central PMC3548885", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3548885")

FACTS = [
    from_dell("On-ear headset of about 185 g with a 200 cm USB-C cable and buttons on the cable. Hybrid noise cancelling with microphones outside and inside the ear "
              "cup. Five microphones in all, one of them on an arm. No figure is given for how much noise is taken off.", *_AU, "2026-12-30"),
    from_dell("$99.99. \"Desk-based professionals who want advanced noise cancellation without managing battery life.\" Ear cushions can be replaced.", *_BLOG, "2026-12-30"),
    from_other("Electronics alone, measured on an over-ear headphone of about 305 euros: 19.0 dB at 63 Hz, 25.8 at 125, 24.4 at 250, 17.2 at 500, and nothing listed from "
               "800 Hz up. Two other headphones, of about 330 and 90 euros, are in the same tables.", *_STUDY, "2026-12-30"),
    from_other("Cushion alone, measured on one Logitech Zone Wireless: a little above 6 dB at 2 kHz and 33 dB at 7 kHz, and none given for low sounds. On that headset the "
               "electronics took off about 10 dB at 230 Hz and more than 2 dB below 600 Hz.", *_ALLION, "2026-12-30"),
    from_other("The Logitech Zone Wireless is worn \"Over the head, on ear\", like the WH527.", *_ZONE, "2026-12-30"),
    from_other("Good headphones reach 20 to 30 dB with electronics from 50 to 500 Hz and a few dB beyond 1 kHz. Voices lie between about 300 Hz and 3 kHz.", *_FIZZIQ, "2026-12-30"),
    from_other("Cancelling works best on constant low sounds and is \"less effective on short/sharp sounds like voices\". Hybrid means microphones outside and inside.",
               *_WIKI, "2026-12-30"),
    from_other("In two speech tests, the narrow bands that mattered most for understanding words were centred on 1,600 Hz and 1,370 Hz.", *_WORDS, "2026-12-30"),
    worked_out("The cushion's other values lie on a straight line through its two measured points, by octave: nothing at 1 kHz, 6 dB at 2 kHz, 21 at 4 kHz and 36 at "
               "8 kHz. 1,370 Hz falls into the 1 kHz band and 1,600 Hz into the 2 kHz band, the two that stay open."),
    from_other("10 dB less is heard as about half as loud. It is a rule of thumb.", "HyperPhysics, loudness", "https://hyperphysics.gsu.edu/hbase/Sound/loud.html", "2026-12-31"),
    illustrative("A band counts as quiet when 10 dB or more is taken off. With 15 dB as the limit the answer is the same. The electronics are those of the 305 euro "
                 "over-ear headphone and the cushion that of the Logitech, so this is \"a headset of this kind\" and no measurement of the WH527."),
    illustrative("The fan's sound in the three lowest bands, the voice in the four from 250 Hz to 2 kHz, and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellPro5HeadsetWH527.md, and why.
CHANGES = [
    "The page that the spec took its dB figures from no longer has any. They are replaced by two published measurements: a 2024 study for the electronics and a test "
    "laboratory for the cushion.",
    "With those figures the gap is two bands wide, 1 and 2 kHz, and not one. The ledger reads 4, 2 and 2 with cancelling on, where the spec had 5, 2 and 1.",
    "A band counts as quiet from 10 dB and not from 15. The ledger is the same with both, and the what-if panel has 6, 10, 15 and 20.",
    "The spec asked whether the headset sits on the ear or around it. Dell's Australian page says on the ear, so the cushion's figures come from another on-ear headset.",
    "The spec had the 2 kHz claim about words from memory. A study is cited now, and it puts the most important bands at 1,370 and 1,600 Hz.",
    "Still open: any measurement of the WH527 itself. Its electronics may take off less than the over-ear headphone used here, and then the gap is wider.",
]
