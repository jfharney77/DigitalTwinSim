"""One PC as a house with two rooms, the chip under it, the road to Dell, and a hundred PCs at the right. Drawn, not photographed."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, PCS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("drive", "rooms", "The drive inside the PC", (2, 2, 43, 25), dict(
        novice="The part of the PC that remembers everything when it is switched off. It is one single part, so when it breaks, both of its rooms are in danger.",
        standard="One drive with two partitions. What is in the small one is safe from damage to the large one, but not from damage to the drive.",
        expert="Single SSD, two partitions, one failure domain.")),
    _r("windows", "rooms", "Big room: Windows and your files", (3.5, 6, 21.5, 19.5), dict(
        novice="Where Windows lives, together with your letters, pictures and programs.",
        standard="The large partition with Windows, programs and files.",
        expert="OS and user data volume, often BitLocker-encrypted."), parent="drive"),
    _r("room", "rooms", "Small room: the helper", (27, 6, 16.5, 19.5), dict(
        novice="A closed-off corner of the drive in which the helper waits. Windows doesn't touch it.",
        standard="The recovery partition with SupportAssist OS Recovery in it. Dell puts it there at the factory.",
        expert="SupportAssist OS Recovery partition, factory-installed."), parent="drive"),
    _r("firmware", "chip", "Firmware chip, not on the drive", (2, 33, 19, 21), dict(
        novice="A small chip on the main board. Its program is the first that runs when you press the button. Because it isn't on the drive, it survives when the drive dies.",
        standard="The BIOS with its function BIOSConnect. It has a small network program of its own and Dell's address. It must be switched on in the settings.",
        expert="UEFI firmware with BIOSConnect: network stack, HTTPS boot, Dell endpoint.")),
    _r("network", "road", "The road: Wi-Fi or cable", (26, 33, 19, 21), dict(
        novice="The PC's way to the internet. For Wi-Fi you type the password on a plain screen, long before there is a Windows. A cable is found without asking.",
        standard="The network as the firmware sees it: Wi-Fi with a password, or a cable. A page to sign in on, as in many hotels, isn't mentioned in Dell's article.",
        expert="WPA with a passphrase, or wired. Captive portals undocumented.")),
    _r("dell", "outside", "Dell's servers", (51, 33, 19, 21), dict(
        novice="Computers at Dell that hold a copy of the helper for every model. The parcel is one to two gigabytes, and it takes from five minutes to half an hour.",
        standard="Where the firmware fetches the helper, 1 to 2 GB. The article speaks of 5 to 10 minutes, and of 20 to 30 on a slow line. The newest Windows comes over the network too.",
        expert="Dell-hosted recovery image, 1 to 2 GB, and OS images for Cloud Restore.")),
    _r("helper", "toolbox", "The helper, running", (51, 2, 19, 25), dict(
        novice="The small system with its toolbox. It can test the parts, mend Windows, copy your files to a stick, or empty the drive and start afresh. It is the same helper whether it came from the small room or from Dell.",
        standard="SupportAssist OS Recovery once it has started: it scans the hardware, repairs the start files, copies files away, or resets the PC.",
        expert="Recovery environment: diagnostics, boot repair, file backup, factory or cloud restore.")),
    _r("pcs", "crowd", f"{PCS} PCs that didn't start", (76, 2, 22, 36), dict(
        novice="One square for each PC. Green runs again with everything on it, blue runs again but its files are gone, and orange doesn't run.",
        standard="A hundred PCs, one square each: green running with all files, blue running without them, orange not running.",
        expert="Fleet of 100 by outcome. Green repaired, blue reset, orange down."), grid=[10, 10]),
    _r("key", "paper", "The key", (76, 42, 10, 12), dict(
        novice="A number with 48 digits that opens a locked drive. It is made when the drive is locked, and it has to be kept somewhere else.",
        standard="The BitLocker recovery key. Companies keep it in a list, and private users often have it in their Microsoft account.",
        expert="BitLocker recovery key, from escrow.")),
    _r("stick", "stick", "USB stick", (88, 42, 10, 12), dict(
        novice="A stick or an outside drive for two purposes. Files can be copied to it before a reset, and a rescue stick can be made on another PC for a place without internet.",
        standard="For copies of files before a reset, or as a rescue stick. Dell asks for at least 24 GB free for the latter.",
        expert="Backup target or cloud recovery media, 24 GB or more.")),
]

ANATOMY = IdeaAnatomy(
    id="os-recovery", name="SupportAssist OS Recovery with BIOSConnect", tagline="A repair system for PCs that can also come over the network",
    height=56, left_caption="Inside the PC", right_caption="What comes of it",
    kind_labels={"rooms": "the drive", "chip": "firmware", "road": "network", "outside": "at Dell", "toolbox": "the helper", "crowd": "PCs, one square each", "paper": "key", "stick": "USB stick"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A PC that can't start Windows needs help from something that isn't Windows. Dell puts a small helper on the drive, in a closed-off corner. It can mend many things. But when the drive itself goes bad, the helper goes with it, because both "
               "were in the same house. So there is a second way. A chip on the main board, which has nothing to do with the drive, knows Dell's address. It joins the Wi-Fi, fetches a new helper and starts it. In this way even a PC with "
               "an empty drive can be made to run again. What nobody can fetch are your own files, if they were only on the broken drive.",
        plain="Dell PCs carry a small repair system on the drive. If the drive is damaged or empty, a chip on the main board can fetch the same system from Dell over the internet. It can bring back Windows, but not files that were only on the broken drive.",
        standard="SupportAssist OS Recovery is a small repair system in a partition of its own on the PC's drive. If that copy doesn't start, the firmware function BIOSConnect loads it from Dell over Wi-Fi or a cable. It then repairs Windows or installs it "
                 "anew. A reset deletes the files, and an encrypted drive opens only with its key.",
        technical="Recovery partition with boot repair, diagnostics, file backup and factory or cloud restore. BIOSConnect boots the same image over the network when the partition is corrupt or the SSD is blank. It needs both BIOS settings, a network, and "
                  "the BitLocker key for any repair that keeps data.",
        expert="SA OS Recovery, with BIOSConnect as the off-disk path. Restores the OS, not the data. Escrow your BitLocker keys."),
    stats=[Stat(label="Starts", value="by itself after several failures, or with F12"), Stat(label="Looks first", value="on the drive, then at Dell"), Stat(label="Download", value="1 to 2 GB"), Stat(label="Takes", value="5 to 30 minutes"),
           Stat(label="Models", value="most since 2018, with Windows"), Stat(label="Not for", value="Linux, Qualcomm processors"), Stat(label="A reset", value="deletes all files")],
)
