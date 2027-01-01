"""What there is to choose around a Dell Pro Education 11, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("who-repairs", "Who does the repair", "The choice this twin is about.", "Dell's manual files the keyboard with the technician's parts", ["keyboard", "filed-under"],
             option("own-club", "The school itself", "Nine screws, one cable and a thin tool.", "Ask Dell first what it means for the warranty."),
             option("by-post", "Dell, by post", "In the price for 12 months.", "The laptop is away while it is mended."),
             option("on-site", "Dell, at the school", "Costs extra. Dell's page offers 36 months.", "Someone comes after a check over the phone.")),
    category("shape", "Shape", "Two versions.", "The manual read here is for the 2-in-1", ["display", "camera"],
             option("clamshell", "Clamshell", "$1,001 as listed.", "No touch. Its screws may differ from the count here."),
             option("two-in-one", "2-in-1", "$1,050 as listed.", "The screen folds right round and takes touch.")),
    category("battery-size", "Battery", "Two sizes.", "Five screws either way", ["battery"],
             option("battery-45", "45 Wh", "The smaller one.", "Enough where there are sockets at the desks."),
             option("battery-55", "55 Wh", "The larger one.", "For a day without charging.")),
    category("second-camera", "Camera at the back", "An option on some builds.", "One more screw", ["camera"],
             option("rear-camera", "With it", "For photographs of experiments.", "One more thing to break."),
             option("no-rear-camera", "Without", "Simpler.", "The front camera is still there.")),
    category("spares", "Spare parts in the cupboard", "What a school may want to hold.", "Dell's price for a single keyboard was not found", ["keyboard", "battery", "speakers"],
             option("spare-keyboards", "Keyboards", "A drawer of them, for a school that mends its own.", "Whole keyboards only; single keys are not a part."),
             option("spare-batteries", "Batteries", "For the third or fourth year.", "The manual lists them as a part the owner may change."),
             option("no-spares", "None", "Nothing to store.", "Each repair waits for a parcel.")),
    category("damage-cover", "Cover for accidents", "Juice and drops are not faults.", "An ordinary warranty doesn't pay for them", ["keyboard", "display"],
             option("with-accident", "With accident cover", "Spills and broken screens are included.", "It costs extra for each laptop."),
             option("without-accident", "Without", "The school pays for each accident.", "Sensible if it mends its own.")),
]
