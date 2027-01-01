"""What there is to choose when a program should run its own model on a company's laptops."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("write", "Models that write", "For letters, summaries and answers.", "Need the fast AI part", ["intel-writing", "amd-writing", "qualcomm-writing"],
             option("phi-35", "Phi-3.5-mini", "Files for all three makers.", "The safest choice for a mixed company. About 4 GB of memory."),
             option("phi-4", "Phi-4-mini", "Newer, for Intel and AMD.", "In Dell's support article and not in the catalogue. No file for Qualcomm.")),
    category("listen", "A model that listens", "Turns English speech into text.", "No file for AMD", ["intel-dictation", "amd-dictation", "qualcomm-dictation"],
             option("whisper", "Whisper-small.en", "For Intel and Qualcomm.", "Leaves out 200 of this company's laptops."),
             option("no-dictation", "Leave dictation out", "The program works for everybody else.", "Or offer it only where the file exists, and say so on the screen.")),
    category("find", "Models that find", "For searching in documents and pictures.", "Turn text or pictures into numbers that can be compared", ["intel-search", "amd-search", "qualcomm-search"],
             option("nomic", "Nomic-embed-text", "For documents.", "Runs on the ordinary processor."),
             option("clip", "Clip", "For pictures.", "For Intel and Qualcomm. The same gap as dictation.")),
    category("way", "How the file gets to a laptop", "The choice this twin is about.", "One file runs on one maker's chips", ["studio", "program"],
             option("by-name", "By name, with the Studio", "Each laptop fetches its own.", "Check the shelf for every chip in the company."),
             option("own-file", "One file, sent to everybody", "Simple.", "Right when all laptops are alike.")),
    category("rollout", "How it gets installed", "On a thousand laptops nobody types a command by hand.", "Windows 11 Pro or higher", ["studio"],
             option("it-tool", "By the IT department's own tool", "Dell describes it for Intune and Configuration Manager.", "A few helper programs from Microsoft go along with it."),
             option("command", "By a typed command", "For a developer's own laptop.", "One line for each model.")),
    category("laptops", "Which laptops take part", "The mix decides how far a program reaches.", "40 TOPS or more", ["intel-laptops", "amd-laptops", "qualcomm-laptops", "old-laptops", "floor"],
             option("mixed", "What was bought over the years", "Three makers.", "Here the name saves the most work."),
             option("one-maker", "All of one kind", "One file fits all.", "Check that its maker isn't the one with a gap.")),
]
