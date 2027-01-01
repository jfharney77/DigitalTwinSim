"""Two PCs on one table, drawn as blocks: the old one left, the new one right, the mover between them."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("old-pc", "pc", "The old PC", (2, 2, 32, 40), dict(
        novice="The PC you have used for ten years. It can be of any make, as long as it runs Windows 7 or something newer.",
        standard="The source. Windows 7 or later for the move, 8.1 or later if the tool is to erase it afterwards.",
        expert="Source: Windows 7+, 8.1+ for erase.")),
    _r("old-files", "files", "Files and settings", (4, 6, 28, 13), dict(
        novice="Photos, letters, music, and small things such as your bookmarks and the picture on your desktop. These can be carried across.",
        standard="Documents, photos, music, and settings such as bookmarks, background, mouse and keyboard. 220 GB in this story.",
        expert="User data plus supported settings (bookmarks, personalisation, input). 220 GB."), parent="old-pc", gauge="right"),
    _r("old-programs", "programs", "Programs, one to a square", (4, 21, 28, 19), dict(
        novice="Twenty programs that were installed over the years. They are tied into Windows and can't be carried out. The orange ones are those whose key is written "
               "down nowhere else.",
        standard="Twenty installed programs. The mover does not touch them. Orange marks the two whose licence key exists only here.",
        expert="20 installed apps, out of scope for the tool. Orange: orphaned licence keys."), parent="old-pc", grid=[5, 4]),
    _r("home-network", "link", "Home network", (41, 2, 18, 9), dict(
        novice="The network in your home, by cable or by Wi-Fi. Both PCs have to be on the same one, or they won't find each other. A cable is quicker.",
        standard="Both PCs must be on the same trusted local network. Dell's guide says a cable is fastest and a VPN can stop them pairing.",
        expert="Same trusted LAN. Wired preferred, VPN off.")),
    _r("mover", "mover", "Dell Migrate", (41, 15, 18, 13), dict(
        novice="The tool this page is about. It looks for your files on the old PC, copies them to the new one, and tells you what didn't work.",
        standard="Dell Data Assistant on the old PC and Dell SupportAssist on the new one. Together they find files and settings, copy them and report.",
        expert="Data Assistant (source) and SupportAssist (target).")),
    _r("failed-list", "list", "List of what failed", (41, 32, 18, 10), dict(
        novice="A list at the end of things that could not be copied. You can try those again. Programs are not on it, because the tool never meant to copy them.",
        standard="The summary after the run. Failed files and settings can be tried again. Programs don't appear in it.",
        expert="Run summary with retry. Apps are out of scope and not listed.")),
    _r("new-pc", "pc", "The new PC", (66, 2, 32, 40), dict(
        novice="The PC you have just bought. It comes with Windows and with little else.",
        standard="The target: a new Dell from one of the home lines, with Windows 10 or later.",
        expert="Target: Inspiron, G, XPS or Alienware, Windows 10+.")),
    _r("new-files", "files", "Files and settings", (68, 6, 28, 13), dict(
        novice="The place where your photos and letters arrive. The level shows how much of them is already here.",
        standard="What has arrived. The level shows the share of the 220 GB.",
        expert="Migrated data, filled against 220 GB."), parent="new-pc", gauge="right"),
    _r("new-programs", "programs", "Programs, one to a square", (68, 21, 28, 19), dict(
        novice="Room for your twenty programs. A square turns green when that program runs on the new PC. Moving files never turns one green.",
        standard="The same twenty programs. Green means installed again and running. Only installing does that, never the move.",
        expert="Reinstalled apps. Migration never changes this count."), parent="new-pc", grid=[5, 4]),
    _r("erase", "erase", "Erase the old PC", (2, 46, 32, 8), dict(
        novice="A button in the same tool. It empties the old PC so that you can give it away. After that nothing can be fetched from it.",
        standard="The same tool can overwrite the old PC's drive and set Windows back to its first day. Dell warns to use it only when all data is across.",
        expert="Drive overwrite and Windows reset. Local fixed storage only.")),
    _r("makers", "source", "The programs' makers", (66, 46, 32, 8), dict(
        novice="The websites of the firms that made your programs. You fetch the programs again from there, and each one wants to know that you have paid.",
        standard="Where programs have to be fetched again, each with an account or a key. Not a part of the tool.",
        expert="Vendor downloads and licence activation. External.")),
    _r("your-list", "list", "Your own list", (41, 46, 18, 8), dict(
        novice="A sheet of paper with the names of your programs and their keys. The tool doesn't write one, so it is drawn here as a reminder that you should.",
        standard="A list of programs and keys, written by you before the old PC goes. Not a part of the tool; its guide names no such list for the move.",
        expert="Software and licence inventory. Manual; the tool has none.")),
]

ANATOMY = IdeaAnatomy(
    id="migrate", name="Dell Migrate", tagline="A tool that carries your files from an old PC to a new Dell",
    height=56, left_caption="Old PC", right_caption="New PC. Green: runs. Orange: its key was only on the old PC",
    kind_labels={"pc": "PCs", "files": "files and settings", "programs": "programs", "link": "home network", "mover": "the tool", "list": "lists",
                 "erase": "erasing", "source": "outside the home"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="When you buy a new PC, your photos, letters and music are still on the old one. Dell Migrate is a tool that copies them over your home network, and small settings too. "
               "It does not bring your programs. You have to install those again, and for that you may need keys that are only on the old PC. The same tool can also wipe the old PC. "
               "So first get every program running on the new one, and then wipe.",
        plain="A tool that copies files and settings from an old PC to a new one. Programs stay behind and have to be installed again. Don't wipe the old PC until they all run.",
        standard="Dell Migrate copies files, photos and certain settings from an old Windows PC to a new Dell over the home network, and lists what failed. Installed programs and their "
                 "licences are not moved. The tool can also erase the old PC. Whatever was only there, such as the key to an old program, is then gone.",
        technical="Dell Data Assistant on the source and SupportAssist on the target copy user data and supported settings over the LAN, with a retry list. No apps, no licences, no app "
                  "inventory. The optional erase overwrites the source drive and resets Windows.",
        expert="LAN copy of user data and settings; no apps, licences or inventory. Reinstall and collect keys before erase."),
    stats=[Stat(label="Moves", value="files, photos, certain settings"), Stat(label="Doesn't move", value="programs and licences"),
           Stat(label="Old PC", value="Windows 7 or later, 8.1 to erase"), Stat(label="Network", value="both PCs on the same one"),
           Stat(label="Sold for", value="Inspiron, G, XPS, Alienware"), Stat(label="In this story", value="220 GB of files, 20 programs")],
)
