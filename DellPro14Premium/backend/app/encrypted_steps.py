"""The same repair on a laptop whose drive is encrypted with BitLocker.

Pure, like ``engine.py``, which is the only caller. The assumption both
scenarios name: BitLocker is on with a TPM protector, so an ordinary boot
unlocks the drive by itself, and removing an update from the Windows Recovery
Environment (WinRE) asks for the 48-digit recovery password first. No key, and
no part of one, is shown or invented anywhere.

What was read (2026-12-12):

* Microsoft Support, "Recovery options in Windows": with BitLocker on, the
  recovery key is needed for *most* recovery options from WinRE, and
  uninstalling updates is one of those options. The page does not name it
  individually; that it asks is the twin's reading.
  https://support.microsoft.com/en-us/windows/experience/backup-recovery/recovery-options-in-windows
* Microsoft Learn, BitLocker recovery overview: the recovery password is a
  48-digit number, kept in Microsoft Entra ID, AD DS, a text file or print.
  https://learn.microsoft.com/en-us/windows/security/operating-system-security/data-protection/bitlocker/recovery-overview
* Microsoft Learn, BitLocker device encryption: on an Entra or domain joined
  device using device encryption, protection is switched on only once the key
  has been backed up. So "no key anywhere" is a failure of management, not
  the usual state of a managed laptop.
  https://learn.microsoft.com/en-us/windows/security/operating-system-security/data-protection/bitlocker/
* Dell's general support article: BitLocker turns on when Windows is first
  set up; it names no model.
  https://www.dell.com/support/kbdoc/en-us/000124701/automatic-windows-device-encryption-bitlocker-on-dell-systems

The minutes are illustrative.
"""

from __future__ import annotations

from .leveling import L
from .models import ScenarioInfo

ESCROWED = "escrowed-key"
NO_KEY = "no-escrowed-key"

#: Illustrative: find the key in the directory and type 48 digits over KVM.
UNLOCK_MINUTES = 3
#: Illustrative: look everywhere a key could be, and find none.
SEARCH_MINUTES = 5
#: Minutes in a working day, for the illustrative round trip.
WORKDAY_MINUTES = 8 * 60

#: Where each scenario's recovery key is.
KEY_SOURCE = {ESCROWED: "directory", NO_KEY: "none"}

#: Stretches of the plain repair at whose end the drive cannot be read.
_LOCKED_PHASES = ("off", "connect", "poweron", "consent")

SCENARIOS = [
    ScenarioInfo(
        id=ESCROWED,
        title=L(standard="Encrypted drive, key held by IT"),
        summary=L(
            novice=(
                "The disk is scrambled to protect it, and the company saved "
                "the long unlock number. The repair takes a few minutes more."
            ),
            standard=(
                "BitLocker is on and the recovery key is in the company "
                "directory. The technician types it over the remote keyboard "
                "and the repair goes on."
            ),
            expert="BitLocker (TPM); key escrowed. One unlock step.",
        ),
    ),
    ScenarioInfo(
        id=NO_KEY,
        title=L(standard="Encrypted drive, no key anywhere"),
        summary=L(
            novice=(
                "The disk is scrambled and nobody saved the unlock number. IT "
                "can reach the laptop and still cannot repair it."
            ),
            standard=(
                "BitLocker is on and no copy of the recovery key exists. The "
                "laptop is reachable out-of-band and cannot be repaired in "
                "place without losing what is on it."
            ),
            expert="BitLocker (TPM); no escrow. Reachable, not repairable.",
        ),
    ),
]

_INTRO = {
    ESCROWED: (
        L(standard="An encrypted drive, and IT has the key"),
        L(
            novice=(
                "Most company laptops keep the disk scrambled, so a thief "
                "cannot read it. Windows unscrambles it by itself on a normal "
                "morning. The repair tools do not: they ask for a long unlock "
                "number first. In this story the company saved it."
            ),
            standard=(
                "Assumption: BitLocker is on with a TPM protector. A normal "
                "boot unlocks the drive unattended; removing an update from "
                "the recovery menu asks for the 48-digit recovery key. Here "
                "it was backed up to the company directory when encryption "
                "was turned on."
            ),
            expert="BitLocker, TPM protector. Key escrowed to the directory.",
        ),
    ),
    NO_KEY: (
        L(standard="Reachable, and still not repairable"),
        L(
            novice=(
                "The disk is scrambled and the unlock number was never saved "
                "anywhere IT can look. Watch how far the remote repair gets, "
                "and the laptops-posted number at the end."
            ),
            standard=(
                "Assumption: BitLocker is on with a TPM protector and no copy "
                "of the recovery key exists: the laptop was encrypted by hand "
                "with no backup policy, or its directory record was deleted. "
                "A properly managed fleet should not be in this state."
            ),
            expert="BitLocker, TPM protector, no escrow. Shipped 1.",
        ),
    ),
}


def intro(scenario: str) -> tuple[str, str]:
    return _INTRO[scenario]


def _unlock_step(base: dict) -> dict:
    """KVM is open and WinRE asks for the key; the technician has it."""
    return {
        **base,
        "phase": "unlock",
        "label": L(standard="WinRE asks for the recovery key, and IT has it"),
        "description": L(
            novice=(
                "The technician can now see the screen and picks the choice "
                "that removes the update. Before it will touch the disk, the "
                "repair system asks for a 48-digit number that unscrambles "
                "it. The company saved that number when the laptop was set "
                "up. The technician looks it up and types it in from miles "
                "away, and the disk opens."
            ),
            plain=(
                "The remote screen is open. Choosing to uninstall the update "
                "brings up a BitLocker prompt for the 48-digit recovery key. "
                "The technician finds it in the company directory, matched to "
                "the key ID on screen, and types it over the remote keyboard. "
                "The drive unlocks."
            ),
            standard=(
                "The session opens on the recovery menu, and choosing to "
                "uninstall the update stops at a BitLocker prompt: the drive "
                "is encrypted, and WinRE started by a technician is not the "
                "boot the TPM releases the key to. The technician matches the "
                "key ID on screen to the record in the company directory and "
                "types the 48-digit recovery password over the hardware KVM. "
                "The drive unlocks. About three minutes, illustrative."
            ),
            technical=(
                "Uninstall Updates raises the BitLocker recovery prompt (TPM "
                "protector; reading of Microsoft's 'most recovery options'). "
                "Recovery password retrieved by key ID from the directory, "
                "entered over oob-kvm. driveLocked true to false."
            ),
            expert="Key ID matched, 48-digit password typed over KVM. Unlocked.",
        ),
        "duration": UNLOCK_MINUTES,
        "cost": 2,
        "needs_unlock": True,
        "locked": False,
    }


def _repair_step(base: dict) -> dict:
    return {
        **base,
        "description": L(
            novice=(
                "With the disk open, the technician removes the latest update "
                "and waits. This is still the slowest part, about twenty-five "
                "minutes, done over a home Wi-Fi connection."
            ),
            plain=(
                "With the drive unlocked, the technician uninstalls the "
                "latest update from the recovery menu. About 25 minutes "
                "(illustrative), still the longest step."
            ),
            standard=(
                "With the drive unlocked, the technician uninstalls the "
                "latest quality update from WinRE over the hardware KVM. The "
                "drawn path still ends at the screen and keyboard and passes "
                "through neither Windows nor the SSD: the hop counter reads "
                "zero, though the disk being repaired is now readable to the "
                "recovery environment. About 25 minutes (illustrative)."
            ),
            technical=(
                "Uninstall latest quality update in WinRE with the OS volume "
                "unlocked. osHopsOnPath = 0. About 25 min (illustrative)."
            ),
            expert="Update rolled back on the unlocked volume. About 25 min.",
        ),
        "locked": False,
    }


def _handback_step(base: dict) -> dict:
    return {
        **base,
        "description": L(
            novice=(
                "Windows is running again and nothing was posted. The saved "
                "unlock number is what kept it that way. Because it was used, "
                "IT should now replace it with a new one."
            ),
            standard=(
                "Windows is up, the agent checks in, and devices shipped is "
                "zero. The repair cost a few more minutes than on an "
                "unencrypted drive, all of them depending on a key that was "
                "backed up beforehand. A recovery password read by a person "
                "is worth rotating; whether this fleet does so is a policy "
                "the twin does not model."
            ),
            expert="Shipped 0. Escrow made the difference; rotate the key.",
        ),
        "locked": False,
    }


def _no_key_prompt(base: dict) -> dict:
    return {
        **base,
        "phase": "unlock",
        "label": L(standard="WinRE asks for the recovery key, and there is none"),
        "description": L(
            novice=(
                "The technician picks the choice that removes the update, and "
                "the repair system asks for the 48-digit unlock number. IT "
                "searches its records. The user does not have a printout. "
                "Nobody has it. The technician can switch the laptop on and "
                "see its screen, and can get no further with what is on the "
                "disk."
            ),
            plain=(
                "Choosing to uninstall the update brings up the BitLocker "
                "prompt. There is no key in the directory and no printout. "
                "Power control and the remote screen still work; the drive "
                "stays locked, so the update stays where it is."
            ),
            standard=(
                "The BitLocker prompt appears and there is nothing to type. "
                "The directory holds no recovery password for this key ID and "
                "the user was never given one. Out-of-band management has "
                "done all it can: the technician can power the machine and "
                "see its screen, and cannot unlock it. Microsoft documents no "
                "way round a lost recovery password, and AMT is not one: it "
                "works below the operating system, not below the encryption."
            ),
            technical=(
                "Recovery prompt on Uninstall Updates; no password for the "
                "key ID in the directory or with the user. KVM and power "
                "control intact; OS volume stays locked. AMT does not touch "
                "the BitLocker protectors."
            ),
            expert="No password for the key ID. Volume stays locked.",
        ),
        "duration": SEARCH_MINUTES,
        "cost": 3,
        "needs_unlock": True,
        "locked": True,
    }


def _no_key_end(round_trip_days: float) -> dict:
    days = f"{round_trip_days:g}"
    return dict(
        phase="handback",
        label=L(standard="Reachable, not repairable — one laptop shipped"),
        description=L(
            novice=(
                "The technician closes the remote view and the laptop goes in "
                "a box. Posting it does not bring the files back: the workshop "
                "has no unlock number either, so it will most likely wipe the "
                "disk and install Windows again. Anything not copied somewhere "
                "else is lost. Wiping it from far away instead would lose the "
                "same files."
            ),
            plain=(
                "The session is closed and the laptop is sent in, about "
                f"{days} working days there and back (illustrative). A bench "
                "has no key either: expect a reinstall, and the loss of "
                "anything not synced elsewhere. A wipe from the recovery menu "
                "would lose the same data."
            ),
            standard=(
                "The laptop can still be reached, and it is shipped: one "
                f"device, about {days} working days (illustrative). Shipping "
                "buys hands and a spare machine, not the data. Without the "
                "recovery password a bench can do no better with a locked "
                "drive, unless it gets the normal boot working so the TPM "
                "unlocks it again; otherwise it reimages, and whatever was "
                "not synced elsewhere is lost. A remote reset that removes "
                "everything may also be possible: Microsoft says WinRE asks "
                "for the key before one when the drive uses a PIN or password "
                "protector, and does not say so for the TPM alone. It loses "
                "the same data, and the twin does not play it."
            ),
            technical=(
                f"KVM closed; shipped, ~{days} working days (illustr.). "
                "Reimage loses unsynced data, at the bench or by a Remove "
                "everything reset (not played; key prompt documented only for "
                "TPM+PIN and password protectors). outOfBandReachable true."
            ),
            expert="Shipped 1, data loss on reimage. Still reachable.",
        ),
        active_regions=["mgmt-server", "home-router", "wifi", "csme", "ac-adapter"],
        host_state="off", os_running=False, host_on=False,
        need="none", path=None, kvm=False, user=3,
        duration=round_trip_days * WORKDAY_MINUTES, cost=5,
        locked=True,
    )


def check_script(steps: list[dict]) -> None:
    """Refuse a script that removes an update from a drive still locked."""
    for s in steps:
        if s.get("removes_update") and s.get("locked"):
            raise ValueError(
                f"step {s['phase']!r} removes an update while the drive is locked"
            )


def encrypted_steps(
    steps: list[dict], scenario: str, round_trip_days: float
) -> list[dict]:
    """The plain repair's stretches rewritten for an encrypted drive.
    ``KeyError`` for a scenario that does not exist."""
    key = KEY_SOURCE[scenario]
    out: list[dict] = []
    for s in steps:
        s = {**s, "locked": s["phase"] in _LOCKED_PHASES, "key": key}
        if s["phase"] != "repair":
            if s["phase"] == "handback":
                s = _handback_step(s)
            out.append(s)
            continue
        if key == "none":
            prompt = _no_key_prompt(s)
            prompt.pop("removes_update", None)
            out.append(prompt)
            out.append({**_no_key_end(round_trip_days), "key": key})
            break
        out.append(_unlock_step(s))
        out.append(_repair_step(s))
    check_script(out)
    return out
