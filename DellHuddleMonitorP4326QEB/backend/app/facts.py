"""What the P4326QEB twin rests on, and how each thing is known."""

from __future__ import annotations

from math import atan, degrees, hypot, tan, radians

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Dell's figures: the camera's view from corner to corner, its zoom, and how far the microphones were tested.
DIAGONAL_DEG, MOST_ZOOM, MIC_M, FRAMING_M, BEST_M = 120, 4, 3.0, 3.0, 1.5
#: Half the width of the picture at a distance of one metre, for a 16:9 picture without bending at the edges.
HALF_WIDTH = tan(radians(DIAGONAL_DEG / 2)) * 16 / hypot(16, 9)
WIDTH_DEG = 2 * degrees(atan(HALF_WIDTH))

#: The invented room: chairs on both sides of the table, this far to the side and this far from the screen, and one at the head.
ASIDE_M = 0.9
ROWS_M = (0.75, 1.45, 2.15, 2.85, 3.55)
HEAD_M = 4.2
PEOPLE = 8
#: How far the framing program enlarges the picture in this story.
FRAMED = 2

_SHOP = ("Dell Pro P 43 4K Huddle Conferencing Monitor, P4326QEB", "https://www.dell.com/en-us/shop/a/apd/210-BWXM")
_GUIDE = ("Dell P4326QEB User's Guide, August 2026, at Iceshop", "https://cdn.iceshop.nl/objects/mmo_150299127_1787308309_9419_67906.pdf")
_BH = ("B&H, a shop, on the P4326QEB", "https://www.bhphotovideo.com/c/product/2000204-REG/dell_p4326qeb_pro_p_43_4k.html")
_READ = "2026-12-30"

FACTS = [
    from_dell("42.5 inches, 4K, $1,149.99. Two loudspeakers of 8 W each. One USB-C cable carries picture, sound, network and up to 100 W for the laptop.", *_SHOP, _READ),
    from_dell(f"The camera has 8 megapixels, sees {DIAGONAL_DEG} degrees from corner to corner and zooms {MOST_ZOOM} times.", *_SHOP, _READ),
    from_dell(f"Four microphones. Beside \"microphone technology\" the page says \"{MIC_M:.0f} meter (tested)\", and doesn't say what the test was.", *_SHOP, _READ),
    from_other(f"The program that frames the group finds up to 10 people, \"up to {FRAMING_M:.0f} m range\". It keeps the group in the centre of the picture.", *_GUIDE, _READ),
    from_other(f"\"The most optimum distance between the user and the microphone is {BEST_M} m.\" That is the guide's advice when a voice sounds soft. It also suggests raising the microphone's volume on the computer.", *_GUIDE, _READ),
    from_other("The microphones need a USB cable to the computer. Over HDMI alone there is picture and sound, and no microphone. The camera has a shutter that is moved by hand.", *_GUIDE, _READ),
    from_other("The four microphones sit beside the camera, at its base.", *_BH, _READ),
    from_other("A voice in a room gets weaker by 4.5 to 5 dB each time the distance doubles, until the noise of the room covers it. Turning up the microphone also makes it \"more sensitive to extraneous noises\".",
               "Biamp, a maker of meeting-room sound systems, on microphone placement", "https://support.biamp.com/General/Audio/Microphone_placement_-_acoustic_concepts", "2026-12-31"),
    from_other("In Microsoft Teams you pick the microphone from a list: \"Select the connected mic you want to use\". That can be the monitor's or another one on the table.",
               "Microsoft, Manage audio settings in Microsoft Teams meetings", "https://support.microsoft.com/en-us/office/manage-audio-settings-in-a-teams-meeting-6ea36f9a-827b-47d6-b22e-ec94d5f0f5e4", "2026-12-31"),
    illustrative("The meeting uses one microphone at a time."),
    worked_out(f"{DIAGONAL_DEG} degrees from corner to corner are about {WIDTH_DEG:.0f} from side to side in a 16:9 picture. Enlarging it {FRAMED} times leaves about {2 * degrees(atan(HALF_WIDTH / FRAMED)):.0f} degrees."),
    worked_out(f"A chair counts as heard well if its straight line to the screen is at most {MIC_M:.0f} m. It is in the picture if its angle lies within the width that the zoom leaves."),
    illustrative(f"The room, its eleven chairs, the eight people and where they sit, and the framing program enlarging {FRAMED} times. The two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellHuddleMonitorP4326QEB.md, and why.
CHANGES = [
    "Dell's guide gives the framing program the same 3 m as the microphones. So on the map it finds the five people in front and enlarges the picture around them. The three at the back get larger too, because they sit nearer the middle of the picture.",
    "Enlarging makes everybody larger alike. The spec's \"as large as the others\" was dropped, since the three at the back stay smaller than the ones in front.",
    "The spec moved the chairs closer and lost one person beside the screen. Worked out from the angles, all eight fit within 3 m and within the picture, if two of them sit right in front of the screen. The price is now the "
    "next step: as soon as somebody zooms in, those two are gone from the picture.",
    "The microphones sit beside the camera and not under the screen, by a shop's description.",
    "How a voice beyond 3 m comes across is still open. The page says that Dell promises nothing there, and doesn't call it faint as a fact.",
]
