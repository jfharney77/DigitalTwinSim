"""What there is to choose when one keyboard has to serve two computers."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("sharing", "How the keyboard is shared", "The choice this twin is about.", "Only a cable reaches a computer that hasn't started", ["sender", "receiver", "switch-box"],
             option("network-kvm", "Over the network, by this program", "Free, and nothing on the desk.", "Both computers must be running and on one network."),
             option("monitor-kvm", "Through a monitor with a built-in switch", "Some Dell monitors have one.", "A cable from each computer to the monitor."),
             option("switch", "With a switch box", "Works on a black screen too.", "It costs money, and a cable goes to each computer.")),
    category("connection", "How the two computers meet", "The program needs a way between them.", "The same network, or a USB connection", ["network"],
             option("same-lan", "The same office network", "The usual way.", "Three ports have to be open: 5566, 5567 and 5568."),
             option("usb-link", "A USB connection", "Dell names it as the other way.", "Dell's page gives no details.")),
    category("permission", "Permission", "A computer that takes key presses from the network has to trust the sender.", "Runs out after a year", ["receiver"],
             option("pin", "With a PIN", "You type it once on each side.", "Renew it every year, or the sharing stops."),
             option("by-monitor", "Through the monitor", "For computers plugged into the same Dell monitor.", "No PIN to type."),
             option("forbidden", "Forbidden by the company", "The IT department can leave the feature out.", "Then a switch box is the only choice.")),
    category("files", "Files", "They can go the same way as the keys.", "Encrypted on the way", ["network"],
             option("files-on", "Allowed", "Copy here, paste there.", "Uses a port of its own, 5568."),
             option("files-off", "Switched off", "For computers whose files must stay apart.", "The keyboard still works.")),
    category("spare", "A second way in", "For the minutes in which the program isn't running.", "Needed after every restart that asks a question", ["old-keys"],
             option("drawer", "An old keyboard in the drawer", "Costs nothing.", "It has to be fetched and plugged in."),
             option("built-in", "The laptop's own keys", "If the second computer is a laptop, it has a keyboard.", "The best case for this program."),
             option("no-spare", "None", "Fine until the first question.", "Then the computer waits for you.")),
]
