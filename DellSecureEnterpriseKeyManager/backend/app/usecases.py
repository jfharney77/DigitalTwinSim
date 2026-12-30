"""Two buyers: many servers behind shop counters, and one room with one of everything. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

from .engine import opened
from .facts import DRIVES

SHOPS = 60

_stolen = opened(warm=False, was_open=True, key_inside=False, answered=False)
_office = opened(warm=False, was_open=True, key_inside=False, answered=False)
_local = opened(warm=False, was_open=True, key_inside=True, answered=False)

USE_CASES = [
    case("shops", f"A chain with {SHOPS} shops", "Behind every counter stands a server with customers' names and addresses on it.",
         ["These servers stand in back rooms with a cheap lock. Sooner or later one is carried out through the door, whole. With the key in the server, that would be a leak of customers' data. With "
          "the key at head office it is the loss of a server.",
          f"The price is that {SHOPS} servers now lean on one machine. So there is a spare in a second place, and somebody has tried what happens when a shop loses its power while the first key "
          "server is switched off.",
          "A shop whose line to head office is cut can keep selling, as long as its server keeps its power. After a power cut it has to wait for the line."],
         [item("key-place", "key-outside", SHOPS, "One for each shop's server."), item("spares", "spare-elsewhere", 1, "So that one fault does not close sixty shops."), item("distance", "other-building", 1, "Head office."),
          item("controllers", "raid-card", SHOPS, "One in each server."), item("licence", "bundled", SHOPS, "They have Enterprise already."), item("power-order", "keys-first", 1, "Written down, and tested.")],
         [("Drives a thief can read", f"{_stolen} of {DRIVES}"), ("Key servers", "2, in two places")]),
    case("one-room", "An office with one server room", "One room, one rack, and one person who looks after it.",
         ["Here the key server would stand in the same rack as the server it guards. A thief who takes the rack has both. So it adds next to nothing against theft.",
          f"What it does add is a new way to fail. After a power cut both machines start together, and if the key server does not come up, {DRIVES - _office} of {DRIVES} healthy drives stay locked.",
          "This buyer should let the RAID card keep the key. That covers the drive that is thrown out or sent in for repair, which is the likely loss here. The money is better spent on a lock for the door."],
         [item("key-place", "key-inside", 1, "Covers a drive that leaves the room."), item("spares", "no-spare", 1, "There is nothing to spare."), item("controllers", "raid-card", 1, "It keeps the key."),
          item("power-order", "all-at-once", 1, "The server depends on nobody.")],
         [("Open after a power cut", f"{_local} of {DRIVES}"), ("New ways to fail", "none")]),
]
