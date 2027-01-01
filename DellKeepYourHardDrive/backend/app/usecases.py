"""One buyer who needs the service and one who may not. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("clinic", "A clinic with older servers", "The drives don't encrypt, and every one of them holds patients' names.",
         ["The clinic expects its drives to fail now and then, and it can't know beforehand which of them will still answer. In the story here 26 of 40 don't. Each of those would be a parcel with patients in it.",
          "The service is worth its fee, but it can be bought only for servers that haven't lost a drive yet. The first job is to go through the list of servers and find out which ones are already too late. For those, the clinic should "
          "ask whether its support contract includes keeping the drives.",
          "Then it needs a cupboard with a lock, a list, and a date in the calendar on which a shredding firm comes. Without these three the drives have only been moved to another place where they can be lost."],
         [item("cover", "keep-drive", 1, "For every server that can still get it."), item("day", "before-failure", 1, "The servers are already there. Hurry."), item("encryption", "no-encryption", 1, "What the old servers have."),
          item("custody", "locked-list", 1, "One person is named."), item("ending", "shred-here", 1, "Twice a year, with a paper for the file.")],
         [("Drives on the road", "none, where the service came in time"), ("New work", "a list, a lock and a shredder")]),
    case("cloud-firm", "A cloud firm that encrypts everything", "Thousands of drives, all of them encrypting, with the keys on another system.",
         ["A dead drive from this firm is noise to anyone who opens it. All forty in the story could go back without a second thought, and nobody would have to run a cupboard.",
          "So this buyer probably doesn't need the service. The money is better spent on making sure that every drive really encrypts and that the keys really are elsewhere. One rack that was set up in a hurry without it would "
          "bring the whole question back.",
          "Some contracts with customers demand that no drive leaves the building at all, encrypted or not. Then the service is needed after all, because of the contract and not because of the data."],
         [item("cover", "no-cover", 1, "Unless a customer's contract says otherwise."), item("before-return", "return-as-is", 1, "Unreadable without the key."), item("encryption", "self-encrypting", 1, "In every server, and checked.")],
         [("Readable drives sent back", "none"), ("Drives to guard", "none")]),
]
