"""What the SupportAssist OS Recovery twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The invented hundred, by what is wrong: Windows alone, the helper's room too, a new empty drive, something else.
WINDOWS_ONLY, ROOM_TOO, EMPTY_DRIVE, OTHER = 55, 25, 12, 8
PCS = WINDOWS_ONLY + ROOM_TOO + EMPTY_DRIVE + OTHER
#: Of the PCs whose helper's room is damaged too, how many can be repaired without a reset.
REPAIRABLE = 10
#: Repairable PCs whose drive is encrypted and whose key nobody can find.
KEY_LOST = 20

_CONNECT = ("Dell support, Using BIOSConnect to Boot to SupportAssist OS Recovery",
            "https://www.dell.com/support/kbdoc/en-us/000177771/using-biosconnect-to-recover-supportassist-os-recovery-partition")
_RESET = ("Dell support, SupportAssist OS Recovery", "https://www.dell.com/support/kbdoc/en-us/000177401")
_ADVISORY = ("Dell security advisory DSA-2021-106", "https://www.dell.com/support/kbdoc/en-us/000188682")
_READ = "2026-12-30"

FACTS = [
    from_dell("The helper starts by itself when the PC \"fails to boot into Windows several times in a row\", or by hand through the F12 menu.", *_CONNECT, _READ),
    from_dell("It is first looked for on the drive. If that copy doesn't start, \"BIOSConnect automatically connects to Dell's servers\". Dell also names a drive that was replaced with a new one.", *_CONNECT, _READ),
    from_dell("The download is \"about 1-2 GB in size\". The article says 5 to 10 minutes, and 20 to 30 on a slow line.", *_CONNECT, _READ),
    from_dell("It takes Wi-Fi with a password, or a cable, which it finds by itself. BIOSConnect and SupportAssist OS Recovery both have to be switched on in the firmware's settings.", *_CONNECT, _READ),
    from_dell("Most models since 2018 have it. It is for Windows only, not for Linux.", *_CONNECT, _READ),
    from_dell("The helper checks and mends the start files and the health of Windows. A reset \"permanently deletes all data on the hard drive\". Files can be copied away before. An encrypted drive asks for its BitLocker key.", *_RESET, _READ),
    from_dell("The way through the cloud installs the latest version of Windows. For a rescue stick made in this way Dell asks for a USB drive with at least 24 GB free.", *_RESET, _READ),
    from_dell("Dell computers with Qualcomm processors aren't supported.", *_RESET, _READ),
    from_dell("Until June 2021 BIOSConnect didn't check properly whether the server it had reached was Dell's. Dell mended that with a firmware update for each model.", *_ADVISORY, _READ),
    from_other("The BitLocker recovery key is a number of 48 digits. It may be kept in the owner's Microsoft account, in a work or school account, or by the company's own IT.",
               "Microsoft, Find your BitLocker recovery key", "https://support.microsoft.com/en-us/windows/6b71ad27-0b89-ea08-f143-056f5ab347d6", "2026-12-31"),
    worked_out(f"{WINDOWS_ONLY} + {ROOM_TOO} + {EMPTY_DRIVE} + {OTHER} = {PCS} PCs. Of the {ROOM_TOO} with both rooms damaged {REPAIRABLE} can be repaired and {ROOM_TOO - REPAIRABLE} have to be reset."),
    illustrative("Who among the hundred has which fault, how many of them can be repaired, and the 20 whose key is lost."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellSupportAssistOSRecovery.md, and why.
CHANGES = [
    "The spec asked how the firmware knows that the download comes from Dell. A security advisory of Dell's says that this check was faulty and was mended in June 2021, so a fact and an option about keeping the firmware up to date were added.",
    "The question is about a drive that is dying and not about a new, empty one, because the empty drive is the step after the signature step.",
    "Whether it can cope with a hotel's sign-in page wasn't found. The page about the hotel says that this has to be tried.",
]
