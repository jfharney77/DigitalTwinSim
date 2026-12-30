"""What the S3225QC twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_memory, from_other, illustrative, worked_out

#: From Dell's guide: where to sit, in centimetres from the screen.
NEAREST_CM, BEST_TO_CM, FADES_TO_CM = 70, 120, 150
#: Dell's own test moves the head this far.
TEST_MOVE_CM = 20
SPEAKERS, SPEAKER_WATTS = 5, 5

#: How much louder the wanted ear hears the sound, in decibels.
AIMED_DB = 10.0      # the low end of what a laboratory array reached
PLAIN_DB = 1.4       # the twin's own figure for loudspeakers with no steering
#: How far off its spot a head may be before a steered sound breaks down.
SAFE_OFF_CM = 5
LOST_OFF_CM = 15     # the twin's own figure

_SHOP = ("Dell 32 Plus 4K QD-OLED Monitor S3225QC, shop page",
         "https://www.dell.com/en-us/shop/monitors/apd/dell-s-32-4k-usb-c-monitor-s3225qc/s3225qc_monitor/-")
_TEST = ("Dell S3225QC 3D Spatial Audio User Self-Test Instructions",
         "https://www.dell.com/support/kbdoc/en-ca/000294124/dell-s3225qc-3d-spatial-audio-user-self-test-instructions")
_GUIDE = ("Dell S3225QC User's Guide, copy on a price site",
          "https://gzhls.at/blob/ldb/2/9/8/c/4dfd3355295d99ff518e44158aba4035d276.pdf")
_LAB = ("Ma, Hohnerlein and Ahrens, Listener-Position Adaptive Superdirective Crosstalk Cancelation, JAES 2019",
        "https://research.chalmers.se/publication/514868/file/514868_Fulltext.pdf")
_ONE = ("TechRadar on Audioscenic's head-tracked sound",
        "https://www.techradar.com/audio/i-tried-the-tech-that-gives-you-personal-dolby-atmos-sound-without-headphones-and-its-game-changing")
_AMPHI = ("SoundGuys, I tested Amphi Hi-D",
          "https://soundguys.com/i-tested-amphi-hi-d-the-ai-audio-tech-that-rivals-dolby-atmos-131133")
_ER = ("Expert Reviews, Dell 32 Plus review", "https://www.expertreviews.co.uk/technology/monitors/dell-32-plus-review")

FACTS = [
    from_dell("Five loudspeakers of 5 W, \"AI-driven head-tracking\" and \"beamforming\". A 31.6-inch 4K screen at up to 120 Hz, and a USB-C cable that gives a "
              "laptop up to 90 W. No webcam. $599.99 on the copy of the page stored on 2026-12-28.", *_SHOP, "2026-12-30"),
    from_dell("Dell's own test: move 20 cm to the left, cover the sensor with a hand, move 20 cm to the right, take the hand away. \"The computer should react "
              "within one second.\" With Spatial Audio off, a left sound comes from the left two loudspeakers.", *_TEST, "2026-12-30"),
    from_other("Sit 0.70 to 1.50 m from the screen, best between 0.70 and 1.20. From 1.20 to 1.50 m \"the audio effect can diminish\". The position sensor \"senses "
               "head position\", wants a well-lit room, and is off when Spatial Audio is off.", *_GUIDE, "2026-12-30"),
    from_other("In a laboratory, a row of eight loudspeakers 1 m away sent one ear a sound 10 to 20 decibels louder than the other. Without tracking it holds for about "
               "5 cm either side. The twin takes 10 decibels.", *_LAB, "2026-12-30"),
    from_other("The company whose method this is, Audioscenic, had it working for one person at a time and was working on more.", *_ONE, "2026-12-30"),
    from_other("The method aims narrow beams and cancels what the wrong ear would hear. It is used in \"Dell's latest monitors\", which the article doesn't name.",
               *_AMPHI, "2026-12-30"),
    from_other("In a review it worked well for games, where people sit close, and less well for films.", *_ER, "2026-12-30"),
    worked_out("10 decibels is ten times the energy, so 91% lands in the wanted ear and 9% in the other."),
    from_memory("How far apart two chairs stand, and that a laptop, a console or a game has to send sound that was mixed for more than two loudspeakers to gain the most."),
    illustrative("58% and 42% for a plain loudspeaker, that the effect is gone 15 cm off its spot and at 1.50 m, and that it fades evenly between. Nobody has published "
                 "measurements of this monitor at the ears."),
    illustrative("The two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellS3225QC.md, and why.
CHANGES = [
    "The spec guessed at one listener. A review of the same maker's method says it worked for one person at a time, so the twin says so, and still says that Dell's pages name no number.",
    "The spec's head moves 15 cm. Dell's own test moves it 20 cm with a hand over the sensor, so the twin does the same.",
    "The spec's percentages were invented one by one. They now come from decibels: 10, the low end of a published laboratory measurement, and 1.4 for a plain loudspeaker, "
    "which is still the twin's own.",
    "A step was added for a chair pushed back to 1.40 m, because Dell's own guide says the effect fades there.",
    "Whether the sensor is a camera is not settled: Dell's shop page says no webcam and its guide speaks of a lens. The page says both.",
    "No picture of the monitor is compared, because no steady address of one was found.",
]
