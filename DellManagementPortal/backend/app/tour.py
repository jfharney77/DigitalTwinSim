"""The Management Portal's tour: from one password for a hundred PCs to one for each, and to a list nobody can read."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-leak-one-pc"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a company with a thousand PCs, to see what a leaked password can open.",
            standard="Seven stops from one shared BIOS password to a thousand single ones, and to the day the list is gone.", expert="Per-device BIOS passwords: blast radius, coverage, tenant exit."),
    beats=[
        beat("a-thousand-pcs", "A thousand PCs", "A thousand PCs, ten to a square", ["fleet"], dict(
            novice="Every small square is ten PCs of one company. Below Windows each PC has settings that decide how it starts, and a password can guard them.",
            standard="The company's 1,000 PCs, ten to a square. A BIOS password can guard the settings below Windows.", expert="1,000 clients, BIOS admin password."), ms=18_000),
        beat("the-list-and-its-pillar", "The list and what it stands on", "A list, and what it stands on", ["list", "subscription", "agent"], dict(
            novice="In the middle is a list with a line for every PC, shown on a web page from Dell. It stands on Intune, a service from Microsoft that has to be paid for. A small Dell program on each PC does "
                   "the setting.",
            standard="Dell's portal shows the list. Microsoft's Intune, a subscription, makes up the passwords and stores them, and a Dell program on each PC sets them.",
            expert="Portal reads, Intune stores, DCECMI applies."), whole=True, ms=24_000),
        beat("the-rule-passes-by", "The rule passes by the dangerous ones", "The rule goes out", ["fleet", "list", "leak"], dict(
            novice="Nine hundred PCs had no password, and each now has its own. The hundred orange ones share an old password, and the rule can't touch a PC that already has one. So the old danger is still "
                   "there: one leak, a hundred PCs.",
            standard="900 PCs get their own password. The 100 with the old shared one are skipped, so one leak still opens 100.", expert="Pre-existing passwords are skipped. Leak radius still 100."), whole=True, ms=24_000),
        beat("all-in-the-list", "All thousand in the list", "The old password is taken away", ["fleet", "list", "administrator"], dict(
            novice="Somebody has taken the old password off, PC by PC, and then the rule reached those as well. A thousand passwords lie in one list. Tomorrow the administrator will read one of them out on the "
                   "phone, and a stranger will be listening.",
            standard="With the old password gone, all 1,000 are in the list. Tomorrow one of them will be read out on the phone, and a stranger will overhear it.",
            expert="1,000 of 1,000 listed. Next: one password is exposed."), whole=True, ms=28_000,
             question=question(L, dict(novice="A stranger overhears the BIOS password of one PC. How many of the thousand PCs can they open with it?",
                                       standard="A stranger overhears one BIOS password. How many PCs does it open?", expert="One password exposed: how many devices?"),
                               [(dict(novice="All 1,000, because all the passwords are in the same list", standard="1,000, they are all in one list", expert="1,000"), False),
                                (dict(novice="100, the ones that had the old password in common", standard="100, those that used to share one", expert="100"), False),
                                (dict(novice="1, because no two PCs have the same password any more", standard="1, since no two are the same", expert="1"), True)],
                               dict(novice="A password opens the PCs that have it, and now each one belongs to a single PC. The list is opened with an account and not with one of these passwords.",
                                    standard="No two PCs have the same one, and a BIOS password doesn't open the list.", expert="Unique per device, and the list is behind the admin account."))),
        beat(SIGNATURE_STEP_ID, "One leak, one PC", "One password gets out", ["leak", "administrator", "list", "fleet"], dict(
            novice="The stranger has one password, and it opens one PC. The other nine hundred and ninety-nine don't know it. And when it has been used, that PC gets a new one by itself, so even the one that was "
                   "overheard is soon worth nothing. A leak that used to open a hundred PCs has become a small matter.",
            standard="One password opens one PC, a thousandth of the fleet, where the old one opened a hundred. After it has been used, it is changed by itself. The thing to guard is now the account that can "
                     "open the whole list.",
            expert="Radius 1 of 1,000, with rotation after use. The admin account inherits the risk."), whole=True, ms=36_000),
        beat("locked-and-sold", "Sold with the lock on", "Fifty PCs are sold", ["sold", "fleet"], dict(
            novice="Fifty PCs are sold. Taking them off the list doesn't take the password off the PC. The buyers have laptops with a lock and no key.",
            standard="Removing a PC from the management leaves its password in it. These 50 should have been cleared first.", expert="Unenrol doesn't clear. Clear first."), whole=True, ms=18_000),
        beat("the-list-is-gone", "The list is gone, the locks are not", "The subscription ends", ["list", "copy", "support", "fleet"], dict(
            novice="A year later the company stops paying for the service, and nobody made a copy. The passwords are still in every PC, and nobody knows them. Dell can help, one PC at a time and against proof. So keep a "
                   "copy, and if you know that you are leaving, clear the passwords first or don't begin.",
            standard="When the subscription ends, the list can't be read, and the PCs keep their passwords. Dell helps PC by PC, against proof of ownership. Keep a copy elsewhere, and clear the passwords before you leave.",
            expert="Tenant exit without an export means 1,000 OEM recoveries. Back up, or clear before exit."), whole=True, ms=28_000),
    ],
)
