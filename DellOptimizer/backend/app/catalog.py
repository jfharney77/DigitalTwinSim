"""What there is to choose about a laptop that watches whether you are there."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("wait", "How long it waits", "The choice this twin is about.", "Shorter protects more and is wrong more often", ["optimizer", "lock"],
             option("one-minute", "One minute", "Dell's setting.", "Six open minutes on the example day."),
             option("longer", "A few minutes", "For people who often look elsewhere.", "Each minute more is six open minutes a day."),
             option("clock-only", "Only Windows' clock", "No camera at all.", "Ten minutes here, and an hour open on the example day.")),
    category("sensor", "The sensor", "What sees you.", "The laptop's own and an outside one do not work at the same time", ["camera"],
             option("built-in", "In the laptop", "Part of some models.", "Has to be chosen when the laptop is bought."),
             option("outside", "In a webcam or a monitor", "Looks from where the big screen is.", "Dell's WB7022 webcam has one, with a lock of its own set up in another Dell program."),
             option("no-sensor", "None", "Many models.", "The program is there and this part of it is not.")),
    category("place", "Where the laptop stands", "Costs nothing and settles most of it.", "The camera needs to see at least the side of a face", ["laptop", "big-screen", "chair"],
             option("beside", "Next to the big screen", "The camera sees you either way.", "The simplest cure."),
             option("far-round", "Far off to one side", "The camera sees the back of a head.", "Expect to be locked out.")),
    category("monitor-rule", "When a big screen is connected", "A setting that can be seen only while one is connected.", "Without it the laptop goes on watching", ["optimizer", "big-screen"],
             option("keep-on", "Go on watching", "Dell's setting.", "Right if the laptop stands where it can see you."),
             option("stop", "Stop watching", "Windows' clock takes over at the desk.", "The camera lock is then left for the train and the cafe.")),
    category("waking", "Waking up when you come back", "The same sensor, the other way round.", "Coming back still takes a password, a face or a finger", ["camera", "lock"],
             option("wake", "Wakes as you sit down", "The screen is on before you touch it.", "The sensor stays at work while the laptop rests."),
             option("no-wake", "Waits for a key", "Nothing watches an empty room.", "One key press more.")),
    category("onlooker", "A warning about people behind you", "A second use of the camera.", "Looks for a face behind yours for more than three seconds", ["camera", "chair"],
             option("warn-me", "Warn me", "A note on the screen.", "It can blur the picture as well."),
             option("dont-warn", "Leave it off", "For open offices, where somebody is always behind you.", "Fewer false alarms.")),
]
