"""Two halls without a cooling machine, one in a cool town and one in a hot one. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("cool-town-hall", "A hall in a cool town", "A web firm by the sea runs 60 servers and would like to do without a cooling machine.",
         ["In its worst summer of the last ten the air at the servers was above 42 °C for 120 hours. That is 1.4% of a year against an allowance of 10%, so even three such summers' worth in one year would bring no message.",
          "The firm still turns on the alerts by mail. The count covers any twelve months and not a calendar year, so a late summer and an early one can fall into the same sum."],
         [item("cooling", "outside-only", 1, "The weather allows it."), item("climate", "cool-town", 1, "120 warm hours in the worst year."), item("licence", "enterprise", 60, "To read the hours of each server."),
          item("alerts", "mail-alert", 1, "Somebody should see a warning."), item("class", "extended-build", 60, "Without it the plan is not allowed.")],
         [("Hours used", "120 of 876"), ("Message", "none")]),
    case("hot-town-hall", "A hall in a hot town", "A printing house wants to save its cooling machine, and June alone brings 500 warm hours.",
         ["Outside air alone uses up the allowance by September, as in the story. From then on nothing helps except cold air and waiting for last June to be a year old. This buyer shouldn't do without the machine.",
          "What works is a machine that starts when the air at the servers nears 42 °C. It stands still for most of the year, and the allowance stays there for the day on which the machine itself fails."],
         [item("cooling", "outside-with-help", 1, "The machine runs on the hot days only."), item("climate", "hot-town", 1, "500 warm hours in June."), item("licence", "enterprise", 20, "The plan rests on the numbers."),
          item("alerts", "mail-alert", 1, "8% has to reach a person."), item("class", "extended-build", 20, "For the hours that are still warm.")],
         [("With outside air only", "876 hours by 20 September"), ("With the machine's help", "close to none")]),
]
