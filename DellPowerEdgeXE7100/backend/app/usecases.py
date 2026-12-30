"""Two buyers of eight servers, one of whom should buy differently. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("film-archive", "A film archive that will not move", "An archive wants to keep forty years of film on disks, in a basement with a concrete floor.",
         ["The archive needs space more than anything else, and it will stay in its basement. Eight servers with 800 disks fit in one rack. Standing, that is 1,296 kg, and 64 are left.",
          "The empty rack goes down first and is set on its feet. Then the servers follow one at a time on a lifting table. Nobody ever has to know what the rack weighs on its wheels.",
          "What the archive gives up is a second thought. If the basement is ever rebuilt, the disks come out before the rack does."],
         [item("filling", "in-place", 1, "The rack goes down empty."), item("count", "eight", 8, "As many disks as the rack takes."), item("sleds", "one-wide", 8, "An archive is read slowly."),
          item("disks", "full", 8, "Forty years of film."), item("floor", "solid", 1, "Concrete, and level."), item("delivery", "empty-rack", 1, "Rack first, servers after.")],
         [("Standing", "1,296 of 1,360 kg"), ("May be rolled", "no"), ("Disks", "800")]),
    case("moving-firm", "A firm that moves its machines about", "A company rents rooms in several buildings and moves its racks every year or so.",
         ["Eight servers in one rack would mean carrying hundreds of disks out by hand at every move. This firm should stop at six in a rack. That is 887 kg, which may be rolled, and it leaves room for "
          "lighter equipment on top, up to 133 kg.",
          "For 800 disks it then needs a second rack. It pays for that once, and for the other way it would pay at every move. Ordering the rack filled from the factory is no way out with this "
          "rack, since shipping has its own limit."],
         [item("filling", "unpacking-room", 2, "Six at a time can be rolled."), item("count", "six", 6, "The first rack stops here."), item("sleds", "two-half", 8, "Each half serves one client."),
          item("disks", "full", 8, "100 in each."), item("floor", "raised", 1, "Check the tiles in every building."), item("delivery", "empty-rack", 2, "The rack is not rated for shipping full.")],
         [("Rolling", "887 of 1,020 kg"), ("Racks", "2, not 1"), ("Disks to carry at a move", "none")]),
]
