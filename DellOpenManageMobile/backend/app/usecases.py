"""Two owners on either side of the choice. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("shop-chain", "A server in every back room", "A chain of shops has one server in each of 200 shops and three technicians on the road.",
         ["There is no trolley in the back room of a shop, and often no table to put a screen on. When the shop's network is down, the head office sees nothing, and the technician "
          "who drives there carries only a phone.",
          "That is where the radio pays. A press on the button shows the log and the server's health with no cable and no network. For a new shop, the technician sets the "
          "address the same way and drives on.",
          "One rule goes with it. Shop staff walk past the server every day, so reading asks for a password here, and the radio goes to sleep after a few minutes."],
         [item("panel", "with-radio", 200, "Ordered with every server."), item("allowed", "read-write", 200, "Technicians set addresses with it."),
          item("reading", "ask-to-read", 200, "Anybody can reach the button."), item("sleep", "short-sleep", 200, "A visit takes minutes."), item("first-day", "by-phone", 200, "One visit, no cable.")],
         [("Trolleys", "none"), ("Reach with the shop's network down", "by phone"), ("Radios to guard", "200")]),
    case("locked-hall", "A hall that lets no phone in", "A payment company keeps its servers behind two doors, and phones stay in a locker outside.",
         ["Here the radio can't do its work, because the phone never gets near it. It would only be one more way in that an auditor asks about.",
          "Its management network is built first and hands out addresses, so a new server is reached from the desk within minutes. For the bad night there are two network boxes, and "
          "one trolley in the hall.",
          "This company should order the plain panel. Where servers already have the radio, the setting is \"nothing\"."],
         [item("panel", "without-radio", 80, "No phone, no radio."), item("allowed", "disabled", 12, "For the older servers that have one."), item("first-day", "by-network", 80, "The network is ready first."),
          item("daily", "browser", 1, "From the desk.")],
         [("Trolleys", "1"), ("Radios awake", "none"), ("Better choice", "the plain panel")]),
]
