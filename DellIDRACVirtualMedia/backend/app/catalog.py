"""What there is to choose around a disc that isn't there, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("road", "Where the disc lies", "The choice this twin is about.", "One road at a time in the iDRAC", ["file", "share", "home-line"],
             option("own-laptop", "On your laptop", "Ready at once, with nothing to prepare.", "The window has to stay open, and your line sets the speed."),
             option("file-share", "On a share near the server", "Fast, and the laptop may sleep.", "It stays connected until somebody disconnects it."),
             option("network-iso", "Boot to Network ISO", "Also from a share, and it lets go by itself.", "After 18 hours, unless another time is set."),
             option("usb-stick", "A real stick in the server", "Needs no line at all.", "Someone has to be there.")),
    category("line", "The line of whoever installs", "It counts only when the disc is on the laptop.", "The outward direction is usually the slow one", ["home-line"],
             option("home", "At home", "20 megabits a second are assumed here.", "40 minutes for 6 GB."),
             option("same-building", "In the same building", "A cable to the same network.", "The laptop is then as good as a share, for as long as it is open."),
             option("train", "On a train or a phone", "Slow and with holes.", "Dell's pages don't say whether a short break ends the session. Use a share.")),
    category("licence", "Licence of the iDRAC", "Virtual media aren't in every one.", "Checked for iDRAC10 on Dell's page", ["idrac"],
             option("core", "Core", "No screen in the browser and no virtual media.", "Someone has to go there with a stick, or the server is installed over the network another way."),
             option("enterprise", "Enterprise or Datacenter", "Both functions are included.", "Dell lists them the same way for iDRAC7 to iDRAC9 from Enterprise up.")),
    category("age", "Age of the server", "The iDRAC's own socket can be the narrow place.", "From an answer in Dell's forum", ["idrac"],
             option("up-to-13", "Up to the 13th generation", "The socket has 100 megabits a second.", "One owner measured about 10 with a disc from a laptop. Even from a share, 6 GB need 8 minutes at best."),
             option("newer", "Newer than that", "The socket is faster.", "What virtual media really reach there wasn't found.")),
    category("order", "What the server tries first", "It decides what a forgotten disc can do.", "Set for one start, or for every start", ["first-try"],
             option("once", "The drive, for the next start only", "The server goes back to its own disks by itself.", "The careful way."),
             option("always", "The drive, always", "Handy while you try things.", "A disc that is still in starts the installer again at every restart.")),
    category("afterwards", "When the installation is done", "The part that is easily forgotten.", "Dell recommends disconnecting", ["drive", "share"],
             option("disconnect", "Disconnect the disc", "One click, or one line in a script.", "Put it at the end of every installation from a share."),
             option("leave-in", "Leave it in", "Nothing happens today.", "It happens at some restart next year.")),
]
