"""A house where no socket may be added, and a workshop full of them. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("listed-house", "A listed house", "A museum in an old house wants a radio, a telephone and a camera in a hall where no new socket may be put in.",
         ["A network cable may run behind the skirting board. A power line may not. So the switch hangs above a door and lives off two network cables from the cellar.",
          "The three devices take 37 W. One cable would leave 25 for them and the camera would stay dark, so the second cable is laid on the same day. Then 75 W are there and 38 "
          "stay free.",
          "When the cellar loses its power, the hall has no telephone. The museum puts a battery behind the big switch in the cellar, and that one battery covers the hall as well."],
         [item("feeding", "two-cables", 2, "37 W don't fit on one."), item("adapter", "no-adapter", 1, "There is no socket."), item("above", "sixty", 1, "In the cellar, with a battery."),
          item("devices", "radios", 1, "18 W."), item("devices", "phones", 1, "7 W."), item("devices", "cameras", 1, "12 W."), item("order", "phone-first", 1, "To call for help."),
          item("place", "wall", 1, "Above the door.")],
         [("For devices", "75 W, of which 37 are used"), ("Goes dark with the cellar", "yes"), ("Verdict", "a good fit")]),
    case("workshop", "A workshop with sockets everywhere", "A carpenter wants eight cameras, and there is a socket under every bench.",
         ["Eight cameras at 12 W are 96 W. Two cables leave 75, so two cameras would stay dark. With the adapter the switch hands on up to 137 W by the spec sheet, and all eight run.",
          "But then the talent this switch is bought for is not used. A plain eight-port switch with a power cord does the same, and it doesn't need a big switch with 60 W ports "
          "above it. This buyer should compare prices first. The N1108EP-ON was 1,491.76 dollars in November 2026.",
          "One reason remains. With adapter and cable together, the cameras go on in part when a fuse blows in the workshop: two cameras on one cable, six on two."],
         [item("feeding", "one-cable", 1, "As a reserve."), item("adapter", "with-adapter", 1, "There is a socket."), item("above", "sixty", 1, "Only if the reserve is wanted."),
          item("devices", "cameras", 8, "96 W."), item("order", "camera-first", 1, "Nothing else hangs on it."), item("place", "wall", 1, "Above the benches.")],
         [("For devices", "137 W, of which 96 are used"), ("Goes dark with the cabinet", "no"), ("Verdict", "price a plain switch first")]),
]
