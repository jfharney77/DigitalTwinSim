"""What the Wake-on-LAN twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The building in the story: 500 desktops in two networks. Illustrative.
NETWORK_A = 300
NETWORK_B = 200
COMPUTERS = NETWORK_A + NETWORK_B
#: Replaced in spring by computers on which deep sleep is on, and pulled out of the wall on a weekend. Illustrative.
REPLACED = 100
UNPLUGGED = 40
#: Things that have to be right at once, and how often each of them is, in the worked example.
CONDITIONS = 5
EACH_RIGHT = 0.95

_GUIDE = ("Dell article 000129137, what is Wake-on-LAN: troubleshooting guide and best practices",
          "https://www.dell.com/support/kbdoc/en-us/000129137/wake-on-lan-wol-troubleshooting-best-practices")
_DEEP = ("Dell article 000146067, newer Dell systems will not wake on LAN with Deep Sleep Control set",
         "https://www.dell.com/support/article/us/en/04/sln307243/newer-dell-system-models-will-not-wake-on-lan-with-deep-sleep-control-set-to-s5-in-the-windows?lang=en")
_PRECISION = ("Dell Precision 3650 Tower, service manual", "https://dl.dell.com/topicspdf/precision-3650-workstation_Owners-Manual_en-us.pdf")
_DOCK = ("Dell article 000144618, Wake-on-LAN with USB Type-C docks", "https://www.dell.com/support/kbdoc/en-us/000144618/no-wake-on-lan-with-usb-type-c-dock?lang=en")
_OPPOSITE = ("Dell article 000210472, dock wakes up laptop from hibernate",
             "https://www.dell.com/support/kbdoc/en-us/000210472/dock-wakes-up-laptop-from-hibernate-even-with-bios-wake-on-lan-and-operating-system-wake-up-on-magic-packet-disabled")

FACTS = [
    from_dell("A computer can be woken from sleep, from hibernation or when it has been shut down, depending on the model. \"WOL does not work when the computer is running on battery. This is by design.\" WOL is short for Wake-on-LAN, and the "
              "BIOS is the small program that starts a computer before Windows.", *_GUIDE, "2027-01-01"),
    from_dell("\"Deep Sleep must be deactivated in the BIOS if the option is present.\" Windows's fast startup has to be switched off too. The article was last changed on September 15, 2026.", *_GUIDE, "2027-01-01"),
    from_dell("\"Confirm that the link light remains on when the computer is powered off.\" That is the light at the network socket.", *_GUIDE, "2027-01-01"),
    from_dell("The number in the call has to be that of the computer's wired network port. If a call to one address doesn't arrive, Dell advises sending it to the whole network.", *_GUIDE, "2027-01-01"),
    from_dell("On a list of OptiPlex desktops, the 3040, 5050 and 7050 among them, deep sleep is \"Enabled by Default\", and with it they don't wake from being off. Dell's remedy is to switch it off.", *_DEEP, "2027-01-01"),
    from_dell("On the Precision 3650 deep sleep is off as delivered, and so is waking by network.", *_PRECISION, "2027-01-01"),
    from_dell("The old WD15 dock woke a computer only from sleep until a newer version, A04. The DA200 adapter never could do more. The TB16 can from all three states, and the WD19 with some Dell computers.", *_DOCK, "2027-01-01"),
    from_dell("The opposite happens too. Some docks woke a laptop from hibernation although waking was switched off in the BIOS and in Windows. A third setting was to blame.", *_OPPOSITE, "2026-12-30"),
    worked_out("Five things have to be right at once: mains power, the setting for waking, no deep sleep, no fast startup, and a call that gets there. If each is right on 95% of the computers, independently, 77% wake. Of 500 that leaves 113 dark."),
    illustrative("500 desktops, 300 in one network and 200 in another, 100 replaced by others on which deep sleep is on, and 40 pulled out of the wall. That a call to everybody passes the door between the two networks once somebody has allowed it "
                 "is part of the story too, and so are the two customers."),
    illustrative("The map shows the light at the network socket as dark whenever deep sleep is on or the power is gone. Dell's article says to check the light and that deep sleep can switch the network port off. The step from one to the other is the "
                 "twin's."),
]

#: What was built differently from product_specs/DellWakeOnLAN.md, and why.
CHANGES = [
    "The spec asked how deep sleep stands as delivered. It differs. Dell lists OptiPlex desktops on which it is on, while the Precision 3650's manual says off. So the 100 replacements in step 4 are computers on which it is on, and the twin "
    "doesn't say that new ones in general are.",
    "No page was found for the Dell Pro desktops of today. The part of the manual that could be read doesn't reach the BIOS settings.",
    "What deep sleep saves is still not known. One of Dell's energy sheets has figures with and without waking, but its table couldn't be read reliably, so the twin gives none.",
    "Whether a BIOS warns when both settings are on was not found. The twin says that both can be on and doesn't say what the menu shows.",
    "The 40 unplugged computers stand in the second network, and the 100 replaced ones in the first, so that the reader can tell them apart on the map.",
]
