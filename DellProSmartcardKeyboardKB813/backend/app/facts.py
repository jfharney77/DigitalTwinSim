"""What the KB813 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The working day drawn here, in minutes, and the size of one square of it.
DAY_MIN = 480
SQUARE_MIN = 10
#: When the owner leaves the desk: name, minutes after 8:00, how long.
OUTINGS = (("coffee", 90, 10), ("meeting", 150, 30), ("lunch", 240, 30), ("tea", 360, 10), ("printer", 420, 10))
#: The one outing before which this owner remembers to lock the PC by hand.
BY_HAND = frozenset({"lunch"})
#: How long the owner waits for a spare on the day the badge is at home.
SPARE_WAIT_MIN = 60
AWAY_MIN = sum(length for _, _, length in OUTINGS)

_SHEET = ("Dell Smartcard Keyboard KB813, data sheet",
          "https://i.dell.com/sites/csdocuments/Merchandizing_Docs/ja/jp/dell_smartcard_keyboard_kb813_data_sheet.pdf")
_SHOP = ("Dell's shop in Singapore, keyboards", "https://www.dell.com/en-sg/shop/keyboards/ar/8545")
_POLICY = ("Microsoft, Interactive logon: Smart card removal behavior",
           "https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/security-policy-settings/interactive-logon-smart-card-removal-behavior")
_SERVICE = ("Microsoft, Smart Card Removal Policy Service",
            "https://learn.microsoft.com/sv-se/windows/security/identity-protection/smart-cards/smart-card-removal-policy-service")
_STIG = ("STIG Viewer, Windows 11 rule V-253448", "https://www.stigviewer.com/stigs/microsoft_windows_11/2026-05-19/finding/V-253448")

FACTS = [
    from_dell("A wired USB keyboard with a card reader after ISO/IEC 7816-3, the kind with metal contacts. 615 g, a cable of 1.8 m, one year of warranty.", *_SHEET, "2026-12-30"),
    from_dell("Works with Windows 7, 8.1, 10 and 11, and with Ubuntu and Red Hat Linux.", *_SHEET, "2026-12-30"),
    from_dell("Still sold: 33.72 Singapore dollars, tax included. Dell's shop in the United States no longer shows a page for it.", *_SHOP, "2026-12-30"),
    from_other("When the card is pulled, Windows can do nothing, lock the PC or sign the user off. On a client PC the default is \"No Action\". The page names Windows 10 "
               "and 11 and is kept in Microsoft's archive.", *_POLICY, "2026-12-30"),
    from_other("The setting works only while a Windows service named Smart Card Removal Policy is running. Microsoft advises the lock setting, and signing off for shared "
               "machines.", *_POLICY, "2026-12-30"),
    from_other("The service watches the card that was used to sign in. This page covers Windows 11.", *_SERVICE, "2026-12-30"),
    from_other("The rule book for computers of the US military asks for this setting on Windows 11 too, and treats a PC where nobody has set it as a fault.", *_STIG, "2026-12-30"),
    worked_out(f"Five outings add to {AWAY_MIN} of the {DAY_MIN} minutes, which leaves {DAY_MIN - AWAY_MIN} at the desk. Locking by hand before lunch covers 30 of the {AWAY_MIN}."),
    illustrative("The day itself: 8:00 to 16:00, the five outings, the hour of waiting for a spare, and an owner who remembers to lock the PC only at lunch. No screen timer is "
                 "set in this story."),
    illustrative("That the badge also opens doors, the canteen and the printer. It depends on the company, and on a badge that holds both kinds of chip."),
]

#: What was built differently from product_specs/DellProSmartcardKeyboardKB813.md, and why.
CHANGES = [
    "The spec asked whether the default holds for Windows 11. Microsoft's archived page now names Windows 11 beside 10, and a rule book for Windows 11 still asks "
    "administrators to set it, so the twin keeps \"do nothing\" as the starting point.",
    "The data sheet names only cards with contacts. Many doors read a card without touching it, so the twin says that a badge has to hold both.",
    "The spec has a password on the first step. The twin adds why that matters: the Windows service watches the card that was used to sign in, so a PC opened with a "
    "password would not be locked by a card.",
]
