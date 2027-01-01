"""Two buyers: one for whom the reminder works, and one who should leave it off. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("joinery", "Twenty computers among the sawdust", "A joinery with a computer at every large machine, all switched off at six in the evening.",
         ["They fitted filters and waited. After three weeks somebody looked at them, after five weeks again, and after six and a half they were gray all over. So now they know their own number, 45 days, and nobody else could have told them.",
          "They chose 30, the next number below it. The message comes on a morning, the brush hangs beside the machine, and it is done in a minute. In 90 days that is 60 messages for 20 computers, and every one of them is right."],
         [item("filter", "filter-on", 20, "Sawdust all day."), item("days", "days-short", 20, "30, because 45 was too long."), item("who", "who-rooms", 1, "They looked for six weeks."), item("restart", "restart-daily", 20, "Off at six."),
          item("instead", "instead-look", 20, "A glance now and then.")],
         [("Full after", "45 days here"), ("Reminder", "every 30 days"), ("Filters that get full", "none")]),
    case("call-center", "Sixty computers that never rest", "A call center in clean rooms, with desktops that run day and night. Half of them have a filter, and nobody remembers why.",
         ["Here the reminder can only annoy. The computers are restarted when an update asks for it, at any hour, and then the message stands in front of somebody who has a customer on the line. Half of them have no filter to clean.",
          "They should leave it off everywhere. The cleaning company can do the 30 filters twice a year, along with the keyboards. It costs one line in a contract. And for the next order they should ask whether clean rooms need a filter at all."],
         [item("filter", "filter-none", 30, "Half have none, and don't miss it."), item("days", "days-off", 60, "As delivered."), item("who", "who-rooms", 1, "One walk was enough."), item("restart", "restart-never", 60, "They run day and night."),
          item("instead", "instead-plan", 2, "Twice a year, with the keyboards.")],
         [("Messages", "none"), ("Filters cleaned", "30, twice a year"), ("The reminder", "stays off")]),
]
