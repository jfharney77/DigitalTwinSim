"""A hundred PCs that don't start, and how many run again, with their files or without.

The ledger counts PCs. The three rows always add to a hundred.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import EMPTY_DRIVE, KEY_LOST, OTHER, PCS, REPAIRABLE, ROOM_TOO, WINDOWS_ONLY
from .leveling import L

ACT_PHASE = "recover"
ACT_TITLE = "A hundred PCs don't start. Who can help them, and what comes back"
INTRO = L(
    novice="When Windows won't start, a PC needs a second small program from which it can be mended. Dell keeps such a helper on the same drive, in a room of its own. That is handy until the drive itself breaks. "
           "Watch what happens to a hundred PCs when the helper can also be fetched from Dell, and what it can't bring back.",
    standard="SupportAssist OS Recovery sits in a partition of its own on the PC's drive. If the drive is damaged there as well, the firmware can fetch the same helper from Dell over the network. A hundred PCs are followed here, with "
             "their files and without.",
    expert="Local recovery partition, and BIOSConnect as the off-disk fallback. 100 non-booting PCs by outcome.")


def outcome(windows_only: int, room_too: int, repairable: int, empty: int, other: int, *, fetch: bool, fetch_empty: bool = True, keys_lost: int = 0) -> tuple[int, int, int]:
    """PCs that run with all files, run without them, and don't run.

    ``repairable`` counts among ``room_too``. ``keys_lost`` are repairable PCs whose drive nobody can unlock, so they are reset.
    """
    with_files = windows_only + (repairable if fetch else 0)
    without = (room_too - repairable if fetch else 0) + (empty if fetch and fetch_empty else 0)
    assert 0 <= keys_lost <= with_files
    total = windows_only + room_too + empty + other
    return with_files - keys_lost, without + keys_lost, total - with_files - without


def _story(**how) -> tuple[int, int, int]:
    return outcome(WINDOWS_ONLY, ROOM_TOO, REPAIRABLE, EMPTY_DRIVE, OTHER, **how)


def book(with_files: int, without: int, dead: int):
    return ledger("What becomes of the hundred PCs", "PCs", [("Running, with all their files", with_files), ("Running, files gone", without), ("Not running", dead)],
                  "PCs that didn't start", "illustrative")


def _step(label: str, when: str, prose: dict[str, str], result: tuple[int, int, int], *, windows: str, room: str, fetch: str, key: str = "", hold: int = 3) -> dict:
    """``fetch`` is "no", "yes" or "blocked"; the room reads what it is on the PCs this step is about."""
    with_files, without, dead = result
    works = room == "ready"
    tones = {"damaged": "warn", "ready": "good", "empty": "off"}
    looks = [
        look("windows", windows, tone=tones.get(windows, "warn")), look("room", room, tone=tones[room]),
        look("firmware", {"no": "not asked", "yes": "asks Dell", "blocked": "asks Dell"}[fetch], tone="off" if fetch == "no" else "on"),
        look("network", {"no": "not used", "yes": "connected", "blocked": "no internet"}[fetch], tone={"no": "off", "yes": "on", "blocked": "warn"}[fetch]),
        look("dell", {"no": "not asked", "yes": "sends 1 to 2 GB", "blocked": "out of reach"}[fetch], tone="on" if fetch == "yes" else "off"),
        look("helper", "at work" if works or fetch == "yes" else "none", tone="good" if works or fetch == "yes" else "warn"),
        look("pcs", f"{with_files + without} of {PCS} run", tone="warn" if dead > OTHER else "good", cells=[("good", with_files), ("second", without), ("warn", dead)]),
        look("key", key or "known", tone="warn" if key else "good"),
        look("stick", "unused", tone="off"),
    ]
    lines = []
    if works:
        lines.append(line("room", "helper", tone="good"))
    if fetch != "no":
        lines.append(line("firmware", "network", tone="on" if fetch == "yes" else "warn", weight=0.2, moving=fetch == "yes"))
    if fetch == "yes":
        lines += [line("network", "dell", tone="on", weight=0.2), line("dell", "helper", tone="good")]
    if works or fetch == "yes":
        lines.append(line("helper", "pcs", tone="good"))
    lit = ["windows", "room", "pcs", *(["firmware", "network"] if fetch != "no" else []), *(["dell"] if fetch == "yes" else []), *(["helper"] if works or fetch == "yes" else []), *(["key"] if key else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(*result),
                readouts=[readout("running again", f"{with_files + without} of {PCS}"), readout("with their files", str(with_files))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Two rooms on one drive", dict(
            novice="A PC keeps everything on its drive. Most of the drive is one big room, with Windows and your files in it. Next to it is a small room, and there sits a helper with a toolbox: a second, small system that can start when "
                   "Windows can't.",
            standard="The drive holds Windows and the files in one large partition and SupportAssist OS Recovery in a small one. A partition is a closed-off part of a drive. The helper starts by itself after Windows has failed several times in a row.",
            expert="OS volume plus a SupportAssist recovery partition on the same SSD. Auto-launch after repeated boot failures, or F12."),
             when="on a good day", lit=["windows", "room"], looks=[look("windows", "all well", tone="good"), look("room", "ready", tone="good")]),
        step(L, SETUP, "And one address on a chip", dict(
            novice="The first thing that wakes up in a PC is a small program on a chip, called the firmware. The chip isn't on the drive. It can join the Wi-Fi by itself, and it knows Dell's address. Both of these have to be switched on in its "
                   "settings.",
            standard="The firmware sits in a chip on the main board, apart from the drive. Its function BIOSConnect can join a network and knows where Dell keeps the helper. It has to be switched on, and so does the helper.",
            expert="BIOSConnect in SPI flash: own network stack and Dell's endpoint, off-disk. Both settings must be enabled."),
             when="on the same day", lit=["firmware", "network", "dell"], looks=[look("firmware", "one address"), look("network", "Wi-Fi or cable"), look("dell", "helpers")]),
        _step("The helper from the room next door", "a hundred PCs", dict(
            novice=f"A hundred PCs don't start. On {WINDOWS_ONLY} of them only Windows is damaged. The helper comes out of its room, mends Windows, and everything is as it was. For the other {PCS - WINDOWS_ONLY} that isn't enough.",
            standard=f"On {WINDOWS_ONLY} of the hundred only Windows is damaged. The helper on the drive starts and repairs it, and the files are untouched. The other {PCS - WINDOWS_ONLY} have a damaged drive, an empty one or a different fault.",
            expert=f"{WINDOWS_ONLY} recovered from the local partition. {PCS - WINDOWS_ONLY} remain."), _story(fetch=False), windows="damaged", room="ready", fetch="no"),
        _step("The helper's room is damaged too", "the next 25", dict(
            novice=f"On these {ROOM_TOO} the drive itself is going bad, and the helper's room went with the rest. Both rooms were in one house. Now the chip on the board does its part. It goes to Dell over the Wi-Fi, fetches a new helper and starts "
                   f"it without asking the drive. {REPAIRABLE} PCs can be mended. {ROOM_TOO - REPAIRABLE} get a new Windows, and their files are gone.",
            standard=f"On {ROOM_TOO} the drive has bad places in both partitions. The firmware connects to Dell and loads the helper, 1 to 2 GB, without needing the drive. {REPAIRABLE} can be repaired with their files, and {ROOM_TOO - REPAIRABLE} have to be reset. "
                     "All of these drives should be replaced soon.",
            expert=f"{ROOM_TOO} with both partitions corrupt: BIOSConnect boots the helper from the cloud. {REPAIRABLE} repaired, {ROOM_TOO - REPAIRABLE} reset."), _story(fetch=True, fetch_empty=False), windows="damaged", room="damaged", fetch="yes", hold=5),
        _step("A new drive with nothing on it", "the next 12", dict(
            novice=f"Somebody has put a new drive into {EMPTY_DRIVE} of the PCs. It is quite empty, with no Windows and no helper. The chip fetches the helper again, and the helper fetches Windows. The PCs run, as on their first day. The old files are on the "
                   "old drive.",
            standard=f"{EMPTY_DRIVE} PCs have a new, empty drive. The firmware loads the helper, and the helper installs the newest Windows from the cloud. {OTHER} are left, with a dead board or something like it. No download helps those.",
            expert=f"{EMPTY_DRIVE} blank SSDs: helper by BIOSConnect, then Cloud Restore. {OTHER} have hardware faults."), _story(fetch=True), windows="empty", room="empty", fetch="yes", hold=4),
        _step("The same hundred without internet", "on a building site", dict(
            novice="Now put the same hundred PCs on a building site with no internet. The chip still knows the address, but there is no road to it. Only the PCs whose own helper is unharmed get any help. The drawing shows one of the others.",
            standard=f"Without a network the firmware can't fetch anything. The result is that of the first step: {WINDOWS_ONLY} are repaired from their own drive, and the rest have to wait for a line or for a rescue stick that somebody made before. The drawing shows one that waits.",
            expert=f"No connectivity: back to {WINDOWS_ONLY} local recoveries, unless recovery media exist."), _story(fetch=False), windows="damaged", room="damaged", fetch="blocked", hold=3),
        _step("Running again, but where is the key?", "back online", dict(
            novice=f"The internet is back. But many drives are locked with a code, so that a thief can't read them. To mend such a drive the helper asks for the key, a long number. For {KEY_LOST} PCs nobody can find it. They have to be emptied, and then they run "
                   "without their files.",
            standard=f"With a network {PCS - OTHER} of the hundred run again. For {KEY_LOST} of those that could have been repaired nobody has the BitLocker key, the long number that opens an encrypted drive. Only a reset is left for them, and it deletes everything.",
            expert=f"{KEY_LOST} repairable but locked by BitLocker without a recovery key: reset, data lost."), _story(fetch=True, keys_lost=KEY_LOST), windows="locked", room="damaged", fetch="yes", key="lost", hold=4),
    ])


_FAULTS = [("as in the story", (WINDOWS_ONLY, ROOM_TOO, REPAIRABLE, EMPTY_DRIVE, OTHER)), ("mostly Windows alone", (80, 8, 3, 4, 8)), ("mostly bad or new drives", (20, 40, 16, 32, 8))]


def _answer(faults, net: str, lost: float):
    windows_only, room_too, repairable, empty, other = faults
    fetch = net == "yes"
    keys_lost = round((windows_only + (repairable if fetch else 0)) * lost)
    with_files, without, dead = result = outcome(windows_only, room_too, repairable, empty, other, fetch=fetch, keys_lost=keys_lost)
    why = {"yes": "", "no": " There is no internet, so the firmware can't fetch a helper.", "off": " There is internet, but BIOSConnect is switched off in the firmware, so it doesn't ask."}[net]
    said = f"{with_files + without} of {PCS} PCs run again, {with_files} of them with their files.{why}"
    return book(*result), said, "good" if with_files >= PCS / 2 else "warn"


WHAT_IF = what_if(
    "Your own hundred PCs",
    L(novice="Choose what is wrong with the PCs, whether there is internet, and how many keys are lost. The internet decides how many run again. The keys decide how many still have their files.",
      standard="Choose the faults, the network and the lost keys. The network moves PCs out of the last row. The keys move them from the first row to the second.",
      expert="Fault mix, connectivity and key escrow."),
    [("faults", "What is wrong", _FAULTS, 0), ("net", "The way to Dell", [("internet, and BIOSConnect is on", "yes"), ("no internet", "no"), ("internet, but BIOSConnect is off", "off")], 0),
     ("keys", "Keys to encrypted drives", [("all known", 0.0), ("about a third are lost", KEY_LOST / (WINDOWS_ONLY + REPAIRABLE)), ("all lost", 1.0)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The firmware and Dell, sending a new helper",
    second="Runs again, but its files are gone",
    good="Runs with its files, or in good order",
    warn="Doesn't run, damaged or lost",
    ledger={"Running, with all their files": "good", "Running, files gone": "second", "Not running": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
