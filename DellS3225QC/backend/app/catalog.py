"""What there is to choose around an S3225QC, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("seat", "Where you sit", "The choice this twin is about.", "Best from 0.70 to 1.20 m, and nothing promised beyond 1.50", ["air", "best", "fading"],
             option("desk", "At a desk, about 1 m", "Inside the best range.", "The spot follows you from side to side."),
             option("back", "Leaning back, 1.20 to 1.50 m", "It fades.", "Fine for a call, thin for a game."),
             option("sofa", "On a sofa, 3 m", "Out of range.", "An ordinary monitor with decent sound.")),
    category("listeners", "How many people listen", "The spot goes with one head.", "One spot", ["you", "friend"],
             option("one", "One person", "Gets the whole effect.", "Nothing to set after the first time."),
             option("two", "Two side by side", "One gets it.", "Switch Spatial Audio off, and both hear the same good stereo.")),
    category("setting", "Spatial Audio", "A setting in the monitor's menu.", "Off also switches the sensor off", ["switch", "sensor"],
             option("spatial-on", "On", "The sensor looks for a head.", "Needs light in the room and a clear view. It shows a message when it loses you."),
             option("spatial-off", "Off", "Plain stereo.", "Nothing looks for you.")),
    category("sound", "What is playing", "Sound with places in it gains the most.", "The monitor can't add what was never recorded", ["source"],
             option("surround", "Atmos, 5.1 or 7.1", "Voices behind and beside you.", "The computer has to be set to send it."),
             option("stereo", "Plain stereo", "Wider than the screen.", "A review heard it shift to whichever side they were on.")),
    category("instead", "Other ways to get it", "The same trick on or near your ears.", "Each has its own cost", ["your-left", "your-right"],
             option("headphones", "Headphones", "Each ear has its own loudspeaker.", "Always right, for anybody, at any distance. You have to wear them."),
             option("surround-set", "Loudspeakers around the room", "Real sound from the side.", "Serves several people. Needs the room and the cables.")),
    category("connection", "How it is connected", "The sound comes with the picture.", "One USB-C cable is enough for a laptop", ["monitor", "source"],
             option("usb-c", "USB-C", "Picture, sound and up to 90 W to the laptop.", "One cable."),
             option("hdmi", "HDMI", "For a console.", "Picture and sound only.")),
]
