# Dell Pro 3 Wired Speakerphone (SP325): is never empty, and seats whoever has the laptop in the middle of the table

- **Twin:** [`DellSpeakerphoneSP325/`](../DellSpeakerphoneSP325/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPro5WirelessSpeakerphone` shows that a room's echo shortens the reach. The spec for [`DellSoundbarSB725`](DellSoundbarSB725.md) is about a device under a screen. This one is about a cable of 75 centimetres and what it does to a seating plan.

## The idea

A speakerphone belongs in the middle of the table. The one without a cable can lie there, wherever the laptop is, until it is empty. This one has a cable, takes its power from it, and so is never empty. But the cable is 75 centimetres long and hangs on a laptop, and the laptop stands before a person. If this person sits at the end of a long table, because they came late or like to be near the door, then the speakerphone is at the end as well. It hears as far as 2.5 metres. Those at the other end are further away than that. Nobody notices in the room. Only the far side hears that two people always mumble. It can be put right without buying anything. One has to ask the person with the laptop to change seats.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A cable of 75 cm with USB-C, and an adapter for USB-A. No Bluetooth and no battery | read in Dell's data sheet at a dealer, summarised ([sheet](https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/261a53e948c148bcafc549c2b42b9edc/speakerphone-dell-pro-filaire-sp325-fiche-technique-1)) |
| Four microphones for all directions, up to 2.5 m | read in the same sheet |
| 125 mm across, 39 mm high, about 295 g, protected against dust and splashes (IP64), three years of warranty | read in the same sheet |
| Dell's Canadian shop now calls it "Dell Pro 3 Wired Speakerphone" and asks 139.99 Canadian dollars | read from Dell, summarised ([shop page](https://www.dell.com/en-ca/shop/dell-pro-wired-speakerphone-sp325/apd/520-bbmt/audio)) |
| In an ordinary room a voice is mostly echo long before 2.5 m | worked out in the twin of the wireless one. It should hold here too |
| A table of 4.6 by 1.2 m, five seats on each long side, heads 20 cm behind the edge | illustrative |
| The laptop stands 30 cm from the edge | illustrative |

**Added up:** From there to the middle line are 30 cm across, so the 75 of the cable reach just under 69 along the table. If the laptop is at the first seat, 0.5 m from the end, the speakerphone lies at 1.2 m. To the last seats, at 4.1 m, it is 2.9 m along and 0.8 across, which makes 3.0. That is too far. From the middle, at 2.3 m, the furthest are 1.97 m away.

## The picture

No address of a picture was seen. Use a drawing of the table from above. Do not copy anything.

## The map

A long table is seen from above, with five chairs on each side. **Before one of them stands a laptop, and from it runs a short cable with a round disc at its end.** **Round the disc a circle of 2.5 metres is drawn, and inside it a smaller one of 1.5.** The chairs are coloured by the circle they stand in. **When the laptop is moved to another chair, disc and circles move with it, as if on a leash.** At the edge lies a second disc without a cable, with a small battery sign. It can be laid anywhere. In one of the pictures its sign is red and its circles are gone. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `leash`. **Ledger:** ten seats: within 1.5 metres, up to 2.5, out of reach. The total is 10 on every step.

| Step | What happens | Near / far / out of reach | Where the laptop is |
|---|---|---|---|
| 1 | The one with the laptop sits at the end | 6 / 2 / 2 | first seat |
| 2 | The two change seats | 6 / 4 / 0 | middle seat |
| 3 | The wireless one instead, laid in the middle | 6 / 4 / 0 | first seat |
| 4 | Nobody had charged it | 0 / 0 / 10 | first seat |
| 5 | The wired one again, on the same afternoon | 6 / 4 / 0 | middle seat |

Step 5 makes the claim: as good as the wireless one on its best day, and this is every day. The last column says what it asks for. Step 1 is what happens if nobody knows.

## Components, builds and tour

- **Categories:** disc, cable, microphones, loudspeaker, laptop, table, seats, room, wireless model.
- **Builds:** A desk for one, where the cable never matters. A round table for four. A long table with a fixed computer at the end wall.
- **Signature step:** `change-seats`
- **Question:** At a long table the two at the far end are hard to hear. The speakerphone has a cable of 75 cm and hangs on the laptop at the near end. What helps at once? A: turning up the volume. B: putting the laptop at the middle seat. C: charging the speakerphone. Answer: B.

## Tests that only this twin has

- The three figures add to 10 on every step.
- The disc is never more than 75 cm from the laptop.
- The state of a battery has no influence on the wired model.
- At a table for four no seat is ever out of reach, wherever the laptop stands.

## Open questions

- Does a longer USB cable work, and does Dell support it? Then the leash would be a matter of ten dollars.
- Should the inner circle come from the room, as in the wireless twin? Then hardly any seat would be near, and the change of seats would matter even more.
- What does Dell ask in the United States? The page that was read there showed other devices.
