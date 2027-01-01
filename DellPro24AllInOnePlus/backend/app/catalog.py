"""What there is to choose around the QB24250, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("visitor-cable", "How a visitor connects", "The choice this twin is about.", "A picture of at most 1,920 x 1,080, and nothing else", ["hdmi-in", "laptop"],
             option("hdmi-cable", "An HDMI cable left at the desk", "Fits any laptop with an HDMI socket.", "Tie it to the desk, or it walks away."),
             option("usb-c-adapter", "With an adapter for USB-C", "For thin laptops with no HDMI socket.", "The laptop gets no power through it.")),
    category("visitor-keys", "What the visitor types on", "The machine's own keyboard does not follow the picture.", "It stays with the computer inside", ["laptop-keys", "own-keyboard"],
             option("laptop-own-keys", "The laptop's own keys", "Nothing to buy.", "The laptop has to stand open on the desk."),
             option("spare-keyboard", "A spare keyboard for the laptop", "Plugged into the laptop.", "Two keyboards on one desk.")),
    category("glass", "The screen", "Two panels of the same size and sharpness.", "1,920 x 1,080 on both", ["screen"],
             option("plain-screen", "Without touch", "At most 15.18 W, up to 100 pictures a second.", "The choice for typing."),
             option("touch-screen", "With touch", "At most 17.26 W, up to 75 pictures a second.", "The touch belongs to the computer inside, too.")),
    category("processor-choice", "Processor", "What the computer inside is good for.", "A visitor gets nothing from it", ["computer"],
             option("ultra-5", "Core Ultra 5 235", "The build at $2,247 on Dell's page of 2026-12-30.", "Enough for a reception desk."),
             option("ultra-7", "Core Ultra 7 265", "20 cores.", "For someone who works on this machine all day.")),
    category("power-choice", "Power supply", "Built in.", "It follows the rest of the order", ["supply"],
             option("supply-160", "160 W", "For builds without a graphics card.", "The panel needs a tenth of it at most."),
             option("supply-240", "240 W", "For larger builds.", "Dell pairs it with the parts that need it.")),
    category("alternative", "Another way to get a shared screen", "The honest comparison.", "Depends on who uses the desk", ["screen", "computer"],
             option("all-in-one", "This all-in-one", "One body, one power cable, a tidy desk.", "The screen leans on the computer inside."),
             option("monitor-usb-c", "A small desktop and a USB-C monitor", "One cable gives a laptop picture, power and keyboard.", "More pieces on the desk, and each can be replaced alone.")),
]
