"""What the Alienware Pro Wireless Gaming Headset twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The evening in this story: sounds that matter to the player.
GAME = 17
CALLS = 3
SOUNDS = GAME + CALLS
#: Sounds of the game that pass while the headset is turned to the telephone for one call.
LOST_A_TURN = 4

_SHOP = ("Dell's shop in the United Kingdom, Alienware Pro Wireless Gaming Headset", "https://dell.com/en-uk/shop/aw-dsotm-pro-wl-gaming-headset/apd/545-BBFS/gaming-gaming-accessories")
_SOUND = ("SoundGuys, Alienware Pro Wireless review", "https://www.soundguys.com/alienware-pro-wireless-headset-review-126031/")
_TOM = ("Tom's Guide, Alienware Pro Wireless review", "https://www.tomsguide.com/gaming/gaming-peripherals/alienware-pro-wireless-gaming-headset-review")
_PCG = ("PC Gamer, Alienware Pro Wireless review", "https://www.pcgamer.com/hardware/gaming-headsets/alienware-pro-wireless-gaming-headset-review")
_WIN = ("Microsoft, Setting up calls in the Phone Link", "https://support.microsoft.com/en-us/help/4531605/setting-up-and-using-calls")
_TWO = ("SteelSeries, Can Arctis Nova 7 use Bluetooth and 2.4GHz at the same time?",
        "https://support.steelseries.com/hc/en-us/articles/8602059869837-Can-Arctis-Nova-7-Use-Bluetooth-and-2-4GHz-at-the-Same-Time")

FACTS = [
    from_other("\"You cannot use both wireless connections simultaneously.\" A button on the right ear cup changes between them.", *_SOUND, "2026-12-30"),
    from_other("It has no multipoint and holds one paired device at a time.", *_TOM, "2026-12-30"),
    from_dell("Three ways in: a USB-C dongle with 2.4 GHz for PC and PlayStation, Bluetooth 5.3 for telephones and others, and a USB cable. Sold with noise cancelling that can be turned on and off.", *_SHOP, "2026-12-30"),
    from_other("Noise cancelling \"does attenuate low-end noise up to 25 dB\" and makes little difference to high sounds. The closed cushions alone already make noise from outside seem 70% quieter, and with noise "
               "cancelling it is 81%.", *_SOUND, "2026-12-30"),
    from_dell("70 hours by dongle, 35 with noise cancelling, 75 by Bluetooth.", *_SHOP, "2026-12-30"),
    from_other("SoundGuys measured 71 hours and 33 minutes by dongle without noise cancelling.", *_SOUND, "2026-12-30"),
    from_other("314 g, and $230 at the start. A voice announces when it connects and disconnects.", *_PCG, "2026-12-30"),
    from_other("Windows can take an Android telephone's calls with a program called Phone Link. It needs the telephone to be connected to the PC over Bluetooth, so the PC must have Bluetooth.", *_WIN, "2026-12-30"),
    from_other("Some headsets do keep both radios on. The Arctis Nova 7 mixes the two, but its microphone \"cannot send voice to both sources at once\".", *_TWO, "2026-12-30"),
    from_other("Bluetooth adds \"roughly 200ms\" to the sound, and most gaming headsets with a dongle stay under 20 ms. No figure for this headset was found.",
               "Engadget, on Bluetooth headsets for games", "https://engadget.com/2240120/bluetooth-headset-skip-for-better-gaming-experience", "2026-12-31"),
    from_other("\"Not all computers come with built-in Bluetooth capability\", and a small USB adapter adds it.",
               "HP, Does my computer have Bluetooth?", "https://hp.com/us-en/shop/tech-takes/does-my-computer-have-bluetooth", "2026-12-31"),
    worked_out(f"{GAME} sounds of the game and {CALLS} calls are {SOUNDS}. One turn to the telephone costs {LOST_A_TURN} of the game's and wins one call: {GAME - LOST_A_TURN} and 1 are heard, "
               f"{SOUNDS - (GAME - LOST_A_TURN) - 1} are missed."),
    illustrative("The evening with its 20 sounds, and the two players on the use-case page. That a telephone buzzing on the table is heard through the cushions, and no longer with noise cancelling on, follows from buzzing being a low sound. Nobody "
                 "has measured it on this headset. A bright ringtone would probably still get through."),
]

#: What was built differently from product_specs/DellAlienwareProHeadset.md, and why.
CHANGES = [
    "A step was added between the way out and the other headset: the same evening at a game console. Phone Link is a Windows program, so the way out through the PC isn't there.",
    "Windows taking the telephone's calls had no source in the spec. Microsoft's page confirms it and adds what it needs.",
    "Another headset that keeps both radios on is no longer a guess: SteelSeries describes one, and says that its microphone still serves only one side at a time.",
    "SoundGuys gives how much quieter things seem with the cushions alone and with noise cancelling: 70% and 81%. The cushions do most of the work, so the twin says that steps 1 and 2 are assumed and not measured.",
    "Still sold: Dell's British shop has it in the basket for £179.20. Dell's American page for it wasn't found on 2026-12-30, and no page calls it withdrawn.",
    "Open: whether the headset says anything when a call comes in on the radio that is off. Dell's user guide could not be opened from here.",
]
