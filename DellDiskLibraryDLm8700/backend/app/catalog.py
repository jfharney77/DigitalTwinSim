"""What there is to choose around a DLm8700, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("erasing", "When a thrown away tape is erased", "The choice this twin is about.", "Once erased, the data is gone", ["folder", "fullness"],
             option("at-85", "When the library is 85% full", "The default.", "Thrown away tapes live as long as there is room, and nobody can say how long that is."),
             option("ttl", "After a set time as well", "A time to live, counted from the day of scratching.", "The room comes back on a day you know. So does the end of any chance to undo a mistake."),
             option("never", "Never by itself", "The limit is set to 100%.", "Somebody has to erase by hand, or the disks fill up with tapes nobody wants.")),
    category("engines", "Tape engines", "Each one plays up to 512 drives.", "Up to eight in a setup of several racks", ["engines"],
             option("one-engine", "One engine", "512 drives.", "If it stops, there is no tape."),
             option("six-engines", "Six engines", "3,072 drives.", "For many jobs that all want a drive at the same hour of the night.")),
    category("storage", "What holds the files", "Any of these, by default in the same library.", "Up to four Data Domain and two PowerScale", ["storage"],
             option("data-domain", "Data Domain", "Keeps repeated data only once.", "Much less disk for backups that repeat. Erasing a tape then frees less than its size, and later."),
             option("powerscale", "PowerScale", "Plain files on many nodes.", "For data that doesn't repeat.")),
    category("tape-type", "What the mainframe is told", "It can be told one of two kinds of drive.", "16 drives to each pretend control unit", ["mainframe", "real-drives"],
             option("t3490", "3490 drives", "The older kind.", "Fits jobs that were written for it."),
             option("t3590", "3590 drives", "The newer kind.", "Fits jobs that already ask for it.")),
    category("copies", "A second site", "Files can be copied over a network. Cartridges need a van.", "A tape thrown away here is thrown away there too", ["storage"],
             option("one-site", "One site", "Cheaper.", "A fire takes every tape, thrown away or not."),
             option("two-sites", "Two sites", "The storage copies itself to another building.", "Twice the disk, and twice the thrown away tapes.")),
    category("locked", "Tapes that must be kept", "Some records may not be erased early by anyone.", "A lock and a short time to live pull in opposite directions", ["folder"],
             option("ordinary", "Ordinary tapes", "Can be scratched at any time.", "What this page shows."),
             option("worm", "Locked tapes", "Written once and not changed until a set date.", "Ask Dell how the lock and the erasing rules work together before setting either.")),
    category("model", "Which size", "Two models came with release 7.0.", "Prices are by quote", ["engines", "storage"],
             option("dlm8700", "DLm8700", "The larger one, and the one drawn here.", "Room for more engines and more storage."),
             option("dlm2700", "DLm2700", "The smaller one.", "For a mainframe with a modest night's work.")),
]
