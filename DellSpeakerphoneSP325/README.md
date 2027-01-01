# DellSpeakerphoneSP325

A twin of Dell Pro 3 Wired Speakerphone SP325. Its one idea: **A speakerphone that never runs empty because it hangs on a laptop by 75 cm of cable: where the laptop's owner sits decides who at the table is heard.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSpeakerphoneSP325.md`](../product_specs/DellSpeakerphoneSP325.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSpeakerphoneSP325        # backend :8369, frontend :5542
```

Trace endpoint: `GET /api/leash` (7 steps, the last 5 of them the act, `leash`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `change-seats` (`#tour/change-seats`); the beat before it, `two-who-mumble`, carries the question.

## The act

Who the far side can hear, in seats. The rows add to the last column on every step.

| Step | Label | Within 1.5 m | Up to 2.5 m | Out of reach | Seats at the table |
|---|---|---|---|---|---|
| 2 | The laptop sits at the end | 6 | 2 | 2 | 10 |
| 3 | Two people change seats | 6 | 4 | 0 | 10 |
| 4 | The wireless one doesn't care | 6 | 4 | 0 | 10 |
| 5 | Nobody charged it | 0 | 0 | 10 | 10 |
| 6 | The cable again, any day of the week | 6 | 4 | 0 | 10 |

Under the map the reader sets "Seats on each side" (6 choices) and "The laptop is" (3 choices) and "The speakerphone" (3 choices). The page looks up one of 54 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Dell's UK shop lists it as "Dell Pro 3 Wired Speakerphone", with a wired USB-C link, a cable of 750 mm and nothing about a battery. Read in a copy from 2026-11-02. [Dell UK shop, Dell Pro 3 Wired Speakerphone SP325](https://www.dell.com/en-uk/shop/dell-pro-wired-speakerphone-sp325/apd/520-bbmp/audio), read 2026-12-30.
- Dell's shop in Singapore still offered it on 2026-12-21, and no page says that it is being withdrawn. The US shop's old address for it now leads to other devices. [Dell Singapore shop, Dell Pro 3 Wired Speakerphone SP325](https://www.dell.com/en-sg/shop/dell-pro-wired-speakerphone-sp325/apd/520-bbmm/audio), read 2026-12-30.

**Read elsewhere**

- Dell's data sheet: a cable of 75 cm with a USB-C plug, and an adapter for USB-A in the box. No battery and no Bluetooth. [Dell Pro Wired Speakerphone SP325, data sheet, copy at Bechtle](https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/261a53e948c148bcafc549c2b42b9edc/speakerphone-dell-pro-filaire-sp325-fiche-technique-1), read 2026-12-30.
- Four microphones that listen in all directions, "up to 2.5m". [Dell Pro Wired Speakerphone SP325, data sheet, copy at Bechtle](https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/261a53e948c148bcafc549c2b42b9edc/speakerphone-dell-pro-filaire-sp325-fiche-technique-1), read 2026-12-30.
- 125 mm across, 39 mm deep, about 295 g, protected against dust and splashes (IP64). One 60 mm loudspeaker. Certified for Microsoft Teams and Zoom. Three years of warranty. [Dell Pro Wired Speakerphone SP325, data sheet, copy at Bechtle](https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/261a53e948c148bcafc549c2b42b9edc/speakerphone-dell-pro-filaire-sp325-fiche-technique-1), read 2026-12-30.
- A US dealer asks $157.99. The page gives no date. [CDW, Dell Pro SP325 speakerphone](https://www.cdw.com/product/dell-pro-sp325-speakerphone-usb-c/8457235), read 2026-12-30.

**Worked out from those**

- The laptop lies 30 cm from the table's edge and the speakerphone on the middle line, 30 cm further in. Of the cable's 75 cm that leaves just under 69 along the table.
- From the first seat, 0.5 m from the end, the speakerphone gets to 1.19 m. The last seats are at 4.1 m, and their heads are 3.0 m away from it. From the middle seat the furthest head is 1.97 m away.

**Chosen for this example**

- A table of 4.6 by 1.2 m with five seats on each long side, heads 20 cm behind the edge, and an inner circle of 1.5 m in which voices still come over well. In a room that echoes that circle is much smaller. The twin of the wireless model, the SL525, works it out.
- That nobody had charged the wireless model, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The signature beat is the step in which the two change seats and not the last one, because the answer to the tour's question has to be the signature step. The last step says that it is so every day.
- Moving the laptop by a single chair already brings everyone within 2.5 m. The spec doesn't mention it, and the twin says so beside the middle seat.
- The shop price in Canada is left out. That page now shows other devices, and so does the US one. The twin gives a US dealer's price.
- Whether a longer USB cable works, and whether Dell supports it, is still open. No page says anything about it.
- The table's length is drawn to scale. Its depth, the laptop and the speakerphone are not.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- ten seats on every step
- the speakerphone is never further from the laptop than its cable
- the end seat loses two and the middle seat nobody
- a battery means nothing to the wired one
- at a small table any seat will do and at a very long one none
- the chairs are drawn where they stand

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
