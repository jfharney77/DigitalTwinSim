"""What the Data Domain encryption twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The store in the story, in terabytes, and how much of it is replaced by newer backups each month.
STORE = 100
RENEWED = 10
#: Dell's example for the cleaning run that encrypts what is there: terabytes a day on one large system.
DELL_EXAMPLE_PER_DAY = 152

_FAQ = ("Dell, Data Domain: Encryption Frequently Asked Questions", "https://www.dell.com/support/kbdoc/en-us/000019875?lang=en")
_NEW_KEY = ("Dell, Data Domain: Using a New Encryption Key", "https://www.dell.com/support/kbdoc/en-eg/000011057/94644-using-a-new-encryption-key")
_HOW_LONG = ("Dell, Data Domain: Calculating how long encryption at rest takes to apply",
             "https://www.dell.com/support/kbdoc/en-th/000222238/data-domain-calculating-how-long-encryption-at-rest-takes-to-apply")

FACTS = [
    from_dell("Turning encryption on works for data that come in from then on, and it needs a restart of the file system. What is there already is encrypted only after a second command, \"filesys encryption "
              "apply-changes\".", *_FAQ, "2027-01-01"),
    from_dell("The next cleaning then does it: \"all data must be read, uncompressed, compressed, encrypted, and written out to disk\". That makes it \"considerably longer and more resource-intensive than normal\", "
              "and there has to be enough free space.", *_FAQ, "2027-01-01"),
    from_dell("Duplicates are taken out first, and only then are the data encrypted. It costs roughly 1% of space. New backups are 5 to 20% slower, depending on the kind, and restores 5 to 20%.", *_FAQ, "2027-01-01"),
    from_dell("Keys can be changed on a schedule, and Dell recommends one to three months. Old keys stay and can only read. A key that has data can be deleted only after the data have been encrypted with another "
              "key, and the cleaning does that for a key that is marked as no longer safe.", *_FAQ, "2027-01-01"),
    from_dell("After a new key has been added, the old one goes on being used until the file system is restarted.", *_NEW_KEY, "2027-01-01"),
    from_dell("The system can be locked for transport, and then the passphrase is no longer on it. \"If the customer loses the passphrase while the box is locked, they lose their data.\" \"There is no back-door or "
              "alternative way of getting access to it.\"", *_FAQ, "2027-01-01"),
    from_dell("In Dell's example a system with 668 TB encrypts about 152 TB a day, so four to five days for all of it. Encrypting again with another key takes about seven to eight.", *_HOW_LONG, "2027-01-01"),
    worked_out("With a tenth replaced each month, 10 of 100 TB are encrypted a month after the switch was turned, and all of it after ten months. At the speed of Dell's example the cleaning would do 100 TB in "
               "about 16 hours. A smaller system needs longer."),
    illustrative("A store with 100 TB on its disks, of which the oldest 10 TB are replaced by new backups each month. \"Stolen disks\" means the disks of the whole store, since a backup is spread over many of them. "
                 "The two customers on the use-case page are made up."),
]

#: What was built differently from product_specs/DellDataDomainEncryption.md, and why.
CHANGES = [
    "The spec gave 10% and 5% for slower backups. The article read today gives 5 to 10% for the daily ones and 10 to 20% for a first full one, depending on the kind of encryption. The twin uses that.",
    "The spec left open whether old data can be brought over to a new key. They can: a key marked as no longer safe is replaced during the cleaning. This is a choice in the panel.",
    "How long the cleaning takes was open. Dell's article with an example was found, and the twin names it as an example.",
    "Whether a single stolen disk can be read wasn't found out. The twin speaks of the disks of the whole store and says so.",
    "The spec's map has a shelf with people and a trolley. The twin draws the shelf as a hundred squares and the cleaning as a block below it.",
]
