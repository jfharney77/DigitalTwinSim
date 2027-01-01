# DellUSBPowerShare

A twin of USB PowerShare. Its one idea: **A laptop that charges your phone from its own battery while it sleeps and stops at a line you set; shut down and without its charger, it gives the phone nothing.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellUSBPowerShare.md`](../product_specs/DellUSBPowerShare.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellUSBPowerShare        # backend :8421, frontend :5594
```

Trace endpoint: `GET /api/jug` (7 steps, the last 5 of them the act, `jug`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `enough-is-left-for-me` (`#tour/enough-is-left-for-me`); the beat before it, `one-phone`, carries the question.

## The act

The battery's charge this morning, in Wh. The rows add to the last column on every step.

| Step | Label | Left in the laptop | In the phones | Lost as warmth | Full battery |
|---|---|---|---|---|---|
| 2 | Out of the door | 54 | 0 | 0 | 54 |
| 3 | The first phone is full | 36 | 15 | 3 | 54 |
| 4 | The line is reached | 27 | 22.5 | 4.5 | 54 |
| 5 | The same morning, with the line at a quarter | 13.5 | 33.75 | 6.75 | 54 |
| 6 | The same morning, but shut down | 54 | 0 | 0 | 54 |

Under the map the reader sets "The laptop is" (4 choices) and "Stop when this much is left" (3 choices) and "Empty phones" (3 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Only USB ports with a lightning bolt or a battery printed beside them can do it. [Dell article 000156341, What is the USB PowerShare feature on Dell laptops](https://www.dell.com/support/kbdoc/en-us/000156341/what-is-powershare), read 2027-01-01.
- In the BIOS you choose how much of the battery may be shared. Set to 25%, a device can charge until the laptop's battery is down to 25%. [Dell article 000156341, What is the USB PowerShare feature on Dell laptops](https://www.dell.com/support/kbdoc/en-us/000156341/what-is-powershare), read 2027-01-01.
- "The laptop may allow the battery to discharge down to 50% before the PowerShare feature is disabled." The article doesn't say which models do that. [Dell article 000156341, What is the USB PowerShare feature on Dell laptops](https://www.dell.com/support/kbdoc/en-us/000156341/what-is-powershare), read 2027-01-01.
- Asleep, the socket gives power on battery and on the charger. In hibernation and powered down, on the charger only. [Dell article 000156341, What is the USB PowerShare feature on Dell laptops](https://www.dell.com/support/kbdoc/en-us/000156341/what-is-powershare), read 2027-01-01.
- On many newer laptops the option is off until somebody turns it on. [Dell article 000156341, What is the USB PowerShare feature on Dell laptops](https://www.dell.com/support/kbdoc/en-us/000156341/what-is-powershare), read 2027-01-01.
- An owner of a Precision 7560 found USB-C devices charging with the laptop powered off. The accepted answer: with the charger plugged in, that is by design. [Dell Community, Precision 7560 USB charging devices if powered off](https://www.dell.com/community/en/conversations/precision-mobile-workstations/precision-7560-usb-charging-devices-if-powered-off/647fa41ff4ccf8a8dea3851c), read 2027-01-01.

**Read elsewhere**

- One Dell service manual describes it as charging phones from the battery while the system is asleep, and says that it is disabled by default. [Dell P139G service manual, page 101, on ManualsLib](https://www.manualslib.com/manual/3203247/Dell-P139g.html?page=101), read 2027-01-01.

**Worked out from those**

- 15 Wh in a phone takes 18 Wh out of the laptop, a third of 54. With the line at half, 27 Wh may go, which is one phone and a half. With the line at a quarter, 40.5 may go: two and a quarter.

**Chosen for this example**

- A laptop with a 54 Wh battery, phones that hold 15 Wh each and start empty, and one sixth of what leaves the laptop lost as warmth.
- Left out: what the sleeping laptop uses for itself. In real life it goes on draining a little, also below the line. Dell's article gives no watts, so this page says how much and not how long.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The question before the signature beat asks how much the second phone gets, because that is what the beat answers. The spec's question, which state to leave the laptop in, is told by the first beats.
- No hours are shown. Dell's article gives no watts for the socket, so a time would be invented.
- The spec asked about USB-C. The article doesn't mention it. An owner's thread shows a Precision 7560 whose USB-C sockets did it with the charger plugged in, and the page says to look for the sign.
- Whether the line can be moved on models that stop at 50% is still not clear from the article.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the morning charge is the total on every step
- a phone never takes the battery below the line
- one phone costs a third and the line gives the rest
- off or hibernating on battery nothing leaves the laptop
- the socket without the sign never gives anything
- two full phones need sleep and the line at a quarter

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
