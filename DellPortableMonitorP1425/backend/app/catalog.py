"""What there is to choose around a P1425. The charger decides most of it."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("charger-size", "The charger", "None comes with the screen.", "Dell's guide lists four sizes and says nothing of those in between", ["charger", "left-behind"],
             option("charger-90", "90 W or more", "Up to 65 W go on.", "The one to buy for a single cable. More than 90 W changes nothing."),
             option("charger-65", "65 W", "Up to 45 W go on.", "What many thin laptops come with. Better plugged into the laptop."),
             option("charger-45", "45 W", "Up to 30 W go on.", "Enough for reading and writing."),
             option("charger-phone", "Under 30 W", "Up to 7.5 W go on.", "Slows the drain of the laptop's battery and does not stop it.")),
    category("where", "Where the charger goes", "The choice this twin is about.", "The second way needs a laptop with two sockets that take a charger", ["port-in", "laptop-port-2"],
             option("into-screen", "Into the screen", "One cable to the laptop.", "Tidy. The laptop gets a smaller step, and the screen goes blank when the charger is pulled out."),
             option("into-laptop", "Into the laptop", "Two cables at the laptop.", "The laptop gets everything except the screen's 7 W.")),
    category("host", "What it is plugged into", "Anything with picture and power on USB-C.", "It must be able to give 7 W", ["laptop", "laptop-port"],
             option("thin-laptop", "A thin laptop", "Charges at 65 W or less.", "A 90 W charger in the screen gives it all it can take."),
             option("workstation", "A workstation laptop", "Needs 90 W or more.", "Dell's guide says to give it its own charger, or its battery will drain."),
             option("phone", "A phone", "If it sends a picture over USB-C.", "Its battery is small, so plan on a charger in the screen.")),
    category("cable", "Cables", "One comes in the box, 1 m long.", "Dell advises the angled end at the screen", ["port-out", "port-in"],
             option("own-cable", "The cable from the box", "Picture and power.", "Use it between the screen and the laptop."),
             option("second-cable", "A second USB-C cable", "Needed when the charger has none.", "Check that it is marked for the charger's watts.")),
    category("model", "This screen or the older one", "Both weigh little and have two USB-C ports.", "Prices change; check the day's", ["screen", "panel"],
             option("p1425", "P1425", "1920 x 1200, 400 nits.", "$259.99 on the page read."),
             option("p1424h", "P1424H", "The model before it.", "Also passes on up to 65 W. Its page does not say what a smaller charger gives.")),
    category("mount", "How it stands", "The stand folds against the back.", "10 to 90 degrees", ["screen"],
             option("own-stand", "Its own stand", "0.22 kg of the weight.", "Upright or on its side."),
             option("vesa", "On an arm", "Holes for a standard 100 mm plate.", "For a desk where it lives all year. The stand can then stay in a drawer.")),
]
