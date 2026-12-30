"""What there is to choose for a room with a large screen, and what each choice does for the back row."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("size", "Size of the screen", "Larger letters for the same piece of page.", "87 kg and 1.9 m wide; the wall has to bear it", ["wall-screen"],
             option("inch-86", "86 inches (P8624QT)", "The one on this page.", "Out of stock on Dell's US page when it was read."),
             option("inch-75", "75 inches (P7525QT)", "Newer, brighter, $3,999.99.", "Letters are an eighth smaller, with as many dots."),
             option("inch-55", "55 inches", "Two fifths of the area.", "Good to about four metres with a page made for a wall.")),
    category("content", "What is shown", "The choice this twin is about.", "4.4 mm of letter for every metre to the last row", ["worksheet", "letter", "dots"],
             option("paper-page", "A page made for paper", "The worksheet as it is.", "Sharp, complete, and read by the first row."),
             option("zoomed-page", "The same page, enlarged", "Everybody reads a piece of it.", "Someone has to push it about. At five times the size a tenth is visible."),
             option("wall-page", "A page made for the wall", "About fifteen lines, large type.", "Costs the teacher an evening, once.")),
    category("seats", "Where people sit", "Distance is half of the sum.", "Rows at the side see narrower letters, which this twin leaves out", ["row-1", "row-6"],
             option("deep-room", "Rows, back to 9.5 m", "The room drawn here.", "Needs capitals of 41 mm to read easily at the back."),
             option("near-rows", "Everybody within 5 m", "Half circles, or a short room.", "Capitals of 22 mm are enough.")),
    category("light", "Light in the room", "A bright window greys the picture.", "350 cd/m2, with an anti-glare surface", ["wall-screen", "row-6"],
             option("blinds", "Blinds", "The cheap way.", "Contrast matters most to those who read with effort."),
             option("no-blinds", "None", "For a room without windows opposite.", "Look at it from the back row at noon before deciding.")),
    category("source", "What feeds the picture", "Four HDMI, one DisplayPort, one USB-C.", "USB-C gives a laptop up to 90 W", ["small-computer"],
             option("own-pc", "A small PC in the holder", "Always there.", "Bought separately."),
             option("laptop", "The teacher's laptop", "One USB-C lead.", "Picture, touch and charging in one.")),
    category("hanging", "How it hangs", "600 x 400 mm mounting holes.", "87 kg without its packaging", ["buttons", "touch"],
             option("fixed", "Fixed on the wall", "High enough to be seen over heads.", "A key pulls the picture down for small children."),
             option("stand", "On a stand with wheels", "Goes to where it is needed.", "It can also be rolled closer, which helps more than a sharper picture would.")),
]
