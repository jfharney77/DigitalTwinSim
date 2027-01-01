# DellBIOSUpdateBitLocker

A twin of BIOS update and BitLocker. Its one idea: **A firmware update that looks to the lock on the disk like a break-in: delivered one way the lock is paused first, and delivered another way the PC stops and asks for 48 digits.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellBIOSUpdateBitLocker.md`](../product_specs/DellBIOSUpdateBitLocker.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellBIOSUpdateBitLocker        # backend :8414, frontend :5587
```

Trace endpoint: `GET /api/two-postmen` (7 steps, the last 5 of them the act, `two-postmen`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nobody-told-the-lock` (`#tour/nobody-told-the-lock`); the beat before it, `a-tap-on-the-shoulder`, carries the question.

## The act

The 200 laptops, in laptops. The rows add to the last column on every step.

| Step | Label | Working as before | Asking for the number | Working again, and empty | All laptops |
|---|---|---|---|---|---|
| 2 | The evening before | 200 | 0 | 0 | 200 |
| 3 | Dell's tool tells the lock first | 200 | 0 | 0 | 200 |
| 4 | The same file, and nobody told the lock | 0 | 200 | 0 | 200 |
| 5 | 185 numbers are found | 185 | 15 | 0 | 200 |
| 6 | Fifteen begin again, empty | 185 | 0 | 15 | 200 |

Under the map the reader sets "Who brings it" (3 choices) and "Numbers that were kept" (4 choices) and "When you look" (3 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- BIOS 1.2.0 for the Dell 14 Plus (DB14255), its 2-in-1 (DB04255) and the 16 Plus (DB16255) could end at the recovery screen when it came through Windows Update. "Updating the BIOS changes security settings, which can make BitLocker ask for a recovery key", and Windows Update doesn't pause BitLocker by itself. [Dell article 000358493, BIOS 1.2.0 and the BitLocker recovery screen, changed 23 May 2026](https://www.dell.com/support/kbdoc/en-in/000358493/), read 2027-01-01.
- Through Dell SupportAssist, or downloaded from Dell.com, it doesn't happen. [Dell article 000358493, BIOS 1.2.0 and the BitLocker recovery screen, changed 23 May 2026](https://www.dell.com/support/kbdoc/en-in/000358493/), read 2027-01-01.
- Dell took this update out of Windows Update. The article expected it back around November 2025, was changed in May 2026 and still says that it is unavailable there. [Dell article 000358493, BIOS 1.2.0 and the BitLocker recovery screen, changed 23 May 2026](https://www.dell.com/support/kbdoc/en-in/000358493/), read 2027-01-01.
- The recovery key is "a 48-digit number". It can be in a Microsoft account, a work or school account, on a printout or on a USB stick. The first eight digits of its ID show which key belongs to the laptop. [Dell article 000358493, BIOS 1.2.0 and the BitLocker recovery screen, changed 23 May 2026](https://www.dell.com/support/kbdoc/en-in/000358493/), read 2027-01-01.
- "Dell tools like Dell Command Update and Dell Update contain integrated logic that automatically suspends BitLocker". In the same article, about laptops with a graphics card of their own: Windows Update has no such logic. [Dell article 000216539, BIOS update through Windows Update, changed 18 May 2026](https://www.dell.com/support/kbdoc/en-in/000216539/bios-update-through-windows-update-fails-on-computers-with-a-discrete-graphics-processing-unit-gpu), read 2027-01-01.
- "Most computers enable BitLocker during the Windows Out of Box Experience", the questions that a new laptop asks on its first day. [Dell article 000216539, BIOS update through Windows Update, changed 18 May 2026](https://www.dell.com/support/kbdoc/en-in/000216539/bios-update-through-windows-update-fails-on-computers-with-a-discrete-graphics-processing-unit-gpu), read 2027-01-01.
- If BitLocker isn't suspended before a BIOS update, "the computer asks for this recovery key on each reboot." Dell's steps: suspend protection, update, resume protection. [Dell article 000134415, updating the BIOS with BitLocker enabled](https://www.dell.com/support/kbdoc/000134415), read 2027-01-01.
- "If the recovery key is unknown, this can result in data loss or an unnecessary operating system reinstall." [Dell article 000134415, updating the BIOS with BitLocker enabled](https://www.dell.com/support/kbdoc/000134415), read 2027-01-01.
- Suspending is "a temporary state - it does not decrypt the drive." Meanwhile the drive opens without the chip having to agree. [Dell article 000125409, BitLocker with TPM in Windows](https://www.dell.com/support/kbdoc/en-in/000125409/how-to-enable-or-disable-bitlocker-with-tpm-in-windows?lang=en), read 2027-01-01.
- After an update by Dell Command Update the lock stays suspended until the laptop has been restarted, an administrator reports. [Dell community, BitLocker suspended by Dell Command BIOS update](https://www.dell.com/community/en/conversations/latitude/bitlocker-suspended-by-dell-command-bios-update/647f9cbcf4ccf8a8de0e7548), read 2027-01-01.
- In 2021 the owner of an XPS 13 9360 found no key anywhere after such an update. Resetting the BIOS and the repair tools didn't help. [Dell community, XPS 13 9360 asks for BitLocker after update](https://www.dell.com/community/XPS/XPS-13-9360-Asks-for-BitLocker-after-Update/td-p/8017862/page/10), read 2026-12-30.

**Worked out from those**

- 185 calls of ten minutes are almost 31 hours. 200 keys of 48 digits are 9,600 digits.

**Chosen for this example**

- 200 laptops of one model, ten minutes for a call, and 15 laptops whose key nobody has. All 200 stopping at once is the worst case. Dell doesn't say how many laptops really stopped.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec had inferred that Dell's own tools suspend the lock. It is now read: Dell says so of Dell Command Update and Dell Update.
- The spec asks whether the update is still held back at Windows Update. By the article, as read on 2027-01-01, it is unavailable there. So the twin tells of a morning that could happen, and the facts give the state of things.
- Step 4 has more than the number in it: typing the key once isn't enough, because the laptop asks again at every start until the lock has been suspended and resumed.
- The price of the tap on the shoulder was added: until the restart the disk opens without the chip having to agree.
- The watchman's photograph is told in the words and isn't a block. The chip's reading on the map says what it does.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- all laptops are the total on every step
- the five states
- both messengers bring the same file
- no laptop works as before without its number
- without a lock both messengers are equal
- the telephone arithmetic

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
