"""An office that needs the counter, and a studio that has to be careful with it. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("office-floor", "An office floor where everybody plugs in cables", "A firm has two hundred desks, and under some of them stand small switches that people brought along.",
         ["Sooner or later somebody will plug both ends of a cable into the same box. Without a limit that stops all two hundred desks at once, and whoever has to look for it finds a dead network and no hint.",
          "The firm looks at its switches for a week. The busiest port has 60 broadcasts in a second. It sets 1,000 at every port to a desk, which is Dell's example and leaves plenty of room. A wrong cable then costs one desk and not the floor.",
          "It also needs somebody who looks at the counts once a day. The storm goes on behind that port until the cable is out, and the one desk there won't work properly before."],
         [item("limit", "measured", 1, "60 on a busy day, so 1,000 is far above."), item("kinds", "broadcasts", 1, "What a loop makes."), item("action", "drop", 1, "What OS10 does."), item("first-net", "with-tree", 1, "The first net stays up."),
          item("ports", "desk-ports", 200, "Where people plug things in."), item("after", "somebody-looks", 1, "Once a day.")],
         [("Desks stopped by a wrong cable", "1, not 200"), ("Honest calls dropped on a normal day", "none"), ("Finds the cable", "a person")]),
    case("video-house", "A studio that sends video to many screens", "A studio sends its programs over the network to a hundred screens at once, as calls to a group.",
         ["Here thousands of such packets a second at one port are ordinary work. With the number from the example the counter would cut into the picture on the first day, and nobody would think of storm control as the reason.",
          "The studio should not copy the example. It can set a limit for calls to everybody and leave the calls to groups alone, or measure them for a week and set that number high above.",
          "In its machine room nobody plugs in cables without being asked, and spanning tree is on. If there is no time to measure, no limit is better there than a wrong one."],
         [item("limit", "measured", 1, "Before anything is switched on."), item("kinds", "groups", 1, "The kind that needs a number of its own."), item("action", "drop", 1, "A dropped packet is a flaw in the picture."),
          item("first-net", "with-tree", 1, "The net that matters here."), item("ports", "no-ports", 1, "In the machine room, until it is measured."), item("after", "somebody-looks", 1, "There is somebody on duty.")],
         [("With the example's number", "broken pictures"), ("First thing to do", "measure a week")]),
]
