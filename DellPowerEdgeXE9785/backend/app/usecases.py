"""Two buyers on either side of the question. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("university", "A university with an ordinary computer room", "Sixteen chips for its researchers, in a room with cool air and no pipes.",
         ["Sixteen chips are two servers, and two are what a rack with 40 kW takes. The rack looks half empty in the photo, and nobody has paid for that space twice: with "
          "servers of three units it would hold two as well.",
          "Pipes would cost a building project and a year. For two servers they bring nothing. The university puts blank panels over the free half and spends its effort on the "
          "cooling, because 35 kW of heat from one rack is a lot for a room like this.",
          "If a third server is ever wanted, it goes into a second rack. That costs floor, and in this room there is floor."],
         [item("chips", "mi355x", 2, "Sixteen chips in two servers."), item("cooling", "air", 2, "The room has no pipes."), item("rack-power", "kw-40", 1, "What the room gives."),
          item("supplies", "two-feeds", 2, "One feed may fail."), item("floor", "two-in-rack", 1, "345 kg."), item("rest-of-rack", "blank", 1, "Stops warm air from flowing back.")],
         [("Servers in the rack", "2"), ("Power in use", "34.8 of 40 kW"), ("Units empty", "20, for nothing lost")]),
    case("new-hall", "A new hall built for liquid", "A company builds for a thousand chips, with pipes to every rack.",
         ["A thousand chips are 125 servers. With air and 90 kW a rack, four go into each, and that makes 32 racks, every one full to the top. Each still has 20 kW that "
          "nothing can use, 640 kW in the whole hall.",
          "This company should not buy the XE9785. It has paid for the pipes already, and with the version of three units a rack ends where its power ends and not at "
          "its height. The tall server was made for rooms without pipes."],
         [item("chips", "mi355x", 125, "A thousand chips."), item("cooling", "liquid", 125, "The pipes are there."), item("rack-power", "kw-90", 32, "What each rack would get."),
          item("floor", "four-in-rack", 32, "What air would put on the floor.")],
         [("Racks with the air version", "32, all full"), ("Power left over in them", "about 640 kW"), ("Better choice", "XE9785L, with liquid")]),
]
