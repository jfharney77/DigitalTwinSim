"""One company for which a warning is worth a lot, and one for which it is worth little. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("on-the-road", "A thousand consultants on the road", "Their laptops are in trains and at clients. A dead disk means a lost day and an embarrassed face.",
         ["Here the two mistakes don't weigh the same. A needless exchange costs an hour in a hotel lobby. A disk that dies in front of a client costs the day. So this company acts on every warning and shrugs "
          "at the yellow squares.",
          "The first thing it does is count. The laptops without the program turn out to be those that are never in the office, which are the ones that matter most. In the invented figures under the map, "
          "going from 800 laptops to 1,000 saves six more disks a year.",
          "The second thing is a name. Warnings go to one person each day, and somebody stands in when that person is away. And the files are copied every night, because some disks give no sign at all."],
         [item("act-on", "act-all", 1, "A needless exchange is cheap here."), item("coverage", "at-the-factory", 1, "New laptops arrive with it."), item("forward", "straight-on", 1, "Dell calls the desk."),
          item("plan", "prosupport-plus", 1000, "They get dropped as well."), item("parts", "ahead", 1, "Disks and batteries."), item("backup-too", "nightly-copy", 1, "For the ones without a sign.")],
         [("Worse mistake", "a disk that dies in use"), ("So the line is", "lenient"), ("Read by", "a named person, daily")]),
    case("school", "A school with a shelf of spares", "Three hundred laptops that never leave the building. Every file is on a server at night.",
         ["When a disk dies here, a pupil takes another laptop from the shelf and goes on. Nothing is lost, and the teacher hardly notices. Knowing it a week earlier is worth very little.",
          "The school already has what the warnings are meant to replace. It can stay with the plan it has, mend the dead ones in the holidays and spend the difference on five more spares. If the plan it has "
          "includes the program, it costs nothing to switch on."],
         [item("backup-too", "spare-shelf", 1, "Ten laptops, already there."), item("plan", "basic", 300, "Enough here."), item("coverage", "rolled-out", 1, "If the plan ever changes."),
          item("parts", "afterwards", 1, "They notice by themselves.")],
         [("Cost of a dead disk", "ten minutes"), ("Worth of a warning", "little"), ("Better spent on", "spares")]),
]
