"""The virtual disc's tour: up to the lid, and then the other road and what it leaves behind."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-disc-is-on-the-kitchen-table"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk between a kitchen table and a server in another city, to find out where a disc really is.",
            standard="Seven stops between a laptop and a server far away, and the two roads a disc can take.", expert="Client-side vMedia against RFS."),
    beats=[
        beat("an-empty-server", "A server with nothing on it", "A server with nothing on it", ["server"], dict(
            novice="On the right is a server in another city. It is new, and its disks are empty. It needs something to start from. On the left is a laptop on a kitchen table, and between them is an "
                   "ordinary internet line.",
            standard="On the right, a new server with empty disks, in a data centre far away. On the left, a laptop at home. Between them, the home's internet line.",
            expert="Bare host right, admin client left, WAN between."), ms=20_000),
        beat("the-server-believes-it", "A drive that doesn't exist", "The server takes a file for a disc", ["file", "idrac", "drive"], dict(
            novice="You choose a file on the laptop. The small computer in the server, the iDRAC, shows the server a drive with a disc in it. There is no drive and no disc. The server believes it and starts.",
            standard="A file on the laptop is chosen as the disc. The iDRAC shows the server a drive that isn't there, and the server starts from it.",
            expert="ISO mapped, host boots from the virtual optical drive."), whole=True),
        beat("over-the-home-line", "Every piece comes from the table", "Half of it has come across", ["window", "home-line", "drive"], dict(
            novice="The yellow squares are the pieces that have arrived, half of them after twenty minutes. Each one came over the home line. The thin yellow line at the top is the window on the laptop, "
                   "which is still open.",
            standard="After twenty minutes, half of the disc has come over the home line. The thin line at the top is the open window with the server's screen.",
            expert="3 of 6 GB in 20 min over a 20 Mb/s uplink. Console session up."), whole=True, ms=26_000,
             question=question(L, dict(novice="Someone shuts the laptop now. What happens to the installation?", standard="The laptop's lid is shut now. What happens to the server?",
                                       expert="Client sleeps mid-install. Effect on the host?"),
                               [(dict(novice="Nothing, because the server has the file by now", standard="Nothing, it has the file", expert="None, image is cached"), False),
                                (dict(novice="Its disc is gone, and the installation can't go on", standard="Its disc is gone", expert="Media drops, install aborts"), True),
                                (dict(novice="It goes on, only more slowly", standard="It goes on more slowly", expert="Degrades to a lower rate"), False)],
                               dict(novice="The disc was never in the server. It was on the table all the time, and the server read it piece by piece.",
                                    standard="The server never had the file. It was reading it from the laptop, piece by piece.", expert="Nothing is staged on the host; media are session-bound."))),
        beat(SIGNATURE_STEP_ID, "The disc is on the kitchen table", "The lid is shut", ["window", "drive"], dict(
            novice="The window is closed, and the drive is empty. It is as if somebody had reached into the server and pulled the disc out in the middle of the work. The server was in another city, but the disc "
                   "was here on the table all the time. The half that had come across is no use. It has to begin again.",
            standard="The window closes, and Dell's page says that the disc goes with it. The server stands half installed with an empty drive. The disc was never there. It was on the kitchen table, and "
                     "somebody has just shut the lid on it. All 6 GB have to be read again.",
            expert="Console session gone, media detached, 0 of 6 GB carried over. The ISO never left the client."), whole=True, ms=36_000),
        beat("once-over-the-line", "Bring the disc closer", "The file goes to a share near the server", ["home-line", "share"], dict(
            novice="So the file is copied first to a computer near the server. That takes just as long, forty minutes over the same line. But it is done only once.",
            standard="The file is copied to a share in the data centre. It is the same line and the same 40 minutes, but only once.", expert="Stage the ISO on a local share: same 40 min, once."),
             whole=True, ms=20_000),
        beat("a-short-road", "A short road", "The server reads it from the share", ["share", "idrac", "drive"], dict(
            novice="Now the server fetches the disc from next door, in blue. It takes a minute, and the laptop has nothing to do with it.",
            standard="The server reads the disc from the share in a minute. The laptop is asleep and it doesn't matter.", expert="RFS mount: one minute at 800 Mb/s, no console session."), ms=20_000),
        beat("still-in-the-drive", "What the share leaves behind", "The disc is still in the drive", ["share", "drive", "first-try"], dict(
            novice="The next morning the blue disc is still in the drive. Nobody has shut a window on it, so nobody has taken it out. If the server looks in the drive first, it may start the installation again. "
                   "The laptop's disc went too early, and this one doesn't go at all until somebody remembers.",
            standard="The disc from the share is still connected. If the drive is tried first, the next restart starts the installer again. The first road ends too early, and the second doesn't end until somebody "
                     "ends it.",
            expert="RFS persists; fix the boot order and detach. vMedia ends too soon, RFS not at all."), whole=True, ms=28_000),
    ],
)
