"""What there is to choose around a server's TPM, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("module", "The card", "With it or without it.", "Bound to one board for good", ["card", "board"],
             option("with-card", "TPM 2.0 card", "Keeps the key to whatever the system locks.", "Listed by Dell as V6 for many servers. Each new board needs a new card."),
             option("without-card", "No TPM", "The server starts for anybody, on any board.", "No key to write down, and nothing that a thief couldn't use.")),
    category("system", "What is locked with it", "The card does nothing until a system uses it.", "Each system has a key of its own kind", ["settings"],
             option("esxi", "VMware ESXi, from 7.0 U2", "Locks its settings.", "The key has 16 groups of six digits. The virtual machines aren't locked by this."),
             option("windows", "Windows Server with BitLocker", "Locks whole disks.", "Here the data itself is behind the key. Dell advises suspending BitLocker before a new board goes in."),
             option("nothing", "Nothing", "The card is there and unused.", "A new board changes nothing then.")),
    category("notes", "Where the keys are kept", "The choice this twin is about.", "Before the board breaks, and never after", ["safe"],
             option("in-a-safe", "In a safe or a password store, for every server", "Twelve minutes for twelve servers.", "Write them down again after any repair, and check once a year that all are there."),
             option("some", "For some of them", "Feels as if it were done.", "It is the missing ones that count."),
             option("nowhere", "Only in the card", "Nothing to do today.", "The key goes with the card.")),
    category("change", "What changes in the server", "Not only a new board can break the seal.", "Dell gives examples and no complete list", ["board", "seen-from-inside"],
             option("new-board", "A new board", "Always comes with a new card.", "The key is needed for certain."),
             option("new-part", "A new processor or clock battery", "Dell names both.", "The server can stop with a purple screen. Read out the key first."),
             option("just-restart", "A restart", "Nothing changes.", "The card opens the lock by itself.")),
    category("repair", "On the day of the repair", "What the owner should have ready.", "Whether the technician asks for the key wasn't found", ["screen"],
             option("key-first", "Read out the key once more before the work", "Possible as long as the server still runs.", "One command."),
             option("key-from-safe", "Fetch it from the safe", "For a server that is already dead.", "Typed in once, at the start."),
             option("install-anew", "Install anew", "If there is no key.", "Four hours are assumed here. Virtual machines on shared storage stay as they are.")),
]
