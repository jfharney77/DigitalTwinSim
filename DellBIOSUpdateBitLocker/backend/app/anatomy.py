"""One laptop in the middle with a messenger on either side, and below it all 200 laptops and their numbers."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("dell-tool", "messenger", "Dell's own tool", (2, 2, 18, 31), dict(
        novice="A program from Dell on the laptop that fetches new versions. Before it changes the BIOS it tells the lock to look away until the next start.",
        standard="Dell Command Update, Dell Update or SupportAssist. Dell says of the first two that they suspend BitLocker by themselves, and of the third that the problem doesn't come up with it.",
        expert="DCU, Dell Update, SupportAssist. Built-in BitLocker suspend.")),
    _r("laptop", "laptop", "Inside one laptop", (26, 2, 48, 31), dict(
        novice="One of the 200 laptops, opened up. The program that starts it is at the top. Below are the chip with the key, the locked disk and the screen.",
        standard="One of the 200 laptops: its BIOS, the chip that holds the key, the encrypted disk and the screen.",
        expert="Representative unit: BIOS, TPM, BitLocker volume, display.")),
    _r("bios", "part", "BIOS, the program that starts the laptop", (27.5, 6, 45, 9), dict(
        novice="The first program that runs when the laptop is switched on, before Windows. A new version mends faults, and to the lock it looks like a change to the machine.",
        standard="The firmware that starts the machine. A new version changes security settings, and the chip notices.",
        expert="UEFI firmware. An update shifts the measured state."), parent="laptop"),
    _r("chip", "part", "Chip with the key", (27.5, 18.5, 13, 13), dict(
        novice="A small chip, called a TPM, that keeps the key to the disk. It hands it over only if the laptop is as it was. Think of a watchman who compares the room with a photograph every morning.",
        standard="The TPM. It releases the key to the disk only while the machine is in the state it knows.",
        expert="TPM, key sealed to measured state."), parent="laptop"),
    _r("disk", "part", "Locked disk", (43.5, 18.5, 13, 13), dict(
        novice="Where Windows and all the files are. Everything on it is scrambled, and without the key it stays like that, for a thief and for the owner.",
        standard="The disk, encrypted with BitLocker. Without the key from the chip or the 48 digits it can't be read.",
        expert="BitLocker-encrypted volume."), parent="laptop"),
    _r("screen", "part", "Screen", (59.5, 18.5, 13, 13), dict(
        novice="What the owner sees in the morning: Windows, or a blue page that asks for 48 digits.",
        standard="Either Windows or BitLocker's recovery page, which asks for the 48-digit key.",
        expert="Logon or recovery screen."), parent="laptop"),
    _r("windows-update", "messenger", "Windows Update", (80, 2, 18, 31), dict(
        novice="The part of Windows that fetches new versions by itself. It brings the same file as Dell's tool. In this case it doesn't tell the lock.",
        standard="Microsoft's own channel. It can deliver a BIOS as well. In the case Dell describes it doesn't suspend BitLocker for it.",
        expert="WU firmware delivery without BitLocker suspend.")),
    _r("fleet", "count", "All 200 laptops, one square each", (2, 37, 44, 18), dict(
        novice="The whole company. Green starts as usual. Orange stands still and asks for its number. Blue works again, but everything on it is gone.",
        standard="Drawn here as a count, one square for each laptop. Green: as usual. Orange: at the recovery screen. Blue: installed anew, its files lost.",
        expert="Fleet state: fine, in recovery, reimaged."), grid=[20, 10]),
    _r("numbers", "drawer", "The 200 numbers of 48 digits", (50, 37, 28, 18), dict(
        novice="Where the numbers for emergencies are kept: in an account, in a list, on paper. An empty square is a laptop whose number nobody kept.",
        standard="The recovery keys, one for each laptop, in accounts, lists or on paper. Empty squares are keys that nobody kept.",
        expert="Recovery key escrow, with its gaps."), grid=[20, 10]),
    _r("help-desk", "drawer", "The company's help desk", (82, 37, 16, 18), dict(
        novice="The people who are called when a computer doesn't work. They read the numbers out, if they have them.",
        standard="Whoever answers the telephone and reads out the keys.",
        expert="IT service desk.")),
]

ANATOMY = IdeaAnatomy(
    id="bios-update-bitlocker", name="BIOS update and BitLocker", tagline="What a new BIOS does to the lock on a laptop's disk, by who delivers it",
    height=57, left_caption="One messenger", right_caption="The other",
    kind_labels={"messenger": "who brings the update", "laptop": "one laptop", "part": "its parts", "count": "a count of all laptops", "drawer": "the company"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A laptop's disk is locked, and a chip opens it each morning if nothing has changed. Now a new version comes of the BIOS, the program that starts the machine. That is a change. Dell's own tool tells the lock beforehand, and the morning is like any "
               "other. Windows Update, in the case that Dell describes, brought the same file and told the lock nothing. Then the laptop asks for a number with 48 digits. Nothing is broken. Somebody only has to have the number, and where nobody has it the disk has "
               "to be emptied.",
        plain="A chip opens a laptop's locked disk as long as the laptop hasn't changed. A new BIOS is a change. If the lock is told first, nothing happens. If it isn't, the laptop asks for a 48-digit number that somebody should have kept.",
        standard="BitLocker encrypts a laptop's disk, and the TPM chip releases the key while the machine is in the state it knows. A BIOS update changes that state. Dell's tools suspend BitLocker first, and nobody notices the update. The same file through Windows "
                 "Update, without the suspend, ended at the recovery screen on three Dell models. Then only the 48-digit key helps, and without it the disk has to be installed anew.",
        technical="A BIOS update changes the measurements to which the BitLocker key is sealed. Dell Command Update and Dell Update suspend protection for the update. Windows Update didn't for BIOS 1.2.0 on the DB14255, DB04255 and DB16255. The result is a recovery "
                  "prompt at each reboot until the key is entered and protection is suspended and resumed.",
        expert="No suspend before the flash means a PCR mismatch and recovery on the next boot. Use DCU or suspend by hand, and check key escrow beforehand."),
    stats=[Stat(label="The number", value="48 digits, a different one for each laptop"), Stat(label="Dell's tools", value="suspend the lock by themselves"), Stat(label="Models in Dell's article", value="DB14255, DB04255, DB16255, with BIOS 1.2.0"),
           Stat(label="At Windows Update now", value="not offered, says Dell's article"), Stat(label="Without the number", value="Windows anew, files lost"), Stat(label="In this story", value="200 laptops, 185 numbers kept")],
)
