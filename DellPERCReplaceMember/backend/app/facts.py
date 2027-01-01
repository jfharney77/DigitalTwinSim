"""What the Replace Member twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The story: four disks in RAID 5, and the two days after one of them gives a warning. Illustrative.
DISKS = 4
DISK_TB = 4
WINDOW_HOURS = 48
COPY_HOURS = 5
REBUILD_HOURS = 12
#: How long the sick disk runs on after its warning, and how long a new disk takes to come. Illustrative.
LIVES_HOURS = 10
NEW_DISK_HOURS = 24
#: The bad ending: the disk dies while it is being copied.
DIES_EARLY_HOURS = 3

_READ = "2027-01-01"
_PERC11 = ("Dell PERC 11 User's Guide, automatic Replace Member with predicted failure",
           "https://www.dell.com/support/manuals/en-ca/perc-h755/perc11_ug/automatic-replace-member-with-predicted-failure?guid=guid-bed78800-38ff-4a4e-9fd2-ac066c04818b&lang=en-us")
_H740 = ("Dell PERC H740P User's Guide", "https://dl.dell.com/topicspdf/poweredge-rc-h740p_Users-Guide_en-us.pdf")
_KB = ("Dell article 000128053, automatic Replace Member, changed 28 October 2024",
       "https://dell.com/SUPPORT/KBDOC/en-in/000128053/dell-perc-controllerens-auto-erc-medlem-udskiftes-ved-forudsigelsesfejl?lang=en")
_PERC6 = ("Dell PERC 6 User's Guide, page 38 (copy at manualslib.com)", "https://www.manualslib.com/manual/600037/Dell-6-Series.html?page=38")
_FORUM = ("Dell Community, replacing a failing disk with perccli, answer of 21 September 2022",
          "https://www.dell.com/community/en/conversations/systems-management-general/perccli-commands-to-replace-a-failing-disk/647f8500f4ccf8a8de3e7732")
_LEVELS = ("Dell article 000128635, the different RAID levels", "https://www.dell.com/support/kbdoc/en-us/000128635")

FACTS = [
    from_dell("The card starts to copy at the first SMART error, which is a disk's own warning that it will fail. The sick disk is marked as failed only after the copy has succeeded, so the array doesn't lose its protection. "
              "Written for the PERC H755, H750, H355 and H350.", *_PERC11, _READ),
    from_dell("\"This prevents the array from reaching degraded state.\" The guide for the generation before says the same.", *_H740, _READ),
    from_dell("The disk that receives the copy has to be a hot spare, a disk that stands ready and would also do for a rebuild.", *_PERC11, _READ),
    from_dell("It has to be switched on in Dell's storage management program: \"Auto replace member on predictive failure\".", *_KB, _READ),
    from_dell("If a new disk is put into the old one's slot, the card copies the data back to it, and the spare is a spare again. \"A Replace Member operation typically causes a temporary impact to disk performance.\"",
              *_H740, _READ),
    from_other("The cards of the PERC 6 family did it already, in the same words.", *_PERC6, _READ),
    from_dell("A helper of Dell's advised the opposite in the forum: take the sick disk out of the array first, so \"that the bad blocks on the Predicted Failure drive don't get moved to the replacement drive\".", *_FORUM, _READ),
    from_dell("In RAID 5 the other disks hold enough to work out what one failed disk held, and in RAID 6 enough for two.", *_LEVELS, "2026-12-31"),
    worked_out("To rebuild disk 4, the three others are read in full: 12 TB. To copy it, one is read: 4 TB. If the disk dies after 3 of 5 hours, 2.4 TB have been read for nothing, and with the rebuild it is 14.4 TB."),
    illustrative("Four disks of 4 TB, 5 hours for a copy, 12 for a rebuild, 10 hours of life after the warning, a day until a new disk comes, and the two customers. Some disks last for months after a warning, and some for "
                 "minutes."),
]

#: What was built differently from product_specs/DellPERCReplaceMember.md, and why.
CHANGES = [
    "The spec asked whether today's cards do it too. Dell's guide for the PERC 11 cards says so in the same words. A chapter of the same title is listed for PERC 12 and 13, but its page didn't open, so the twin doesn't "
    "promise it for those.",
    "The forum answer that advises the opposite was given in 2022 and not in 2019. Who is right is still open: no page read says what the card does with a place on the sick disk that can't be read. The twin names the "
    "objection in a step and among the options.",
    "In the step without a spare the new disk is ordered when the old one dies, and it comes a day later.",
    "The shield of the spec is a strip of 48 cells, one for each hour. It is green while the array can bear a dead disk and orange while it can't.",
    "The false alarm is left out of the facts, because its article was not read again. The options mention it as a question to ask.",
]
