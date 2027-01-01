"""What there is to set on the keyboard, and what each setting takes from a charge."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("lights", "Brightness of the lights", "The choice this twin is about.", "Ten steps, delivered at the fifth", ["light-tap", "lamps"],
             option("lights-off", "Off", "798 hours on a charge.", "Letters on the keys are then hard to read in the dark."),
             option("lights-half", "Half", "72 hours.", "As it comes out of the box."),
             option("lights-full", "Full", "About 30 hours.", "A reviewer found it too bright in a dark room.")),
    category("timeout", "When the hands are away", "Set in the keyboard's software.", "How many minutes pass before the lights go out wasn't found", ["hands", "lamps"],
             option("lights-out", "Lights go out", "Nothing is lost, because nobody is looking.", "Out for half of the time gives 132 hours."),
             option("always-lit", "Lights stay on", "The desk glows all evening.", "Then 72 hours is all there is.")),
    category("connection", "Connection", "How it talks to the computer.", "The cable always takes over when it is plugged in", ["radio-tap", "keys"],
             option("radio-24", "Radio at 2.4 GHz", "1,000 reports a second, for games.", "Needs the small plug in the computer."),
             option("bluetooth", "Bluetooth", "1,800 hours without lights.", "Up to three devices, one at a time. Slower than the other radio."),
             option("usb-cable", "USB cable", "The battery doesn't matter.", "As quick as the radio, and it charges.")),
    category("charging", "When to charge", "A habit more than a setting.", "2 to 3 hours for a full charge", ["battery", "clock"],
             option("weekly", "Every Sunday", "Enough for 40 hours at half brightness.", "44% is left on the evening it is plugged in."),
             option("monthly", "Every month or later", "Works only with the lights off.", "At 40 hours a week, 798 hours are almost 20 weeks."),
             option("when-empty", "When it runs out", "Always at the wrong moment.", "Play goes on with the cable in.")),
    category("kind", "Another kind of keyboard", "If the light isn't wanted.", "Then most of the price is paid for nothing", ["lamps", "battery"],
             option("glowing", "This one", "For the glow and for fast keys.", "£188.41 with tax in Britain in December."),
             option("plain-office", "An office keyboard without lights", "Runs for years on two small cells.", "Slower keys, and nothing to look at.")),
]
