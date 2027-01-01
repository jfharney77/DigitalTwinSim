"""What the Wireless Radio Control twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The day in the story, in minutes: at the desk with a cable, and in meetings without one.
DAY = 480
DESK = 360
DEAD = 60

_PB14255 = ("Dell, Dell Pro 14 Plus PB14255: Control WLAN Radio Does Not Work After Resuming From Hibernation or Shutdown",
            "https://www.dell.com/support/kbdoc/en-kz/000309835/wireless-radio-control-does-not-function-after-resuming-from-sleep")
_LATITUDE = ("Dell, How to Set up both Wired and Wireless Networks to work simultaneously on a Latitude Laptop",
             "https://www.dell.com/support/kbdoc/en-ag/000140094/how-to-setup-both-wired-and-wireless-networks-to-work-at-same-time-on-a-latitude-system")
_MAX16 = ("Dell, Dell Pro Max Laptops: Network State Incorrect if Wireless Radio Control Enabled in BIOS",
          "https://dell.com/support/kbdoc/sv-se/000305447/dell-pro-max-laptops-network-state-incorrect-if-wireless-radio-control-enabled-in-bios")

FACTS = [
    from_dell("The function \"senses the connection of the laptop to a wired network and then disables the selected wireless radios\". It is in the BIOS setup under Power Management, and on Latitudes \"the BIOS "
              "default setting is Enabled\".", *_LATITUDE, "2027-01-01"),
    from_dell("It looks for a network cable, also one that is plugged into a dock. If there is one, Wi-Fi and mobile radio are turned off. When the cable is unplugged, they come back.", *_PB14255, "2027-01-01"),
    from_dell("On the Dell Pro 14 Plus PB14255 the radios stayed on after hibernation or shutdown with the cable in. BIOS 1.4.0 and later put that right.", *_PB14255, "2027-01-01"),
    from_dell("On the Dell Pro Max 16 MC16250 the function is off from the factory. At one Thunderbolt dock, the WD24TB4, it missed a cable that was plugged in or pulled out while the laptop slept. Plugging the cable in "
              "again puts it right.", *_MAX16, "2027-01-01"),
    worked_out("With the function off the laptop is in two networks for 360 of 480 minutes, three quarters of the day. With it on, for none. An hour on a cable that leads nowhere is an hour in no network."),
    worked_out("Dell's articles speak of a cable that is connected and not of a network that answers. So the twin takes it that a cable with a lit plug and no network behind it turns off the radio too. No page was "
               "found on which this was tried. With a quite dead socket, where no lamp comes on, the radio may well stay on."),
    illustrative("A day of 480 minutes, 360 of them at the desk and 120 in meetings, and an hour on a small switch that isn't joined to anything. The café with its open Wi-Fi and the two customers on the use-case page are "
                 "made up."),
]

#: What was built differently from product_specs/DellWirelessRadioControl.md, and why.
CHANGES = [
    "The spec has the laptop wake from hibernation after lunch. Dell's article says that the cable was in before it went into hibernation, so here the laptop is put to sleep for a moment at the dock, with the cable in.",
    "The step with the dead socket was made narrower. The cable ends in a small switch whose lamp is lit and which isn't joined to the network. A socket without any signal may not turn off the radio at all.",
    "Whether the function looks at the plug or at a network behind it wasn't found in words. The twin follows Dell's wording, a connected cable, and says that this is its own reading.",
    "Dell's articles say nothing about Bluetooth. The twin names it as an open point in the options.",
]
