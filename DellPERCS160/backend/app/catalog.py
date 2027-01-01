"""What there is to choose around a PERC S160, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("controller", "Who does the copying", "A program or a card.", "The S160 belongs to a list of servers from the R660's generation", ["processor", "card-slot", "real-card"],
             option("s160", "PERC S160", "A program, with no card to buy.", "Dell's 2025 sheet for newer rack servers doesn't list it."),
             option("perc-card", "A PERC card", "Has a chip and a memory of its own.", "Can say \"done\" early and mean it.")),
    category("done", "When \"done\" is said", "The choice this twin is about.", "Can't be chosen for NVMe drives", ["done-rule", "new-writes"],
             option("after-drives", "After the drives", "As delivered. True every time.", "Each write waits for the slower of two drives."),
             option("after-memory", "After the memory", "Faster.", "A power cut loses what is waiting, unless a battery supply bridges it.")),
    category("drives", "Drives", "Any two of one kind make a mirror.", "30 in all, and 8 at most for SATA", ["drive-1", "drive-2"],
             option("two-nvme", "Two NVMe drives", "Fast by themselves.", "The late \"done\" hardly hurts here."),
             option("two-sata", "Two SATA drives", "Cheaper and slower.", "This is where people are tempted by the early \"done\".")),
    category("level", "How the drives are joined", "RAID levels.", "Under Linux the server starts only from a mirror", ["drive-1", "drive-2", "processor"],
             option("raid-1", "Mirror, RAID 1", "Two drives, one of them a copy.", "Simple, and enough for the drive a server starts from."),
             option("raid-5", "RAID 5", "Three to eight drives, and one drive's room for safety.", "The sums are the processor's work."),
             option("raid-10", "RAID 10", "Four to eight drives in mirrored pairs.", "Half of the room is copies.")),
    category("power", "When the outlet goes dead", "Not a part of the S160.", "Recommended by Dell for the early \"done\"", ["mains", "battery-supply"],
             option("no-ups", "No battery supply", "Fine with \"done\" after the drives.", "A check is due after every power cut."),
             option("ups", "A battery supply", "Keeps the whole server up.", "Costs money, and its battery ages.")),
    category("check-plan", "The check", "Makes both halves equal.", "It has to be started by someone or by a schedule", ["check"],
             option("monthly", "Every month, by a schedule", "Finds differences while both drives are alive.", "Slows the drives while it runs."),
             option("never", "When somebody thinks of it", "No effort.", "The halves can differ for months, and nobody sees it.")),
]
