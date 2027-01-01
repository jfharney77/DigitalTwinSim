"""What there is to choose around the iDRAC's films, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("filming", "How long a start is filmed", "One setting, under Maintenance, Troubleshooting, Video Capture.", "Always three films of starts, whichever is chosen", ["camera", "film-newest", "film-middle", "film-oldest"],
             option("until-post", "Until the end of the self-test", "The whole of the self-test is on film.", "What a Dell moderator recommends."),
             option("until-full", "Until the memory is full", "The film stops when its memory is used up.", "A long start loses its end, and that is often where it goes wrong."),
             option("no-film", "Disabled", "No films of starts.", "After a bad night only the log is left for the starts.")),
    category("licence", "Licence of the iDRAC", "What the chip is allowed to do.", "Filming needs Enterprise", ["idrac"],
             option("enterprise", "Enterprise", "With films, and with the server's screen on your desk.", "It costs extra, for each server."),
             option("below", "A smaller licence", "No films.", "The written log is there, and it doesn't show the screen.")),
    category("morning", "First thing in the morning", "The order matters more than the setting.", "A restart of the iDRAC can't be undone", ["visitor", "restart"],
             option("look-first", "Look at the films", "Then restart whatever needs it.", "A start of four minutes plays in three minutes and 20 seconds."),
             option("export-first", "Save the films to your PC", "Then they are safe from the next start as well.", "Dell's article gives .mpg for a crash. Films of starts have to be converted first."),
             option("restart-first", "Restart the iDRAC", "It may be quicker afterwards.", "The films of the starts are deleted.")),
    category("crash", "The film of the crash", "One film, in a place of its own.", "The next crash replaces it", ["crash-film"],
             option("one-crash", "One crash in the night", "Its film waits, however often the server starts.", "Dell gives no length for it."),
             option("two-crashes", "A second crash", "The film of the first is replaced.", "Look soon after a crash, before there is another.")),
    category("log", "What is written down", "The iDRAC's log of events.", "It says when, and not what was on the screen", ["log"],
             option("log-only", "The log by itself", "Made to last, and a restart of the iDRAC leaves it.", "Enough when the cause is a part that the iDRAC itself can name."),
             option("log-and-film", "The log beside the film", "The times in both are the iDRAC's.", "Compare them with the server's own clock, which may differ.")),
    category("rights", "Who may look", "The films show whatever stood on the screen.", "The right to the server's screen, or administrator", ["visitor", "idrac"],
             option("few", "A few people", "Names and paths on a screen may be private.", "At eight in the morning one of them has to be there."),
             option("night-shift", "The people on duty too", "They can look at two and not at eight.", "After the third start at the latest, if the first one matters.")),
]
