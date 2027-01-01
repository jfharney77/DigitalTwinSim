"""Two networks: one where a single mark is enough, and one where turning it on in a hurry would stop everybody. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("school", "A school with one server and many sockets", "40 computers in two rooms, and pupils who bring things along.",
         ["In the past year somebody plugged in a router from home three times. Each time a good part of a class had addresses that led nowhere, and finding the box took a lesson.",
          "The server has hung on the same port for years. So the work is done in a minute: mark that port, then turn the function on. From then on a router from home is heard by nobody, and no lesson is lost.",
          "The school sticks a label on the cable of the server. Whoever moves it reads that the mark has to move too."],
         [item("function", "on", 1, "After the port has been marked."), item("trust", "server-port", 1, "One port, labeled."), item("sender-check", "check-on", 1, "All computers hang on the switch."),
          item("bindings", "learned", 40, "One entry for each computer."), item("pair", "single", 1, "One switch for both rooms."), item("rogue", "fetch", 3, "So many last year.")],
         [("Ports to mark", "1"), ("Computers a false server can reach", "none"), ("If the mark is forgotten", "all 40 without an address")]),
    case("branch-office", "An office whose addresses come from far away", "Two switches in a pair, a router that passes the requests on, and the server in another town.",
         ["Here the answers of the real server come in by the cable to the router. That is the port to mark, on both switches. If one is forgotten, whoever hangs on that switch gets nothing.",
          "The router also puts its own address on the outside of each request. The check of the sender would see two different ones, so it has to be turned off here, as Dell's article says for such networks.",
          "This office shouldn't turn the function on for everybody at a quarter to eight. It should begin with one virtual network in the evening, look whether computers get an address, and only then go on. If nobody "
          "has ever plugged in a strange box, it may also leave things as they are."],
         [item("function", "on", 1, "For one virtual network at first."), item("trust", "uplink", 2, "On both switches."), item("sender-check", "check-off", 1, "A router passes the requests on."),
          item("bindings", "by-hand", 6, "Printers with addresses of their own."), item("pair", "pair-of-two", 2, "The case from the forum."), item("rogue", "fetch", 1, "If the count shows one.")],
         [("Ports to mark", "2, one on each switch"), ("Check of the sender", "off"), ("Turned on", "in the evening, step by step")]),
]
