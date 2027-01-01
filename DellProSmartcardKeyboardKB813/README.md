# DellProSmartcardKeyboardKB813

A twin of Dell Pro 3 Smartcard Keyboard KB813. Its one idea: **A keyboard with a slot for the badge that also opens the canteen door: whoever leaves takes it along, and the PC locks, once somebody has told Windows to do that.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellProSmartcardKeyboardKB813.md`](../product_specs/DellProSmartcardKeyboardKB813.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellProSmartcardKeyboardKB813        # backend :8333, frontend :5506
```

Trace endpoint: `GET /api/badge` (7 steps, the last 5 of them the act, `badge`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-door-does-the-reminding` (`#tour/the-door-does-the-reminding`); the beat before it, `good-intentions`, carries the question.

## The act

One working day at this PC, in min. The rows add to the last column on every step.

| Step | Label | Owner at the desk | PC locked | Owner away, PC open | 8:00 to 16:00 |
|---|---|---|---|---|---|
| 2 | Good intentions | 390 | 30 | 60 | 480 |
| 3 | New keyboard, same day | 390 | 30 | 60 | 480 |
| 4 | The setting is changed to lock | 390 | 90 | 0 | 480 |
| 5 | A colleague holds the door | 390 | 80 | 10 | 480 |
| 6 | The badge is at home | 330 | 150 | 0 | 480 |

Under the map the reader sets "When the card is pulled, Windows will" (3 choices) and "Doors that ask for the badge" (3 choices) and "The owner locks the PC by hand" (3 choices). The page looks up one of 27 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- A wired USB keyboard with a card reader after ISO/IEC 7816-3, the kind with metal contacts. 615 g, a cable of 1.8 m, one year of warranty. [Dell Smartcard Keyboard KB813, data sheet](https://i.dell.com/sites/csdocuments/Merchandizing_Docs/ja/jp/dell_smartcard_keyboard_kb813_data_sheet.pdf), read 2026-12-30.
- Works with Windows 7, 8.1, 10 and 11, and with Ubuntu and Red Hat Linux. [Dell Smartcard Keyboard KB813, data sheet](https://i.dell.com/sites/csdocuments/Merchandizing_Docs/ja/jp/dell_smartcard_keyboard_kb813_data_sheet.pdf), read 2026-12-30.
- Still sold: 33.72 Singapore dollars, tax included. Dell's shop in the United States no longer shows a page for it. [Dell's shop in Singapore, keyboards](https://www.dell.com/en-sg/shop/keyboards/ar/8545), read 2026-12-30.

**Read elsewhere**

- When the card is pulled, Windows can do nothing, lock the PC or sign the user off. On a client PC the default is "No Action". The page names Windows 10 and 11 and is kept in Microsoft's archive. [Microsoft, Interactive logon: Smart card removal behavior](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/security-policy-settings/interactive-logon-smart-card-removal-behavior), read 2026-12-30.
- The setting works only while a Windows service named Smart Card Removal Policy is running. Microsoft advises the lock setting, and signing off for shared machines. [Microsoft, Interactive logon: Smart card removal behavior](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/security-policy-settings/interactive-logon-smart-card-removal-behavior), read 2026-12-30.
- The service watches the card that was used to sign in. This page covers Windows 11. [Microsoft, Smart Card Removal Policy Service](https://learn.microsoft.com/sv-se/windows/security/identity-protection/smart-cards/smart-card-removal-policy-service), read 2026-12-30.
- The rule book for computers of the US military asks for this setting on Windows 11 too, and treats a PC where nobody has set it as a fault. [STIG Viewer, Windows 11 rule V-253448](https://www.stigviewer.com/stigs/microsoft_windows_11/2026-05-19/finding/V-253448), read 2026-12-30.

**Worked out from those**

- Five outings add to 90 of the 480 minutes, which leaves 390 at the desk. Locking by hand before lunch covers 30 of the 90.

**Chosen for this example**

- The day itself: 8:00 to 16:00, the five outings, the hour of waiting for a spare, and an owner who remembers to lock the PC only at lunch. No screen timer is set in this story.
- That the badge also opens doors, the canteen and the printer. It depends on the company, and on a badge that holds both kinds of chip.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether the default holds for Windows 11. Microsoft's archived page now names Windows 11 beside 10, and a rule book for Windows 11 still asks administrators to set it, so the twin keeps "do nothing" as the starting point.
- The data sheet names only cards with contacts. Many doors read a card without touching it, so the twin says that a badge has to hold both.
- The spec has a password on the first step. The twin adds why that matters: the Windows service watches the card that was used to sign in, so a PC opened with a password would not be locked by a card.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step is the same 480 minutes
- the five days of the story
- with nothing set pulling the badge never matters
- with a setting the pc is open only while the badge is in the slot
- an outing locked by hand is locked under any setting
- without a badge the owner is shut out too
- the strip on the map shows the same day as the ledger

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
