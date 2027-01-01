"""What there is to choose around a Creator Edition Desktop, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("model-size", "The model", "What the memory is bought for.", "At most 128 GB together with everything else", ["model", "pool"],
             option("m-120", "120 billion parameters", "60 GB at half a byte each.", "Leaves room for heavy programs."),
             option("m-200", "200 billion parameters", "100 GB.", "The largest Dell names. Only light programs fit beside it."),
             option("m-300", "300 billion parameters", "150 GB.", "Not on this box.")),
    category("split", "How the memory is divided", "A setting in the NVIDIA App.", "NVIDIA advises leaving at least 16 GB to Windows", ["share", "pool"],
             option("mostly-model", "96 GB for graphics", "For large models.", "Windows and all programs then live in the other 32."),
             option("half-half", "64 GB for graphics", "For films and pictures with a smaller model.", "A model above 64 GB spills into the shared part.")),
    category("sister", "This box or its sister", "The same size and the same memory.", "Decide by the model you will want in two years", ["fast-sockets", "gb10-1", "gb10-2"],
             option("creator", "Creator Edition Desktop", "Windows, and one 10-gigabit socket.", "One box for the model and the daily work."),
             option("one-gb10", "One Pro Max GB10", "Linux and two fast sockets.", "It needs another computer beside it for Windows programs, and can be joined to a second one later."),
             option("two-gb10", "Two GB10 on one cable", "Holds the 150 GB model.", "Twice the price of one, and not faster for one user.")),
    category("storage", "Drive", "Where models lie while they are not in use.", "One M.2 drive", ["box"],
             option("tb-1", "1 TB", "$7,160 for the box, as a news article had it.", "Ten models of 100 GB fill it."),
             option("tb-2", "2 TB", "$7,590 on Dell's page.", "The one Dell shows first."),
             option("tb-4", "4 TB", "A larger and tougher drive.", "For film work with its own footage.")),
    category("system", "Programs", "Windows on an Arm chip.", "Drivers are never translated", ["chip"],
             option("arm-native", "Programs made for Arm", "Run at full speed.", "The common browsers and editors are."),
             option("translated", "Older programs", "Run through a translator.", "Slower. Test the one you can't do without.")),
    category("connections", "What is plugged in", "Sockets at the back.", "No slots inside", ["network", "hdmi", "usb-c", "power-in"],
             option("ten-gig", "The 10-gigabit network", "Fetches a 100 GB model from a shared disk in a minute and a half at best.", "It isn't a replacement for the GB10's cable."),
             option("wifi", "Wi-Fi 7", "No cable.", "Fine for work, slow for loading models.")),
]
