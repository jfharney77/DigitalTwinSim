"""Two buyers, one large enough for such a box and one not. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("film-archive", "A film archive with twenty of them", "An archive has about 40 petabytes of film to keep, with two copies of everything.",
         ["Two copies make 80 PB. Twenty boxes hold 98, so there is room for three dead ones. In this archive one box is a twentieth of the whole. When it dies, the nineteen others share the copying. If each gives 100 Gb/s to it, that is 1,900 Gb/s together, and the 4,915 TB are safe again in under six hours.",
          "This is where the box makes sense. The archive saves room and power every day, and films are written once and read often, which suits drives that may not be rewritten much. It should still ask for three copies of what cannot be replaced."],
         [item("drives", "e3l-245", 400, "Twenty in each box."), item("boxes", "many-large", 20, "One is a twentieth."), item("network", "net-400", 20, "A quarter of each for the copying."), item("copies", "two-copies", 1, "The sum above."),
          item("room-left", "one-box-free", 3, "18 PB stay free."), item("supplies", "psu-1800", 40, "Two in each box.")],
         [("Boxes", "20"), ("One dead box, safe again after", "under 6 hours"), ("Rack units", "20")]),
    case("small-firm", "A small firm that needs two", "A firm has 4 petabytes of measurements. Two of these boxes would hold them twice, and the offer looks tidy.",
         ["With two boxes, each one is half of everything. When one stops, even for an update, all of the data has one home. There is no third box to copy to, so nothing can begin until a new one arrives, and then the copying takes 22 hours on top.",
          "The same amount in twenty smaller boxes costs more room and more power, and a dead one is an hour's work for the others. For this firm that is the better order. If it must be the large boxes, it should buy four of them and fill them half."],
         [item("boxes", "many-small", 20, "Each fault stays small."), item("drives", "e3s-61", 8, "In each box, smaller drives and fewer."), item("network", "net-400", 1, "Shared by the cluster."), item("copies", "two-copies", 1, "As planned."),
          item("room-left", "one-box-free", 1, "One small box's worth.")],
         [("With two R8815", "all data on one box after a fault"), ("Copying 4 PB", "22 hours, once a new box is there"), ("Better", "many smaller boxes")]),
]
