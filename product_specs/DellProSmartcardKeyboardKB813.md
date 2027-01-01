# Dell Pro 3 Smartcard Keyboard (KB813): locks the PC when its owner takes the badge along, once somebody has told Windows to

- **Twin:** [`DellProSmartcardKeyboardKB813/`](../DellProSmartcardKeyboardKB813/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellSafeID` keeps a fingerprint on a chip that never lets it out. The spec [`DellOptimizer`](DellOptimizer.md) watches with a camera whether someone is still there. This one asks nothing and watches nothing. It has a slot, and what is in the slot is needed elsewhere.

## The idea

Everybody knows that a PC should be locked when one goes for coffee, and many forget it. One can remind people or watch them. This keyboard uses something better: their own badge. It goes into a slot in the keyboard, and with a PIN it opens the PC. But the same badge also opens the door to the corridor and the turnstile at the canteen. So nobody leaves without it, and when it is pulled out, the PC locks. No one has to think of it. That is the plan. There is a catch in it that cannot be seen on the keyboard. What happens when the card is pulled is decided by Windows, and in Windows the setting is "do nothing" until someone changes it.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A wired keyboard with a slot for smart cards after ISO 7816-3. 615 g, with a palm rest 710 g, cable of 1.8 m, one year of warranty | read from Dell, summarised ([data sheet](https://i.dell.com/sites/csdocuments/Merchandizing_Docs/ja/jp/dell_smartcard_keyboard_kb813_data_sheet.pdf)), in a copy from 2026-12-28 |
| Works with Windows 7 to 11 and with Linux | read in the same sheet |
| Still sold: 33.72 Singapore dollars with tax | read from Dell, summarised ([shop in Singapore](https://www.dell.com/en-sg/shop/keyboards/ar/8545)), in a copy from 2026-12-26 |
| When the card is pulled, Windows can do nothing, lock, or sign the user off. On a client PC the default is to do nothing | read from Microsoft, summarised ([article on card removal](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/security-policy-settings/interactive-logon-smart-card-removal-behavior)). It is from the archive for Windows 10 |
| A Windows service has to be running as well, or the setting has no effect | read in the same article |
| Microsoft advises locking for offices and signing off for shared PCs | read in the same article |
| That the badge also opens doors | depends on the company. Many badges hold both, from memory |
| The minutes of the day | illustrative |

**Added up:** A working day of 480 minutes, of which 390 at the desk and 90 away. With good intentions alone, 60 of the 90 are open to anybody, two thirds. With the badge it is none. On the day without a badge 60 minutes are lost: 330 at the desk and 150 with a locked PC make 480.

## The picture

Dell's address is `https://i.dell.com/assetlink/img/en/dlkb813-bkb-shot02-kb-dl16gi9-large.png?hei=630&wid=1200`. The address comes from Dell's page for India; the picture was not looked at. Pair it with the keyboard in the drawing. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A desk is seen from above. In the middle lies the keyboard, and **in its slot sticks a badge with a face on it.** Behind it is the screen, and beside the screen, drawn small, a switch inside Windows with three positions: nothing, lock, sign off. **It stands on "nothing", and a thin line leads from the slot through this switch to the screen.** On the left a path leads away from the desk, to a door, a turnstile and a printer. **At each of the three is the same slot as in the keyboard.** At the edge runs a strip for the day, 480 minutes long, in three colours. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `badge`. **Ledger:** a working day of 480 minutes: at the desk, away with the PC locked, away with the PC open. The total is 480 on every step.

| Step | What happens | Desk / locked / open | The badge is |
|---|---|---|---|
| 1 | A password, and the request to think of locking | 390 / 30 / 60 | in the pocket |
| 2 | The new keyboard is there. Nobody has changed the setting in Windows | 390 / 30 / 60 | taken along each time |
| 3 | The setting is "lock" | 390 / 90 / 0 | taken along each time |
| 4 | A colleague holds the door open, and the badge stays in the slot for ten minutes | 390 / 80 / 10 | once left behind |
| 5 | The badge lies at home. Reception makes out a spare | 330 / 150 / 0 | at home for an hour |

Step 3 makes the claim, and step 2 is the one that surprises: the same keyboard, the same badge, and not one minute gained. Steps 4 and 5 are the cost. The protection is only as good as the reason to take the badge along, and whoever forgets it stands before their own PC like a stranger.

## Components, builds and tour

- **Categories:** keyboard, slot, badge, PIN, Windows setting, service, door, printer, spare badge.
- **Builds:** An office where the badge opens every door. An office with open doors, where the badge stays in the slot all day. A counter with a shared PC, where pulling the card signs the user off.
- **Signature step:** `the-door-does-the-reminding`
- **Question:** The keyboards have been handed out, and people take their badges along. Why are the PCs still open? A: the slot is too slow. B: Windows does nothing when the card is pulled, until the setting is changed. C: the badge must stay in the slot for a minute. Answer: B.

## Tests that only this twin has

- The three figures add to 480 on every step.
- With the setting on "nothing", pulling the badge never changes the ledger.
- With the setting on "lock", the PC is open without its owner only while the badge is in the slot.
- Without a badge nobody gets in, not even the owner.

## Open questions

- What is the default in Windows 11? The article read is from the archive for Windows 10. If it has changed, step 2 changes with it.
- Does the slot also read the cards without contacts that open many doors? The data sheet names only the kind with contacts. A badge must then hold both, and not every company has such badges.
- The product was brought out in the time of Windows 7 and is still sold under a new name. Has anything inside changed since then?
