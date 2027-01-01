"""Two buyers on either side of the question. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hospitals", "9,000 laptops and an auditor", "A hospital group has to show who can change the settings below Windows.",
         ["With one password there would be 9,000 places to look for it, and laptops get stolen every month. With sealed orders the answer to the auditor is short: two "
          "keys, in two safes, in two buildings. Nothing on a laptop can give an order.",
          "The work is in the beginning. Both patterns have to reach every laptop, and the ones that are too old have to be counted and written down. If one laptop in ten "
          "can't take part, that is 900 machines still on a password.",
          "The group also practises the bad day. Once a year it seals an order with the second key only. If that works, a fire costs a day and not the fleet."],
         [item("method", "signed", 1, "Nothing secret on 9,000 laptops."), item("private-key", "own-hsm", 2, "One in each building."), item("spare", "one-spare", 1, "One key can be lost."),
          item("orders", "usb-off", 1, "The first order for everyone."), item("delivery", "own-server", 1, "Laptops come through the group's network."),
          item("rest", "replace-first", 1, "The old ones go first at the next purchase.")],
         [("Copies of a secret on laptops", "0"), ("Keys that can be lost", "1 of 2"), ("Left on a password", "900, if one in ten is too old")]),
    case("small-office", "An office with twelve PCs", "An accountant wants strangers kept out and has nobody for computers.",
         ["For twelve PCs somebody would have to run a server, buy or rent a safe for the key, and remember in five years where it is. The way to lose control of all "
          "twelve is then to lose one key.",
          "Twelve good passwords, one for each PC, on paper in a real safe do the job. A thief who reads one laptop can change one laptop. This office should not buy into "
          "sealed orders until it has somebody to look after the key."],
         [item("method", "own-password", 12, "A different one on each PC, written down."), item("orders", "usb-off", 12, "Set by hand, once."),
          item("rest", "keep-password", 1, "All twelve stay on passwords.")],
         [("PCs one found password opens", "1 of 12"), ("Safes and servers to run", "none")]),
]
