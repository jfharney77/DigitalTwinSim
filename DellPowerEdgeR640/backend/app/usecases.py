"""One rack where thin wins and one where it does not. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.poweredge import case, item

USE_CASES = [
    case("web-tier", "Twenty web servers in half a rack", "A travel site needs many processors and almost nothing else.",
         ["The site's work is processors and memory. Its data lives on another system, so each server needs a network connection and two boot drives. "
          "Nothing would ever go in the other seven slots of a taller server.",
          "Twenty R640s fill half a rack. The other half is paid for once and left for growth, provided the power and cooling can feed it."],
         [item("processors", "gold-general", 2, "Cores for page requests."), item("memory", "rdimm", 12, "Every channel once."),
          item("drives", "front-10", 1, "Two are enough; the rest is room."), item("raid", "hba330", 1, "Nothing to protect locally."),
          item("expansion", "slots-3", 1, "One is used."), item("network", "ndc-25", 1, "All the data comes over it."),
          item("power", "psu-750", 2, "Two circuits."), item("management", "idrac-enterprise", 1, "Twenty identical machines.")],
         [("Rack space", "20U instead of 40U"), ("Slots needed", "one per server")]),
    case("card-heavy", "A storage gateway that outgrew 1U", "Three fast cards fit. The fourth is the problem.",
         ["A video archive's gateway needs two Fibre Channel cards, two 100 GbE cards and a card for encryption. That is five, and the R640 stops at three.",
          "This is the build to read before choosing by height alone: the rack unit saved would have to be given back, twice, as a second server."],
         [item("processors", "gold-general", 2, "Two sockets, to bring all the slots to life."), item("memory", "rdimm", 12, "Every channel once."),
          item("drives", "front-4", 1, "Local logs only."), item("raid", "h740p", 1, "Protects them."), item("expansion", "slots-3", 1, "Full, and still two short."),
          item("network", "ndc-25", 1, "Management traffic."), item("power", "psu-750", 2, "Either carries it."), item("management", "idrac-enterprise", 1, "Remote site.")],
         [("Cards wanted", "5"), ("Slots there are", "3"), ("The honest answer", "an R740")]),
]
