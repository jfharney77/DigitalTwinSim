"""What the BIOS update and BitLocker twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The story: one model of laptop, bought 200 times, and the numbers that somebody kept. Illustrative.
LAPTOPS = 200
KEPT = 185
MINUTES_A_CALL = 10
#: The recovery key.
DIGITS = 48

_READ = "2027-01-01"
_PLUS = ("Dell article 000358493, BIOS 1.2.0 and the BitLocker recovery screen, changed 23 May 2026", "https://www.dell.com/support/kbdoc/en-in/000358493/")
_SUSPEND = ("Dell article 000134415, updating the BIOS with BitLocker enabled", "https://www.dell.com/support/kbdoc/000134415")
_GPU = ("Dell article 000216539, BIOS update through Windows Update, changed 18 May 2026",
        "https://www.dell.com/support/kbdoc/en-in/000216539/bios-update-through-windows-update-fails-on-computers-with-a-discrete-graphics-processing-unit-gpu")
_TPM = ("Dell article 000125409, BitLocker with TPM in Windows", "https://www.dell.com/support/kbdoc/en-in/000125409/how-to-enable-or-disable-bitlocker-with-tpm-in-windows?lang=en")
_REBOOT = ("Dell community, BitLocker suspended by Dell Command BIOS update",
           "https://www.dell.com/community/en/conversations/latitude/bitlocker-suspended-by-dell-command-bios-update/647f9cbcf4ccf8a8de0e7548")
_XPS = ("Dell community, XPS 13 9360 asks for BitLocker after update", "https://www.dell.com/community/XPS/XPS-13-9360-Asks-for-BitLocker-after-Update/td-p/8017862/page/10")

FACTS = [
    from_dell("BIOS 1.2.0 for the Dell 14 Plus (DB14255), its 2-in-1 (DB04255) and the 16 Plus (DB16255) could end at the recovery screen when it came through Windows Update. \"Updating the BIOS changes security settings, which can make "
              "BitLocker ask for a recovery key\", and Windows Update doesn't pause BitLocker by itself.", *_PLUS, _READ),
    from_dell("Through Dell SupportAssist, or downloaded from Dell.com, it doesn't happen.", *_PLUS, _READ),
    from_dell("Dell took this update out of Windows Update. The article expected it back around November 2025, was changed in May 2026 and still says that it is unavailable there.", *_PLUS, _READ),
    from_dell("The recovery key is \"a 48-digit number\". It can be in a Microsoft account, a work or school account, on a printout or on a USB stick. The first eight digits of its ID show which key belongs to the laptop.", *_PLUS, _READ),
    from_dell("\"Dell tools like Dell Command Update and Dell Update contain integrated logic that automatically suspends BitLocker\". In the same article, about laptops with a graphics card of their own: Windows Update has no such logic.",
              *_GPU, _READ),
    from_dell("\"Most computers enable BitLocker during the Windows Out of Box Experience\", the questions that a new laptop asks on its first day.", *_GPU, _READ),
    from_dell("If BitLocker isn't suspended before a BIOS update, \"the computer asks for this recovery key on each reboot.\" Dell's steps: suspend protection, update, resume protection.", *_SUSPEND, _READ),
    from_dell("\"If the recovery key is unknown, this can result in data loss or an unnecessary operating system reinstall.\"", *_SUSPEND, _READ),
    from_dell("Suspending is \"a temporary state - it does not decrypt the drive.\" Meanwhile the drive opens without the chip having to agree.", *_TPM, _READ),
    from_dell("After an update by Dell Command Update the lock stays suspended until the laptop has been restarted, an administrator reports.", *_REBOOT, _READ),
    from_dell("In 2021 the owner of an XPS 13 9360 found no key anywhere after such an update. Resetting the BIOS and the repair tools didn't help.", *_XPS, "2026-12-30"),
    worked_out("185 calls of ten minutes are almost 31 hours. 200 keys of 48 digits are 9,600 digits."),
    illustrative("200 laptops of one model, ten minutes for a call, and 15 laptops whose key nobody has. All 200 stopping at once is the worst case. Dell doesn't say how many laptops really stopped."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellBIOSUpdateBitLocker.md, and why.
CHANGES = [
    "The spec had inferred that Dell's own tools suspend the lock. It is now read: Dell says so of Dell Command Update and Dell Update.",
    "The spec asks whether the update is still held back at Windows Update. By the article, as read on 2027-01-01, it is unavailable there. So the twin tells of a morning that could happen, and the facts give the state of things.",
    "Step 4 has more than the number in it: typing the key once isn't enough, because the laptop asks again at every start until the lock has been suspended and resumed.",
    "The price of the tap on the shoulder was added: until the restart the disk opens without the chip having to agree.",
    "The watchman's photograph is told in the words and isn't a block. The chip's reading on the map says what it does.",
]
