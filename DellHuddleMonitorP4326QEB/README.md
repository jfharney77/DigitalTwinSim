# DellHuddleMonitorP4326QEB

A twin of Dell Pro P 43 Huddle Monitor (P4326QEB). Its one idea: **A meeting-room monitor with camera, microphones and speakers built in: the picture of the far end of the table can be made larger, and the microphones still reach only the three metres Dell tested.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellHuddleMonitorP4326QEB.md`](../product_specs/DellHuddleMonitorP4326QEB.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellHuddleMonitorP4326QEB        # backend :8349, frontend :5522
```

Trace endpoint: `GET /api/meet` (8 steps, the last 6 of them the act, `meet`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `larger-is-not-louder` (`#tour/larger-is-not-louder`); the beat before it, `three-at-the-back`, carries the question.

## The act

What the far end gets of the eight, in people. The rows add to the last column on every step.

| Step | Label | In the picture, within 3 m of a microphone | In the picture, farther from any microphone | Not in the picture, or not here yet | People invited |
|---|---|---|---|---|---|
| 2 | Two are early | 2 | 0 | 6 | 8 |
| 3 | Three more, all within three metres | 5 | 0 | 3 | 8 |
| 4 | The last three take the far end | 5 | 3 | 0 | 8 |
| 5 | The picture gets larger | 5 | 3 | 0 | 8 |
| 6 | The chairs move forward | 8 | 0 | 0 | 8 |
| 7 | Now nobody may zoom | 6 | 0 | 2 | 8 |

Under the map the reader sets "Seats" (3 choices) and "Picture enlarged" (4 choices) and "Microphone" (2 choices). The page looks up one of 24 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- 42.5 inches, 4K, $1,149.99. Two loudspeakers of 8 W each. One USB-C cable carries picture, sound, network and up to 100 W for the laptop. [Dell Pro P 43 4K Huddle Conferencing Monitor, P4326QEB](https://www.dell.com/en-us/shop/a/apd/210-BWXM), read 2026-12-30.
- The camera has 8 megapixels, sees 120 degrees from corner to corner and zooms 4 times. [Dell Pro P 43 4K Huddle Conferencing Monitor, P4326QEB](https://www.dell.com/en-us/shop/a/apd/210-BWXM), read 2026-12-30.
- Four microphones. Beside "microphone technology" the page says "3 meter (tested)", and doesn't say what the test was. [Dell Pro P 43 4K Huddle Conferencing Monitor, P4326QEB](https://www.dell.com/en-us/shop/a/apd/210-BWXM), read 2026-12-30.

**Read elsewhere**

- The program that frames the group finds up to 10 people, "up to 3 m range". It keeps the group in the centre of the picture. [Dell P4326QEB User's Guide, August 2026, at Iceshop](https://cdn.iceshop.nl/objects/mmo_150299127_1787308309_9419_67906.pdf), read 2026-12-30.
- "The most optimum distance between the user and the microphone is 1.5 m." That is the guide's advice when a voice sounds soft. It also suggests raising the microphone's volume on the computer. [Dell P4326QEB User's Guide, August 2026, at Iceshop](https://cdn.iceshop.nl/objects/mmo_150299127_1787308309_9419_67906.pdf), read 2026-12-30.
- The microphones need a USB cable to the computer. Over HDMI alone there is picture and sound, and no microphone. The camera has a shutter that is moved by hand. [Dell P4326QEB User's Guide, August 2026, at Iceshop](https://cdn.iceshop.nl/objects/mmo_150299127_1787308309_9419_67906.pdf), read 2026-12-30.
- The four microphones sit beside the camera, at its base. [B&H, a shop, on the P4326QEB](https://www.bhphotovideo.com/c/product/2000204-REG/dell_p4326qeb_pro_p_43_4k.html), read 2026-12-30.
- A voice in a room gets weaker by 4.5 to 5 dB each time the distance doubles, until the noise of the room covers it. Turning up the microphone also makes it "more sensitive to extraneous noises". [Biamp, a maker of meeting-room sound systems, on microphone placement](https://support.biamp.com/General/Audio/Microphone_placement_-_acoustic_concepts), read 2026-12-31.
- In Microsoft Teams you pick the microphone from a list: "Select the connected mic you want to use". That can be the monitor's or another one on the table. [Microsoft, Manage audio settings in Microsoft Teams meetings](https://support.microsoft.com/en-us/office/manage-audio-settings-in-a-teams-meeting-6ea36f9a-827b-47d6-b22e-ec94d5f0f5e4), read 2026-12-31.

**Worked out from those**

- 120 degrees from corner to corner are about 113 from side to side in a 16:9 picture. Enlarging it 2 times leaves about 74 degrees.
- A chair counts as heard well if its straight line to the screen is at most 3 m. It is in the picture if its angle lies within the width that the zoom leaves.

**Chosen for this example**

- The meeting uses one microphone at a time.
- The room, its eleven chairs, the eight people and where they sit, and the framing program enlarging 2 times. The two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Dell's guide gives the framing program the same 3 m as the microphones. So on the map it finds the five people in front and enlarges the picture around them. The three at the back get larger too, because they sit nearer the middle of the picture.
- Enlarging makes everybody larger alike. The spec's "as large as the others" was dropped, since the three at the back stay smaller than the ones in front.
- The spec moved the chairs closer and lost one person beside the screen. Worked out from the angles, all eight fit within 3 m and within the picture, if two of them sit right in front of the screen. The price is now the next step: as soon as somebody zooms in, those two are gone from the picture.
- The microphones sit beside the camera and not under the screen, by a shop's description.
- How a voice beyond 3 m comes across is still open. The page says that Dell promises nothing there, and doesn't call it faint as a fact.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- eight people are accounted for on every step
- framing changes neither who is seen nor who is heard
- zooming never makes anybody heard
- nobody beyond three metres counts as heard well
- only moving chairs brings all eight into range
- the width of the picture
- a microphone on the table is the other way out

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
