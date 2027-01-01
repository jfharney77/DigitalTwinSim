"""What there is to choose around a breakout cable, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("cable", "Kind of cable", "How far the servers are from the switch.", "Both ends are fixed; a damaged wire means a new cable", ["plug-a", *(f"wire-a{i}" for i in range(1, 5))],
             option("copper-2m", "Copper, 2 metres", "$459.00, or $114.75 for each server.", "For servers in the same rack."),
             option("copper-3m", "Copper, 3 metres", "Reaches the bottom of a tall rack.", "Thicker, and harder to bend."),
             option("optical-10m", "Optical, 10 metres", "$1,407.60, or $351.90 for each server.", "For the end of a row. Glass doesn't like to be bent sharply.")),
    category("split", "Splitting the port", "The switch must be told.", "All four parts have the same speed", ["switch-a", "switch-b"],
             option("four-25", "4 x 25 Gb/s", "What this cable is for.", "Four names, four settings."),
             option("four-10", "4 x 10 Gb/s", "For older servers.", "The port then gives 40 of its 100 Gb/s."),
             option("unsplit", "Not split", "One link of 100 Gb/s.", "Needs another cable. For links between switches.")),
    category("homing", "Ways out of each server", "How many plugs a server hangs on.", "A second way needs a second socket in the server", ["server-1", "server-2", "server-3", "server-4"],
             option("one-switch", "One cable, one switch", "Cheapest.", "One plug can take four servers off."),
             option("two-cables-one-switch", "Two cables, one switch", "A cable can be changed in peace.", "A restart of the switch still takes everything."),
             option("two-switches", "Two cables, two switches", "No single plug and no single switch takes a server off.", "Twice the cables, and half the links idle on a good day.")),
    category("spare", "Spare cable", "What a repair takes.", "There is no repair but a new cable", ["shelf"],
             option("on-the-shelf", "One on the shelf", "The outage is as long as the walk.", "Another $459."),
             option("order-then", "Ordered when needed", "Nothing on the shelf.", "With one switch, up to four servers wait for the parcel.")),
    category("instead", "Doing without", "Four separate cables.", "Four ports of 25 Gb/s in the switch", ["switch-a", "wire-a1"],
             option("four-cables", "Four cables of 25 Gb/s", "Each can be changed on its own.", "Four plugs and four ports. Right where the switch has them anyway."),
             option("breakout", "One breakout cable", "One plug and one port.", "The four share their repair.")),
]
