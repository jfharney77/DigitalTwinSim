"""The tour: from the helper on the drive to the one that comes from outside, and to what neither can bring."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .facts import EMPTY_DRIVE, KEY_LOST, REPAIRABLE, ROOM_TOO, WINDOWS_ONLY
from .leveling import L

SIGNATURE_STEP_ID = "the-toolbox-was-in-the-same-house"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a PC that won't start, to see where its helper lives and what happens when that place burns too.",
            standard="Seven stops: the helper on the drive, the address in the firmware, and the files that neither can bring back.", expert="Local recovery, BIOSConnect and the limits of both, in seven stops."),
    beats=[
        beat("two-rooms", "A helper in the room next door", "Two rooms on one drive", ["drive", "windows", "room"], dict(
            novice="Think of the drive in a PC as a house with two rooms. Windows and your files live in the big one. In the small one waits a helper with a toolbox, for the day when Windows can't get up.",
            standard="Two partitions on one drive: Windows with the files, and SupportAssist OS Recovery. After several failed starts the helper comes by itself.",
            expert="OS volume and recovery partition on one SSD."), ms=20_000),
        beat("an-address", "A chip that knows one address", "And one address on a chip", ["firmware", "network", "dell"], dict(
            novice="Under the house is a chip. It wakes up before everything else, and it isn't part of the drive. It knows where Dell keeps spare helpers, and it can get into the Wi-Fi without any Windows.",
            standard="The firmware is on the main board and not on the drive. Its function BIOSConnect can reach Dell over the network by itself.",
            expert="BIOSConnect: network boot from Dell, independent of the disk."), ms=20_000),
        beat("the-easy-ones", "The easy ones", "The helper from the room next door", ["room", "helper", "pcs"], dict(
            novice=f"A hundred PCs don't start. In {WINDOWS_ONLY} of them only Windows is ill. The helper steps out of the small room and mends it. These are the green squares.",
            standard=f"{WINDOWS_ONLY} of a hundred have an unharmed drive and a damaged Windows. The local helper repairs them, files and all.",
            expert=f"{WINDOWS_ONLY} local repairs."), whole=True, ms=26_000,
             question=question(L, dict(novice="In the next PCs the drive itself is going bad, and the small room is gone too. What can still fetch a helper?",
                                       standard="On the next PCs the drive is failing, and the helper's partition with it. What can still fetch a helper?", expert="Both partitions corrupt: what can still load the recovery image?"),
                               [(dict(novice="Windows, if you start it once more", standard="Windows", expert="The OS"), False),
                                (dict(novice="The drive, because the helper has a room of its own", standard="The drive itself", expert="The local partition"), False),
                                (dict(novice="The chip on the board", standard="The firmware on the main board", expert="The firmware"), True)],
                               dict(novice="The chip isn't on the drive, so the trouble there doesn't touch it. It only needs a way to the internet.",
                                    standard="The firmware is the only one of the three that isn't on the damaged drive.", expert="It is off-disk and has its own network stack."))),
        beat(SIGNATURE_STEP_ID, "The toolbox was in the same house", "The helper's room is damaged too", ["drive", "room", "firmware", "network", "dell", "helper"], dict(
            novice=f"Both rooms are orange. The helper had a room of its own, but it was in the same house, and the house is falling down. Now follow the line at the bottom. The chip asks Dell, and a new helper arrives over the network. It starts without touching "
                   f"the drive. Of these {ROOM_TOO} PCs {REPAIRABLE} are mended and {ROOM_TOO - REPAIRABLE} have to be emptied, and all of them run again.",
            standard=f"A second partition doesn't help against a failing drive. The firmware loads the helper from Dell, 1 to 2 GB, and starts it without the drive. All {ROOM_TOO} run again, {REPAIRABLE} with their files and {ROOM_TOO - REPAIRABLE} without.",
            expert=f"One failure domain for OS and recovery partition. BIOSConnect sits outside it: {ROOM_TOO} booted, {REPAIRABLE} repaired, {ROOM_TOO - REPAIRABLE} reset."), whole=True, ms=36_000),
        beat("an-empty-house", "Even an empty drive", "A new drive with nothing on it", ["drive", "helper", "pcs"], dict(
            novice=f"Here {EMPTY_DRIVE} PCs got a new drive with nothing on it. That is no trouble for the chip. A helper comes, Windows comes, and the PC is like new. The eight that are still orange have something broken that no download can mend.",
            standard=f"{EMPTY_DRIVE} blank drives get the helper and then the newest Windows. Eight PCs have a fault in the hardware and stay down.",
            expert=f"{EMPTY_DRIVE} bare-metal cloud restores, 8 hardware faults."), whole=True, ms=20_000),
        beat("no-road", "An address is no use without a road", "The same hundred without internet", ["firmware", "network", "dell"], dict(
            novice="On a building site without internet the chip can only knock at a closed door. Then the PC has what is on its own drive and no more. For such places somebody should make a rescue stick beforehand.",
            standard="Without a network the whole second way is gone, and the count falls back to that of the first step.",
            expert="No link, no BIOSConnect. Prepare recovery media."), ms=20_000),
        beat("not-your-files", "What nobody can send", "Running again, but where is the key?", ["windows", "key", "pcs"], dict(
            novice=f"Look at the blue squares. These PCs run, and their files are gone. For {KEY_LOST} of them the files were still there, only locked, and nobody had the key. Dell can send a helper and a Windows. It can't send your letters. Whoever keeps a "
                   "copy and a key somewhere else has nothing to fear here.",
            standard=f"Ninety-two of a hundred run again, and 47 of those without their files. {KEY_LOST} are blue only because the BitLocker key was missing. The machine comes back almost always, and the files only if someone looked after them beforehand. Try it with "
                     "your own hundred under the map on the first page.",
            expert=f"92 up, 45 with data. {KEY_LOST} lost to missing key escrow."), whole=True, ms=28_000),
    ],
)
