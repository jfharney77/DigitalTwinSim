"""What there is to choose around an AW3426DW, and what each choice does for text."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("lamps", "The order of the lamps", "The choice this twin is about. It is made when the monitor is bought.", "No setting can change it later",
             ["old-pixel", "new-pixel"],
             option("rgb-row", "Three in a row", "This monitor, and most LCD monitors.", "Letters are clean above and below, and Windows can clean the sides."),
             option("green-on-top", "Green on top", "Most QD-OLED monitors before it.", "Black letters get a pink line above and a green one below.")),
    category("sharpness", "Pixels to the inch", "How fine a letter can be drawn.", "The lines are always less than a pixel wide, so smaller pixels hide them", ["real-size", "new-e", "old-e"],
             option("ppi-110", "110 to the inch", "This monitor, at 34 inches and 3440 x 1440.", "The same as the model before."),
             option("ppi-160", "About 160 to the inch", "A 27-inch 4K monitor.", "Finer letters. A triangle disturbs less when it is that small.")),
    category("sharpening-setting", "Sharpening of text", "A setting in Windows.", "Made for lamps in a row, red on the left", ["sharpening"],
             option("cleartype-on", "On", "How Windows is delivered.", "With this monitor it does what it was made for."),
             option("cleartype-off", "Off", "Some people like softer letters.", "Coloured lines at the sides of letters come back, thin ones.")),
    category("use", "What is on the screen", "Decides whether the lamps matter at all.", "Only hard edges on a plain ground show it", ["new-e", "edge-count"],
             option("text-work", "Text and code", "Thousands of thin black edges on white.", "Gains with every line read."),
             option("films-games", "Films and games", "Soft edges, moving.", "Gains nothing from the order of the lamps.")),
    category("light", "Brightness", "The other thing that changed with this panel.", "300 cd/m² in ordinary use, 1,300 in small bright spots", ["new-pixel"],
             option("brighter-panel", "The new panel", "27% brighter than the model before in an ordinary picture, by one test.", "For rooms with daylight."),
             option("older-panel", "Last year's panel", "Around 250 cd/m² by the same test.", "Fine in a dim room.")),
    category("wear", "Wear", "Every pixel lights itself and ages as it does.", "Still pictures all day are the hard case", ["new-pixel"],
             option("burn-in-cover", "Dell's three years", "The warranty includes burn-in.", "Read what it asks of the owner, such as letting the panel refresh itself."),
             option("hide-bars", "Hide what never moves", "Taskbar out of sight, dark background.", "Costs nothing, and somebody who writes all day needs it most.")),
]
