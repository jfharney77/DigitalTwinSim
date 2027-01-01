"""What the fingerprint mouse twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The office, what a mouse costs, how many had bought a reader of their own, and how many change desks.
PEOPLE = 100
PRICE = 45
OWN_READERS = 40
MOVERS = 10

_SUPPORT = ("Dell Pro 5 Wired Fingerprint ESS Mouse MS526C, support page", "https://www.dell.com/Support/MS526C")
_PRESS = ("Thurrott, Dell sells a Windows Hello ESS-compatible mouse", "https://www.thurrott.com/windows/windows-11/337041/dell-sells-a-windows-hello-ess-compatible-mouse")
_CDW = ("CDW, Dell Pro 5 MS526C mouse", "https://www.cdw.com/product/dell-pro-5-ms526c-mouse-fingerprint-ess-usb-2.0-black/9123104")
_ESS = ("Microsoft, Windows Hello Enhanced Sign-in Security", "https://learn.microsoft.com/en-my/windows-hardware/design/device-experiences/windows-hello-enhanced-sign-in-security")
_HELP = ("Microsoft, Using third-party fingerprint readers and cameras with Windows Hello",
         "https://support.microsoft.com/en-au/windows/security/using-third-party-fingerprint-readers-cameras-with-windows-hello")
_FAQ = ("Microsoft, Common questions about Windows Hello for Business", "https://learn.microsoft.com/en-us/windows/security/identity-protection/hello-for-business/faq")
_WORKS = ("Microsoft, How Windows Hello for Business works", "https://learn.microsoft.com/en-us/windows/security/identity-protection/hello-for-business/how-it-works")
_REMOVE = ("Dell article 000126053, enroll or remove your fingerprint using Windows Hello",
           "https://www.dell.com/support/kbdoc/en-ed/000126053/how-to-download-and-install-the-fingerprint-reader-driver-for-your-computer-and-then-enroll-or-remove-your-fingerprint-using-windows-hello")
_POLICY = ("Microsoft, PassportForWork policies", "https://learn.microsoft.com/nl-nl/windows/client-management/mdm/passportforwork-csp")
_KEY = ("Yubico, Security Key NFC", "https://www.yubico.com/mu/product/security-key-series/security-key-nfc-by-yubico-black")
_PETRI = ("Petri, on the Windows update KB5101684", "https://petri.com/?p=778757")

FACTS = [
    from_dell("The mouse is on Dell's support pages as Dell Pro 5 Wired Fingerprint ESS Mouse MS526C. ESS stands for Enhanced Sign-in Security.", *_SUPPORT, "2026-12-30"),
    from_other("$45, up to 6,000 dpi, black, and the same shape for either hand. \"Back in February, Microsoft added support\" for readers on a cable.", *_PRESS, "2026-12-30"),
    from_other("Three buttons and a cable of 1.8 m. This shop asks $46.99.", *_CDW, "2026-12-30"),
    from_other("The strict sign-in works only with readers that compare the finger themselves, and with a \"Microsoft-issued certificate burned into the device during manufacturing\". The reader and Windows "
               "talk in a protected session. Other readers aren't even shown to Windows.", *_ESS, "2026-12-30"),
    from_other("Switching the protection on removes fingerprints and passkeys that were made without it. It's a setting for the whole PC, and the lowest level counts for everybody who uses it.", *_ESS, "2026-12-30"),
    from_other("With the protection on, a reader or camera from another maker may not work. Switching it off removes the fingerprints and passkeys that were made with it.", *_HELP, "2026-12-30"),
    from_other("Fingerprint data stored in an external reader \"is device specific, doesn't roam, never leaves the module\". The PIN is always there as the way back and can't be taken away.", *_FAQ, "2026-12-30"),
    from_other("An update for Windows 11 versions 24H2 and 25H2 brings the support for readers on a cable.", *_PETRI, "2026-12-30"),
    from_other("What Windows Hello sets up for signing in is \"bound to the device\". The private key \"is stored locally\" and \"can't be exported\".", *_WORKS, "2026-12-31"),
    worked_out("If the key stays in the PC on which it was made, a finger has to be set up at every PC where it is to be used, whatever the mouse remembers."),
    from_dell("Windows removes a fingerprint in Settings, under Accounts and the sign-in options, with a button named Remove.", *_REMOVE, "2026-12-31"),
    from_other("An administrator can set the protection for a company's PCs with a policy named Enable ESS with Supported Peripherals. Set to 1, readers without the certificate are blocked.", *_POLICY, "2026-12-31"),
    from_other("A simple security key from Yubico is $29. It works with Windows and is plugged in wherever it is needed.", *_KEY, "2026-12-31"),
    worked_out("100 mice at $45 are $4,500."),
    illustrative("The 100 people, the 40 with a reader of their own, the 10 who change desks, and the two customers, with forty sign-ins a day at four seconds for a PIN and one for a finger."),
]

#: What was built differently from product_specs/DellMouseMS526C.md, and why.
CHANGES = [
    "The tour asks why this reader is let in, because the question has to come right before the signature step. The spec's question, whose finger opens a borrowed mouse, is answered in the step after it.",
    "Settled: Microsoft says that fingerprints stored in an external reader never leave it and don't roam. The spec had only inferred that.",
    "Added: switching the protection off also deletes the fingers and passkeys that were made with it. That makes the last step worse than the spec has it.",
    "Settled by inference: a mouse that knows a finger doesn't open a second PC by itself. Microsoft says that the key is bound to the PC on which it was made. It doesn't discuss a mouse that moves.",
    "Open: how many fingers the mouse holds, how to empty it before it is passed on, and how often it is wrong. The product's own guide couldn't be opened.",
]
