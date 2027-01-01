"""Two buyers on either side of the idea. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("shared-desks", "A thousand desks that belong to nobody", "Staff come in two days a week and sit wherever there is room.",
         ["Every day a dock meets a different laptop, and some desks see nobody for a week. With wired docks an update reaches a dock only when somebody happens to sit "
          "there long enough. Nobody owns the job.",
          "With smart docks the company pays once: each dock has to meet a managed laptop or a prepared network cable. In the example 900 of 1,000 do so in the first week, "
          "and on Sunday night 880 are updated with nobody in the building.",
          "The last hundred are the ones to plan for. A network cable at each of those desks costs a walk, once."],
         [item("dock-kind", "smart-sd25", 1000, "Updated without a laptop."), item("enrolment", "by-pc", 900, "They meet a managed laptop in the first week."),
          item("enrolment", "by-lan", 100, "The desks nobody came to."), item("schedule", "at-night", 1, "Sunday at 02:00."),
          item("network-safety", "own-network", 1, "A thousand new devices, kept apart."), item("desk", "two-screens", 1000, "The common desk.")],
         [("Updated the first night", "880 of 1,000"), ("Time by hand saved", "about 66 hours of waiting")]),
    case("twelve-people", "An office of twelve who dock every day", "The same people sit at the same desks from Monday to Friday.",
         ["Every dock has a laptop on it that is switched on for eight hours a day. A wired dock takes its updates through that laptop, so the radio would solve a problem this "
          "office does not have.",
          "Twelve docks are under an hour of update time even if one person does them all. The smart dock would add twelve devices to the Wi-Fi and a console to learn. "
          "This office should buy the wired one."],
         [item("dock-kind", "wired-dock", 12, "The laptops are always there."), item("enrolment", "not-enrolled", 12, "Nothing to enrol."),
          item("laptop-power", "dell-laptop", 12, "Up to 130 W each."), item("desk", "two-screens", 12, "The common desk.")],
         [("All twelve by hand", "54 minutes"), ("New devices on the Wi-Fi", "none")]),
]
