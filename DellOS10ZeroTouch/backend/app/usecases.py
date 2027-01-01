"""A hall full of switches and an office with two. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("new-hall", "Forty switches in a new hall", "Nothing is running yet, and the hall has a network of its own.",
         ["By hand this is 10 hours with a cable. Preparing the two servers takes two hours in this story, and then forty switches set themselves up while the crew has coffee.",
          "The hall is closed and nothing else is connected, so there is nobody who could give a wrong answer. What remains is the file. This buyer lets one switch ask first and reads what it "
          "made of it, and only then switches on the other 39. When the hall goes into use, the feature is turned off on all forty."],
         [item("way", "ask", 40, "Two hours and not ten."), item("address", "own-server", 1, "Taken away again afterwards."), item("files", "system-too", 40, "All on the same version."),
          item("rollout", "one-first", 1, "A wrong digit stays in one."), item("place", "own-network", 1, "Nobody else can answer."), item("after", "switch-off", 40, "Before the hall is in use.")],
         [("Time", "2 hours of preparation, not 10 of typing"), ("Who can answer", "only the two servers")]),
    case("two-in-an-office", "Two switches for an office", "A law firm replaces two switches in a cupboard, in a network that is in use.",
         ["Two switches are half an hour with a cable. Preparing the servers would take four times as long, for two switches that will not be touched again for years.",
          "The network is also full of other people's laptops. This buyer should type the settings, check that the feature is off, and not think of it again. The way starts to pay from about "
          "eight switches, and at eight it only breaks even."],
         [item("way", "type", 2, "Half an hour."), item("address", "existing", 1, "Left as it is, with no extra line."), item("files", "settings-only", 2, "Typed, not fetched."),
          item("rollout", "one-first", 1, "Replace one, look, then the other."), item("place", "office-network", 1, "The reason not to ask."), item("after", "switch-off", 2, "Make sure of it.")],
         [("Time", "30 minutes, not 2 hours"), ("Who can answer", "nobody is asked")]),
]
