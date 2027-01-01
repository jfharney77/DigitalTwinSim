"""An office that lets one tool do it, and a freelancer with one laptop and no number. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("insurance-office", "An insurance office with 200 laptops", "An insurance office bought 200 laptops of one kind and wants them up to date without a bad morning.",
         ["If all 200 stopped, 185 calls of ten minutes would be almost 31 hours of reading out digits. Fifteen people would lose what was on their laptops. So the office lets Dell's tool bring every BIOS.",
          "It still collects the numbers first. In 185 cases they are in the company's account. The other 15 laptops were set up by hand two years ago. Somebody visits them while they still start, and prints the number. That is an afternoon's work, and after a blue morning it "
          "can't be done any more.",
          "Then five laptops get the update, and the rest a day later. The users are asked to restart the same evening, because the lock stays suspended until they do."],
         [item("channel", "by-dell-tool", 200, "It tells the lock."), item("lock-state", "suspended", 200, "For one evening."), item("escrow", "company-account", 200, "After the 15 were fetched."), item("rollout", "five-first", 5, "A cheap look at the morning."),
          item("recovery", "type-key", 1, "For the one that will ask anyway."), item("files", "files-elsewhere", 1, "On the office's server.")],
         [("Calls", "none expected"), ("Numbers missing", "15 before, none after"), ("Spent", "one afternoon")]),
    case("freelancer", "A translator with one laptop", "A translator works alone, lets Windows do all updates, and didn't know that the disk was locked.",
         ["Many new laptops come with the lock already on. The translator finds out on the morning when the screen asks for 48 digits. Nothing is broken, and the work of a year is behind that screen.",
          "The number may be in the Microsoft account that was used to set the laptop up. It takes another computer or a telephone to look. If it isn't there, no shop can open the disk.",
          "This person doesn't need another tool or a dearer laptop. They need ten minutes today, while the laptop still starts: look up the number, write it down, put it in a drawer, and copy the files somewhere else."],
         [item("channel", "by-hand", 1, "After looking up the number."), item("lock-state", "suspended", 1, "By hand, as Dell describes."), item("escrow", "on-paper", 1, "In a drawer, not in the bag."), item("recovery", "type-key", 1, "If it ever asks."),
          item("files", "files-elsewhere", 1, "A copy every evening.")],
         [("To buy", "nothing"), ("To do", "ten minutes, today"), ("Without the number", "an empty laptop")]),
]
