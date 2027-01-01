# DellMouseMS526C

A twin of Dell Pro 5 Wired Fingerprint ESS Mouse (MS526C). Its one idea: **A mouse with a fingerprint reader that Windows' strictest sign-in accepts, because it compares the finger itself and carries a certificate from the factory: at another desk you are back to your PIN.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellMouseMS526C.md`](../product_specs/DellMouseMS526C.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellMouseMS526C        # backend :8266, frontend :5439
```

Trace endpoint: `GET /api/certificate` (7 steps, the last 5 of them the act, `certificate`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-reader-shows-its-papers` (`#tour/the-reader-shows-its-papers`); the beat before it, `the-wrong-way-out`, carries the question.

## The act

How the 100 people sign in, in people. The rows add to the last column on every step.

| Step | Label | By finger, protected | By finger, protection off | By typing a PIN | People in the office |
|---|---|---|---|---|---|
| 2 | Nobody has a reader | 0 | 0 | 100 | 100 |
| 3 | Forty bring their own reader | 0 | 40 | 60 | 100 |
| 4 | The mouse shows its papers | 100 | 0 | 0 | 100 |
| 5 | Ten people change desks | 90 | 0 | 10 | 100 |
| 6 | A small nuisance undoes it | 90 | 10 | 0 | 100 |

Under the map the reader sets "Desks with the mouse" (4 choices) and "People at another desk" (4 choices) and "What they do there" (3 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The mouse is on Dell's support pages as Dell Pro 5 Wired Fingerprint ESS Mouse MS526C. ESS stands for Enhanced Sign-in Security. [Dell Pro 5 Wired Fingerprint ESS Mouse MS526C, support page](https://www.dell.com/Support/MS526C), read 2026-12-30.
- Windows removes a fingerprint in Settings, under Accounts and the sign-in options, with a button named Remove. [Dell article 000126053, enroll or remove your fingerprint using Windows Hello](https://www.dell.com/support/kbdoc/en-ed/000126053/how-to-download-and-install-the-fingerprint-reader-driver-for-your-computer-and-then-enroll-or-remove-your-fingerprint-using-windows-hello), read 2026-12-31.

**Read elsewhere**

- $45, up to 6,000 dpi, black, and the same shape for either hand. "Back in February, Microsoft added support" for readers on a cable. [Thurrott, Dell sells a Windows Hello ESS-compatible mouse](https://www.thurrott.com/windows/windows-11/337041/dell-sells-a-windows-hello-ess-compatible-mouse), read 2026-12-30.
- Three buttons and a cable of 1.8 m. This shop asks $46.99. [CDW, Dell Pro 5 MS526C mouse](https://www.cdw.com/product/dell-pro-5-ms526c-mouse-fingerprint-ess-usb-2.0-black/9123104), read 2026-12-30.
- The strict sign-in works only with readers that compare the finger themselves, and with a "Microsoft-issued certificate burned into the device during manufacturing". The reader and Windows talk in a protected session. Other readers aren't even shown to Windows. [Microsoft, Windows Hello Enhanced Sign-in Security](https://learn.microsoft.com/en-my/windows-hardware/design/device-experiences/windows-hello-enhanced-sign-in-security), read 2026-12-30.
- Switching the protection on removes fingerprints and passkeys that were made without it. It's a setting for the whole PC, and the lowest level counts for everybody who uses it. [Microsoft, Windows Hello Enhanced Sign-in Security](https://learn.microsoft.com/en-my/windows-hardware/design/device-experiences/windows-hello-enhanced-sign-in-security), read 2026-12-30.
- With the protection on, a reader or camera from another maker may not work. Switching it off removes the fingerprints and passkeys that were made with it. [Microsoft, Using third-party fingerprint readers and cameras with Windows Hello](https://support.microsoft.com/en-au/windows/security/using-third-party-fingerprint-readers-cameras-with-windows-hello), read 2026-12-30.
- Fingerprint data stored in an external reader "is device specific, doesn't roam, never leaves the module". The PIN is always there as the way back and can't be taken away. [Microsoft, Common questions about Windows Hello for Business](https://learn.microsoft.com/en-us/windows/security/identity-protection/hello-for-business/faq), read 2026-12-30.
- An update for Windows 11 versions 24H2 and 25H2 brings the support for readers on a cable. [Petri, on the Windows update KB5101684](https://petri.com/?p=778757), read 2026-12-30.
- What Windows Hello sets up for signing in is "bound to the device". The private key "is stored locally" and "can't be exported". [Microsoft, How Windows Hello for Business works](https://learn.microsoft.com/en-us/windows/security/identity-protection/hello-for-business/how-it-works), read 2026-12-31.
- An administrator can set the protection for a company's PCs with a policy named Enable ESS with Supported Peripherals. Set to 1, readers without the certificate are blocked. [Microsoft, PassportForWork policies](https://learn.microsoft.com/nl-nl/windows/client-management/mdm/passportforwork-csp), read 2026-12-31.
- A simple security key from Yubico is $29. It works with Windows and is plugged in wherever it is needed. [Yubico, Security Key NFC](https://www.yubico.com/mu/product/security-key-series/security-key-nfc-by-yubico-black), read 2026-12-31.

**Worked out from those**

- If the key stays in the PC on which it was made, a finger has to be set up at every PC where it is to be used, whatever the mouse remembers.
- 100 mice at $45 are $4,500.

**Chosen for this example**

- The 100 people, the 40 with a reader of their own, the 10 who change desks, and the two customers, with forty sign-ins a day at four seconds for a PIN and one for a finger.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The tour asks why this reader is let in, because the question has to come right before the signature step. The spec's question, whose finger opens a borrowed mouse, is answered in the step after it.
- Settled: Microsoft says that fingerprints stored in an external reader never leave it and don't roam. The spec had only inferred that.
- Added: switching the protection off also deletes the fingers and passkeys that were made with it. That makes the last step worse than the spec has it.
- Settled by inference: a mouse that knows a finger doesn't open a second PC by itself. Microsoft says that the key is bound to the PC on which it was made. It doesn't discuss a mouse that moves.
- Open: how many fingers the mouse holds, how to empty it before it is passed on, and how often it is wrong. The product's own guide couldn't be opened.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the people add to 100 on every step
- the counts of each step
- only yes or no ever goes over the cable
- a reader without papers never signs anyone in while the protection is on
- a mouse opens for the finger that was set up and no other
- the protection is off for everybody at that pc
- the office always has 100 desks

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
