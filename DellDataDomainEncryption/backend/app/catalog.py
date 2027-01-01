"""What there is to decide about locking a backup store."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("old-data", "What happens to the old backups", "The choice this twin is about.", "Turning it on doesn't touch them", ["store", "cleaning"],
             option("wait", "Wait until they expire", "No extra work for the store.", "With a tenth replaced each month it takes ten months, and until then the rest lies open."),
             option("apply", "Give the second command", "The next cleaning locks them all.", "Takes much longer than usual and needs free space.")),
    category("start", "When it is turned on", "It needs a restart of the file system.", "For the whole system, never for a part of it", ["gate", "display"],
             option("first-day", "On the first day", "There is no old data.", "The simplest way. Nothing has to be written twice."),
             option("later", "On a store that is in use", "The usual case.", "Plan the long cleaning with it, or the screen will say more than is true.")),
    category("rotation", "How often the key is changed", "A new key works from now on, too.", "Dell recommends every one to three months", ["keys"],
             option("monthly", "Every month", "Little hangs on each key.", "After a year there are a dozen keys to keep."),
             option("quarterly", "Every three months", "The other end of Dell's advice.", "Fewer keys, and more data under each."),
             option("never", "Never", "One key for everything.", "If it ever becomes known, everything has to be written again.")),
    category("old-keys", "What becomes of an old key", "It is needed for as long as data hang on it.", "Only a key without data can be deleted", ["keys", "cleaning"],
             option("keep", "Keep it for reading", "The ordinary case.", "It goes when its last backup has expired."),
             option("replace", "Mark it as no longer safe", "The cleaning writes its data again under a newer key.", "Slower than the first time. In Dell's example seven to eight days where the first took four to five.")),
    category("passphrase", "Who knows the passphrase", "It opens the box with the keys.", "Lost while the system is locked means lost for good", ["word", "owner"],
             option("two-people", "Two people and a safe", "Written down once, in another building.", "Somebody has to check once a year that it is still there."),
             option("one-head", "One person by heart", "Nothing can be stolen.", "That person goes on holiday, and one day for good.")),
    category("key-place", "Where the keys are kept", "In the store itself or on a server of their own.", "The one outside has to be reachable", ["keys"],
             option("inside", "In the store", "Nothing else is needed.", "The passphrase is all that protects them."),
             option("outside", "On a key server", "One place for the keys of many systems.", "One more machine that mustn't fail.")),
]
