"""What the iDRAC video capture twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Films of starts that the iDRAC keeps, and how it makes and plays them.
KEPT = 3
PICTURES_PER_MINUTE = 50
PLAYED_PER_SECOND = 1
#: The night in the story.
STARTS = 8
START_MINUTES = 4

_ARTICLE = ("Dell 000195058, iDRAC9: Crash Screen Capture", "https://www.dell.com/support/kbdoc/en-in/000195058/idrac-9-crash-screen-capture")
_OLDER = ("iDRAC8 User's Guide, page 282, at a manuals site", "https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=282")
_FORUM = ("Dell community, Video Capture", "https://www.dell.com/community/en/conversations/poweredge-hardware-general/video-capture/66fa6d8d1dbf6b33a5298766")
_LOG = ("Dell community, Clear Lifecycle Logs", "https://www.dell.com/community/en/conversations/systems-management-general/clear-lifecycle-logs/647f3016f4ccf8a8de6025fc")
_TEN = ("iDRAC10 User's Guide 1.20, list of contents",
        "https://www.dell.com/support/manuals/en-in/idrac10-lifecycle-controller-v2-xx-series/idrac10_1.20.xx_ug/iDRAC10-Version-120xx-Users-Guide")

FACTS = [
    from_dell("The iDRAC9 keeps films of the last three starts, the newest first, and one film of the last crash. The article was last changed on September 11, 2026.", *_ARTICLE, "2027-01-01"),
    from_dell("\"If iDRAC is reset, the boot capture video is not available as it is stored in RAM and is deleted.\" The article doesn't say where the film of a crash is kept.", *_ARTICLE, "2027-01-01"),
    from_dell("It takes fifty pictures a minute while a server starts and plays them back at one a second.", *_ARTICLE, "2027-01-01"),
    from_dell("One setting has three choices: no films, film until the memory for it is full, or film until the end of the self-test.", *_ARTICLE, "2027-01-01"),
    from_dell("It needs the Enterprise licence, and the right to see the server's screen from afar or an administrator's rights. The time shown is the iDRAC's own.", *_ARTICLE, "2027-01-01"),
    from_dell("The film of a crash can be saved as an .mpg file. The films of starts come in a format of their own and have to be exported to .mov.", *_ARTICLE, "2027-01-01"),
    from_dell("A Dell moderator recommends filming until the end of the self-test, because then all of it is on the film.", *_FORUM, "2027-01-01"),
    from_other("The guide of the older iDRAC8 describes the same function. \"A crash video logs the sequence of events leading to the failure.\" It counts fifty pictures for a whole start.", *_OLDER, "2027-01-01"),
    from_dell("The iDRAC's written log, the Lifecycle Log, is made to last. By the answers in Dell's forum, from 2013, restarting only the iDRAC doesn't clear it.", *_LOG, "2027-01-01"),
    from_dell("The list of contents of the iDRAC10 guide has no entry for video capture. So this page is about the iDRAC9.", *_TEN, "2027-01-01"),
    worked_out("Eight starts and room for three films: five are taped over. A start of four minutes makes 200 pictures, and playing them takes three minutes and 20 seconds."),
    illustrative("The server that crashes at two in the morning and tries eight times, four minutes for each start, the person who comes at eight, the line on the screen that explains the crash, and the two "
                 "customers on the use-case page."),
]

#: What was built differently from product_specs/DellIDRACVideoCapture.md, and why.
CHANGES = [
    "Whether the film of the crash survives a restart of the iDRAC is still not stated by Dell. The map turns it grey in that step and says so.",
    "Dell gives no length for the film of a crash. The older guide says that it holds the events leading to the failure, so the twin lets the decisive line be on it, as an example.",
    "The log that stays is now sourced: in Dell's forum the Lifecycle Log is called persistent, and a restart of the iDRAC alone is said to leave it.",
    "The contents of the iDRAC10 guide name no video capture, so the twin says iDRAC9 throughout and doesn't promise the function on newer servers.",
    "The row for what was lost is called \"Gone, or never filmed\", because the panel can also switch the filming off.",
]
