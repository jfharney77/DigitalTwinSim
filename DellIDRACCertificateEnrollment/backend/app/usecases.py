"""A large company that needs it, and a small one that doesn't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hosting", "A hosting company with 1,000 servers", "Its customers demand certificates of 47 days everywhere, and two people look after the machines.",
         ["By hand this would be eight rounds a year at 30 hours each. That is 240 hours, or six weeks of one person's year, for something nobody sees. And the one round that is forgotten makes 1,000 warnings in a week.",
          "So the function is switched on, in about 21 hours. From then on the work is gone. What the two people do with the time is the important part. They write a small check that asks every iDRAC for its status each morning, and asks "
          "the issuing office for a sign of life.",
          "They also set up a second office. If both checks are quiet for a year, they test them by stopping the first office on purpose on a Tuesday morning."],
         [item("way", "automatic", 1000, "Eight rounds a year."), item("life", "short", 1, "The customers want it."), item("office", "two-offices", 1, "One may stop."), item("language", "scep", 1, "Runs with the office they have."),
          item("watching", "daily-check", 1, "Within the days of reserve."), item("margin", "early", 1, "As early as can be set.")],
         [("Work a year", "0 hours, not 240"), ("New duty", "a look every morning")]),
    case("manufacturer", "A factory with 40 servers", "One administrator, and certificates that the firm issues for a year.",
         ["40 times 1 minute and 48 seconds are 72 minutes a year. For that nobody needs a function, least of all one that takes a dearer license on every server.",
          "There is a second thing to say for the round by hand. Once a year somebody opens the page of every server. They find the fan that is complaining and the firmware from four years ago. A machine that renews its own papers isn't "
          "looked at.",
          "This firm should put the date in two calendars, so that one illness doesn't matter, and look again if its certificates ever have to be short."],
         [item("way", "by-hand", 40, "72 minutes a year."), item("life", "a-year", 1, "Allowed inside the house."), item("office", "one-office", 1, "Needed once a year."), item("watching", "daily-check", 1, "Two calendars are enough.")],
         [("Work a year", "72 minutes"), ("Better than a license", "a date in two calendars")]),
]
