"""Two workplaces, one with fixed desks and one without. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("clinic", "A clinic with fixed desks", "Fifty people at reception and in the offices, each with a desk of their own. They lock the PC whenever they stand up.",
         ["In this clinic people sign in forty times a day. A PIN takes about four seconds and a finger about one, so each person saves two minutes a day. For fifty people that is more than an hour and a half, every day, for "
          "$2,250 once.",
          "Time isn't the real reason. At a reception desk a patient can watch somebody type a PIN. Nobody can copy a finger by looking at it.",
          "The clinic sets up the mice on one morning, and has its IT lock the setting for the protection. Without that, the first person with a webcam that doesn't work for signing in would switch it off."],
         [item("sign-in", "this-mouse", 50, "One for each desk."), item("switch", "company", 1, "So that it stays on."), item("passkeys", "make-again", 50, "On the same morning."), item("camera", "no-camera", 50, "The finger is enough."),
          item("sharing", "one-each", 50, "Everybody has their own desk."), item("passing-on", "remove-first", 1, "Part of the last day at work.")],
         [("Cost", "$2,250"), ("Time saved", "about 1.7 hours a day in all"), ("Must be locked", "the setting for the protection")]),
    case("open-office", "An office where nobody has a desk", "120 people share 80 desks and sit somewhere else every day.",
         ["At 80 desks the mice would cost $3,600. On the first morning everybody sets up a finger. On the second they sit at another desk and type a PIN again.",
          "To be known everywhere, each of the 120 people would have to set up a finger at each of the 80 desks. That is 9,600 times, and no page says how many fingers a mouse can hold.",
          "This office should not buy the mouse. A small security key on the key ring goes where the person goes. A simple one costs $29, everybody needs a second one in a drawer at home, and it works at any desk."],
         [item("sign-in", "security-key", 240, "Two for each person."), item("switch", "company", 1, "The protection stays on."), item("passkeys", "make-again", 120, "They live on the key now."), item("camera", "no-camera", 80, "Not needed."),
          item("sharing", "no-own-desk", 1, "The reason not to buy the mouse."), item("passing-on", "keep-inside", 1, "No mice to pass on.")],
         [("Setting up every finger everywhere", "9,600 times"), ("Better here", "a key on the ring"), ("Mice to buy", "none")]),
]
