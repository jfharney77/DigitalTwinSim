"""What the port security twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The story: one floor of an office. Every socket is in use, and some have a phone with a computer behind it. Illustrative.
SOCKETS = 48
PHONES = 8
STRANGERS = 4
#: Two colleagues who swap desks, and one stranger who copies an address. Illustrative.
SWAPPED = 2
COPIED = 1
#: The names allowed on a socket: Dell's default, and the most SONiC accepts.
DEFAULT_LIMIT = 1
MOST_LIMIT = 4097

_READ = "2027-01-01"
_SONIC = ("Dell article 000218833, SONiC: how to configure port security, changed 27 June 2025", "https://www.dell.com/support/kbdoc/en-ca/000218833/dell-networking-sonic-how-to-configure-port-security")
_OS10 = ("Dell SmartFabric OS10 User Guide 10.5.1, page 1191 (copy at manualowl.com)", "https://www.manualowl.com/m/Dell/MX9116n/Manual/591707?page=1191")
_SPOOF = ("EC-Council, MAC address spoofing", "https://www.eccouncil.org/cybersecurity-exchange/ethical-hacking/mac-address-spoofing/")
_DOT1X = ("Dell article 000120215, 802.1X on PowerSwitch with OS9", "https://www.dell.com/support/kbdoc/en-us/000120215/how-to-enable-802-1x-authentication-on-dell-networking-force10-switches")

FACTS = [
    from_dell("On switches with SONiC port security is \"Disabled\" until somebody switches it on. Then one address is allowed on each port, and the limit can be set from 1 to 4,097.", *_SONIC, _READ),
    from_dell("At the limit the port learns no more addresses. \"All packets with unknown source addresses on the port are dropped at this stage.\" The log says \"Port Mac Security violation\".", *_SONIC, _READ),
    from_other("On switches with OS10 somebody can choose what follows: drop and write it down, drop in silence, let it through without learning the address, or shut the port.", *_OS10, _READ),
    from_other("An address that was learned on one guarded port and turns up on another counts as a violation on OS10 unless something else is set.", *_OS10, _READ),
    from_other("On OS10 learned addresses don't grow old by themselves. A restart forgets them, unless the \"sticky\" setting is on and the configuration has been saved.", *_OS10, _READ),
    from_dell("An administrator can make a port forget what it has learned.", *_SONIC, _READ),
    from_other("An attacker \"uses a simple command in the operating system\" to change the address of a network card. \"The change is usually instantaneous and requires no reboot.\" The same page calls port security \"a "
               "common, though weak, physical security measure\".", *_SPOOF, _READ),
    from_dell("With 802.1X a device may neither send nor receive until it has proved who it is, for example with a user name and password, to a server that the switch asks. Written for OS9, Dell's older switch software.", *_DOT1X, _READ),
    worked_out("40 sockets with one device and 8 with two make 56 devices. With one name for each socket 48 get in and 8 don't. With two on the eight phone sockets all 56 do."),
    illustrative("48 sockets that are all in use, eight phones, four strange devices on a small box, two colleagues who swap desks, one stranger who copies an address, and the two customers."),
]

#: What was built differently from product_specs/DellPortSecurity.md, and why.
CHANGES = [
    "The tour's question is about the stranger with the copied address, because it has to stand right before the signature step. The spec's question about the telephone is answered by the step before it.",
    "In the spec one person moves to another desk. On a floor where every socket is taken that leaves open what happens to the device already there, so here two colleagues swap desks, and both are shut out.",
    "After the copied address one more step was added: a check that asks for a proof and not for a name. Dell's page on it is about OS9, and the twin says so.",
    "The four strange devices hang on a small box at a socket whose own computer had already been heard. On an unused socket the first stranger would simply be learned. The options say so.",
    "What SONiC does when a device moves to another guarded port was not found. The step follows the guide to OS10.",
    "How long a port remembers an address after the cable is pulled is answered for OS10 only: addresses don't grow old there by default.",
    "That an address can be changed in a moment was from memory in the spec. A page by the EC-Council now says it.",
]
