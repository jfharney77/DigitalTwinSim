"""Two buyers: one who has nobody of its own, and one who already has a team. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("clinic-group", "A group of clinics without a security team", "Six clinics, three people in the computer department, and patients every day.",
         ["If the files are locked, these three have never seen it before and are needed everywhere at once. With 120 hours in the glass, somebody who has seen it is at work about eight "
          "hours after the call, by Dell's targets.",
          "The group writes a date into the diary for month nine. If the year has been quiet by then, half of the hours go into reading back a copy of the patient files. That way "
          "even a lucky year has bought something. It should also ask Dell what an hour beyond the 120 costs, because a large attack can take several hundred."],
         [item("size", "h120", 1, "Room for a middling attack and some advice."), item("place", "remote", 1, "Blocks of four hours."), item("rest", "test-backups", 1, "Patient files first."),
          item("reminder", "date-in-month-nine", 1, "So that nothing lapses unseen."), item("prepared", "contacts", 1, "On paper too."), item("prepared", "access", 1, "Agreed in the first week.")],
         [("First helper", "about 8 hours after the call"), ("Hours at risk of lapsing", "120"), ("Reminder", "month nine")]),
    case("bank-with-a-team", "A bank with its own incident team", "Twelve people are on duty around the clock, and the insurer names a firm that must be called.",
         ["This bank already has what the contract sells: people who know the network and papers that are signed. Its insurer pays only if the named firm does the work. The hours would "
          "most likely lapse, or be used for advice that its own people can give.",
          "It should leave this contract alone. If it wants a fresh pair of eyes on its backups, it can buy a test at a fixed price, with no calendar behind it."],
         [item("instead", "insurer", 1, "The firm is named in the policy.")],
         [("First helper", "on duty already"), ("Advice", "don't buy it")]),
]
