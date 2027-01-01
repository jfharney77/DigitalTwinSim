"""What there is to choose around a configuration profile, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("kind", "The kind of file", "Chosen when the file is written.", "Two of the three can erase disks", ["file", "part-disks"],
             option("basic", "Basic", "A plain record of the settings.", "Dell calls it non-destructive. The entries that erase are set to do nothing."),
             option("clone", "Clone", "For making many servers like one.", "Resets the disks. The addresses of the network cards are left out."),
             option("replacement", "Replacement", "For a new server in the place of a broken one.", "Takes even the old one's service tag and addresses along. Never use it while the old one still runs.")),
    category("scope", "Which parts are applied", "Chosen anew each time the file is sent.", "Dell advises taking the RAID out unless it is wanted", ["part-bios", "part-network", "part-idrac", "part-disks"],
             option("everything", "All parts", "Right for a server that has just been unpacked.", "Wipes a server at work."),
             option("no-raid", "All but the RAID", "Right for a server at work.", "The disks of a new server stay as delivered."),
             option("only-idrac", "Only the iDRAC", "For access and alerts.", "Needs no restart.")),
    category("passwords", "Passwords", "Whether they go into the file.", "One, for the directory, has to be typed in by hand", ["part-idrac"],
             option("no-passwords", "Leave them out", "The normal case.", "They are set in another way."),
             option("hashes", "As hashes", "The new servers get the same sign-ins.", "Keep such a file like a key.")),
    category("trial", "Before it is sent", "A look ahead.", "It changes nothing", ["preview"],
             option("with-preview", "Preview", "Checks the file against the server.", "No page read says that it warns of lost data, so don't take silence for a yes."),
             option("one-first", "One server first", "Send it to a single one and look.", "Choose one whose loss would not hurt.")),
    category("restarting", "The restart", "Most settings need one.", "The time is chosen when the file is sent", ["restart"],
             option("orderly", "Shut down in order", "Programs may close first.", "The iDRAC waits five minutes by default."),
             option("later", "At the next restart", "The change lies ready until then.", "Whoever restarts the server next sets it off, perhaps without knowing.")),
    category("reach", "How it gets to twenty servers", "By hand or by a program.", "A mistake travels at the same speed", ["settings"],
             option("one-by-one", "In each iDRAC's web page", "For two or three.", "Slow, and one sees what one is doing."),
             option("script", "With a script or Ansible", "For twenty or two thousand.", "Write the list of servers with care. It is the only thing that stands between new ones and working ones.")),
]
