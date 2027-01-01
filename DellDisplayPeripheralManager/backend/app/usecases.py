"""Two desks: one made for the program, one it can't serve. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("developer", "An office laptop beside a test machine", "A developer writes on one computer and tries things out on another, on the same network.",
         ["All day long a line has to be typed on the test machine, or a file copied over. The program does that for nothing, and the desk stays clear.",
          "The test machine restarts often, and sometimes it stops with a question. In the ten minutes of this page that costs three. So a small keyboard stays plugged into the "
          "test machine, behind the screen. With that, the program is the right choice.",
          "Once a year the permission runs out. A line in the calendar saves a puzzled morning."],
         [item("sharing", "network-kvm", 1, "Free, and both are on one network."), item("connection", "same-lan", 1, "Two sockets in the same wall."), item("permission", "pin", 1, "Typed once, renewed yearly."),
          item("files", "files-on", 1, "Builds go across."), item("spare", "drawer", 1, "It stays plugged in here.")],
         [("Cost", "nothing"), ("After a restart with a question", "the spare keyboard"), ("Desk", "no box, no extra cables")]),
    case("visitor", "A visitor's laptop on the guest network", "A consultant brings a laptop and wants to use the big keyboard at a borrowed desk.",
         ["The office puts visitors on a network of their own, so that they can't reach its computers. The two copies of the program can't meet there, and no key gets across. "
          "Changing that would mean giving up the wall between guests and the office, which no IT department should do for a keyboard.",
          "A switch box doesn't care about networks. Neither does a monitor with a built-in switch. If one stands on the desk already, a single cable is all the visitor needs."],
         [item("sharing", "monitor-kvm", 1, "Already on the desk."), item("permission", "forbidden", 1, "Guests stay on their own network."), item("files", "files-off", 1, "Nothing of the office's goes across."),
          item("spare", "built-in", 1, "The laptop has keys.")],
         [("Keys that get across with the program", "none"), ("With a cable", "all of them"), ("Right choice", "not this program")]),
]
