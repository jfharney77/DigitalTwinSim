"""What there is to choose around a lamp that dims itself, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("dell-switch", "Dell's own control", "On, off, or no choice.", "Where the switch is depends on the model and the screen", ["switch", "control"],
             option("dbc-on", "On", "Dell's advice.", "Saves while the picture is dark and moves when white appears."),
             option("dbc-off", "Off", "In the BIOS of the XPS 13 9370, under Video.", "A steady lamp, and no saving from this."),
             option("dbc-fixed", "No switch", "On the FHD screens of the models in Dell's article.", "It stays on, whatever you think of it.")),
    category("others", "Others that do the same", "More than one may be at work.", "Each has a switch of its own", ["control", "lamp"],
             option("intel-dpst", "Intel's graphics", "Display Power Saving Technology, in Intel's program.", "Mainly meant for battery power."),
             option("windows-content", "Windows 11", "Change brightness based on content, in the display settings.", "Off, always, or on battery only. Only some PCs have it."),
             option("only-one", "Leave one on and turn the rest off", "Then it is clear who moved the lamp.", "Useful when looking for the cause of a breathing screen.")),
    category("picture", "What is on the screen", "It decides whether anything can be saved.", "The brightest place counts", ["picture", "brightest", "shutters"],
             option("dark-film", "Dark films", "Nothing in them is quite white.", "The best case."),
             option("white-pages", "White pages", "White everywhere.", "Nothing to save and nothing to notice."),
             option("dark-with-white", "Dark windows with white in them", "A dark editor beside a white page.", "Little saved and the most to see.")),
    category("panel", "The screen itself", "One lamp, many lamps or none.", "A matter of the order, not of a setting", ["lamp", "shutters"],
             option("one-lamp", "LCD with one lamp", "The ordinary laptop screen, as drawn here.", "One white spot needs all of it."),
             option("oled", "OLED", "Each point is its own light.", "No lamp to turn down. Black costs nothing anyway.")),
    category("power-use", "Saving by hand", "What always helps.", "Your own eyes set the limit", ["lamp", "light"],
             option("lower-by-hand", "Turn the brightness down yourself", "Works for white pages too.", "White gets darker as well, and you will see it."),
             option("dark-mode", "Dark mode", "Makes more pictures dark.", "On a screen with one lamp it saves only together with a control like this one.")),
]
