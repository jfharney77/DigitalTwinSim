"""What there is to choose for covering a laptop's camera, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("cover", "What covers the lens", "The choice this twin is about.", "Every one but the shutter depends on a person", ["shutter", "lens", "hand"],
             option("safeshutter", "SafeShutter", "Moves by itself with the calls.", "Only on some models. Dell's camera guide names none, so ask before you buy."),
             option("slider", "A slider", "Moved with a finger.", "Simple, and no program can open it. It stays where the last hand left it."),
             option("tape", "Tape", "Costs nothing.", "Has to come off for each call. Afterwards it is on the desk.")),
    category("permission", "Permission", "Which programs may move the shutter.", "Given once, and easily forgotten", ["permit", "call-program", "other-program"],
             option("calls-only", "Only the program for calls", "The shortest list.", "The shutter then opens for calls and for little else."),
             option("several", "Several programs", "Handy for people with many ways to call.", "Each of them can open the shutter without a call.")),
    category("override", "The key F9", "The last word.", "It has to be pressed again before the next call", ["f9"],
             option("f9-when-sure", "Press it when it matters", "For a private hour.", "No program can open the shutter until you do."),
             option("f9-always", "Leave it pressed", "Covered for good.", "Every call is black until somebody thinks of the key.")),
    category("signs", "How you notice", "What the laptop tells you.", "Both only help somebody who looks or listens", ["light", "click"],
             option("light-on", "The light", "On while the camera is in use.", "Says that a program is looking, and not which."),
             option("click-heard", "The click", "Heard when the shutter closes.", "Lost in a noisy room or under a headset.")),
    category("calls", "How many calls", "What decides how much there is to forget.", "On a day without calls all covers are equal", ["day", "call-program"],
             option("many-calls", "Six a day", "Twelve moves of a slider.", "The shutter is worth most here."),
             option("no-calls", "Hardly any", "The lens is seldom needed.", "A slider that stays shut does the same.")),
    category("upkeep", "When it sticks", "A shutter with a motor can fail.", "Shut and stuck, it makes every call black", ["shutter"],
             option("driver", "Keep the camera's driver up to date", "Dell's cure for the Latitude 9440.", "Its shutter could lock shut after some time."),
             option("other-login", "Another way to sign in", "A PIN or a fingerprint.", "On some models with old basic software the shutter stayed shut at the Windows login.")),
]
