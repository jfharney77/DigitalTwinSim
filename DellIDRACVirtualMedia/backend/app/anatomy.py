"""A kitchen table, a data centre and the two roads between a disc and a server."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import DISC_GB, FACTS, HALL_MBPS, HOME_MBPS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("laptop", "laptop", "A laptop at home", (1, 1, 22, 40), dict(
        novice="An ordinary laptop on a kitchen table, far away from the server. When its lid is shut, everything on it goes to sleep.",
        standard="Drawn here, not a part of the server: the laptop of whoever does the installation. It can be anywhere with a browser and a line.",
        expert="Admin workstation, any location.")),
    _r("window", "laptop", "Window with the server's screen", (3, 5, 18, 14), dict(
        novice="A browser window in which you see the server's screen and use its keyboard. The disc hangs on this window: when it closes, the disc is gone.",
        standard="The virtual console, the server's screen in a browser. A disc from the laptop is connected only for as long as this window is.",
        expert="Virtual console session; client-side virtual media lives and dies with it."), parent="laptop"),
    _r("file", "disc", "The disc, a file", (3, 23, 18, 16), dict(
        novice="What used to be a shiny disc is one large file today. It lies on the laptop, and nowhere near the server.",
        standard="The installation disc as an image file. The server reads it piece by piece from wherever it lies.",
        expert="ISO image."), parent="laptop"),
    _r("clock", "count", "Minutes since the start", (1, 45, 22, 11), dict(
        novice="A clock drawn for this page. It shows how many minutes have gone by since the disc was chosen.",
        standard="Drawn here, not a part: the minutes since the disc was first chosen.", expert="Elapsed time.")),
    _r("home-line", "road", "Home line, outward", (32, 23, 18, 33), dict(
        novice="The internet line of the house, in the direction away from it. Most home lines are much slower outward than inward. Everything the server reads from the laptop has to squeeze through here.",
        standard=f"The laptop's line, in the direction in which it sends. {HOME_MBPS} megabits a second is assumed. It is the narrow place on the way.",
        expert="Client uplink, the bottleneck.")),
    _r("server", "server", "New server in another city", (58, 1, 41, 40), dict(
        novice="A new server in a data centre. Nobody is standing in front of it.",
        standard="A new PowerEdge server in a data centre far away. It is switched on and has nothing to start from.",
        expert="PowerEdge host, bare metal.")),
    _r("idrac", "idrac", "Small computer, iDRAC", (60, 5, 14, 34), dict(
        novice="A little computer inside the server that looks after it and is always awake. It fetches the pieces of the disc over the network and pretends to the server that they come from a drive.",
        standard="The iDRAC. It fetches the disc from the laptop or from a share and shows it to the server as a drive on USB.",
        expert="iDRAC: presents remote media to the host as USB mass storage."), parent="server"),
    _r("drive", "virtual", "A drive that doesn't exist", (78, 5, 20, 21), dict(
        novice="The server sees a DVD drive here. There is none. The squares are the disc, one for each tenth of a gigabyte. Yellow came by way of the laptop, blue came from the share.",
        standard="The virtual drive. Each square is 0.1 GB of the disc. Yellow has come by way of the laptop, blue from the share, and dark hasn't been read.",
        expert="Virtual CD/DVD; 0.1 GB per cell. Yellow client-side, blue RFS."), parent="server", grid=[10, 6]),
    _r("own-disks", "disk", "The server's own disks", (78, 30, 20, 9), dict(
        novice="The real disks of the server, where the new system is written. In the beginning they are empty.",
        standard="The real disks, onto which the installation writes.", expert="Install target."), parent="server"),
    _r("share", "folder", "A share, near the server", (58, 45, 18, 11), dict(
        novice="A folder on another computer in the same data centre. Once the file lies here, the server can fetch it over a short, fast road, and the laptop isn't needed any more.",
        standard=f"A network share in the same data centre. {HALL_MBPS} megabits a second from here to the iDRAC is assumed. The connection lasts until somebody ends it.",
        expert="CIFS, NFS or HTTP share for Remote File Share.")),
    _r("first-try", "setting", "Tried first at the next start", (80, 45, 19, 11), dict(
        novice="A setting in the server. It says where to look for something to start from: in the drive or on its own disks.",
        standard="The order in which the server looks for something to start from. If the drive comes first and a disc is in it, the installer starts.",
        expert="Boot order.")),
]

ANATOMY = IdeaAnatomy(
    id="idrac-virtual-media", name="iDRAC Virtual Media", tagline="A disc on your laptop that a server far away takes for its own",
    height=57, left_caption="A kitchen table", right_caption="A data centre in another city",
    kind_labels={"laptop": "at home", "disc": "the disc", "count": "a count, not a part", "road": "the way there", "server": "server", "idrac": "small computer",
                 "virtual": "virtual drive", "disk": "real disks", "folder": "share", "setting": "a setting"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Every Dell server has a small computer inside that looks after it, called iDRAC. One of the things it can do is a kind of trick. You choose a file on your own laptop, and the server believes "
               "that a disc has been put into a drive. It can start from that disc and install itself, although nobody is there. The disc never leaves your laptop, though. Every piece the server reads "
               "comes over your line. If you close the window with the server's screen, the disc is gone. The other way is to put the file on a computer near the server first.",
        plain="With iDRAC Virtual Media a server starts from a file on your laptop as if it were a disc. Every byte comes over your line, and closing the window takes the disc away. A file on a share near "
              "the server is faster and doesn't need your laptop, but it stays connected until someone disconnects it.",
        standard="iDRAC Virtual Media shows a server a drive that doesn't exist and fills it with a file from somebody's laptop. So a server in another city can be installed with nobody there. The disc stays "
                 "on the laptop: a slow line makes the installation slow, and closing the window ends it. A remote file share takes the laptop out of the way. It has a price of its own, since that disc "
                 "stays in the drive until somebody takes it out.",
        technical="Client-side virtual media streams the ISO over the admin's uplink and drops with the virtual console session. Remote File Share streams it from a CIFS, NFS or HTTP share and persists "
                  "until detached. Boot to Network ISO detaches after 18 hours by default.",
        expert="vMedia is session-bound and uplink-bound. RFS is neither, and has to be detached."),
    stats=[Stat(label="Needs", value="Enterprise or Datacenter licence"), Stat(label="Disc from the laptop ends", value="when the window closes"),
           Stat(label="Disc from a share ends", value="when somebody disconnects it"), Stat(label="Boot to Network ISO ends", value="after 18 hours, unless set otherwise"),
           Stat(label="This page's disc", value=f"{DISC_GB} GB, assumed"), Stat(label="Home line, outward", value=f"{HOME_MBPS} Mb/s, assumed")],
)
