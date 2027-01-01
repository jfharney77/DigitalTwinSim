# Dell Pro 7 Conferencing Soundbar (SB725): keeps the office out of your call, and doesn't keep your call out of the office

- **Twin:** [`DellSoundbarSB725/`](../DellSoundbarSB725/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPro5WirelessSpeakerphone` asks from how far away a voice is still clear on a meeting table. The spec for `DellPro5HeadsetWH527` is about a cable and noise in one's own ears. This one counts the others in the room.

## The idea

A bar with a loudspeaker and a microphone clings to the lower edge of the monitor. Nobody has to wear anything. During a call a program sorts what the microphone hears, and lets voices through and holds back the clatter of keys and the radio. The person at the other end thinks that you are alone in a quiet room. In the quiet room there are twelve more people, though, and they hear everything. The program guards one door only. What comes out of the loudspeaker goes to all sides, gets weaker with each step and doesn't stop at the next desk. With a plain headset it is the other way round: the caller may hear the radio, and the room hears only half of the conversation. So the question isn't which one sounds better. It is who else sits there.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Artificial intelligence that "distinguishes human voices and reduces background distractions", in both directions of the call | read from Dell, summarised ([UK page](https://www.dell.com/en-uk/shop/dell-pro-premium-conferencing-soundbar-sb725/apd/520-bbly/pc-accessories), December 2026) |
| The microphone reaches 2.3 m | read from the same page |
| Loudness 90 dB, and 87 dB at the peak. The distance for it isn't given | read from the same page |
| It holds on by magnets to more than 40 of Dell's monitors | read from the same page |
| The US name is Dell Pro Premium Conferencing Soundbar | read in the titles of Dell's US pages, which opened without the product |
| £69.64 with tax, and in the basket | read from the same page |
| On a test call the other side heard neither loud music nor typing | read in a review, summarised ([Tom's Guide](https://www.tomsguide.com/computing/peripherals/dell-pro-premium-conferencing-soundbar-sb725-review)) |
| The same reviewer warns that colleagues may be disturbed and may overhear private things, and would use it in a room of one's own | read in the same review |
| Sound loses 6 dB each time the distance doubles, in the open | from memory. In a room it loses less |
| Twelve colleagues at desks, and who hears what | illustrative |

**Added up:** if 65 dB reach your ear at half a metre, 59 are left at one metre, 53 at two, 47 at four and 41 at eight. A quiet office has about 45. So by this simple sum the neighbours up to about four metres can follow. In step 2 four of twelve sit within that distance.

## The picture

- **From Dell's UK page:** [the soundbar](https://i.dell.com/is/image/DellContent/content/dam/ss2/product-images/dell-client-products/peripherals/speakers/sb725-dell-pro-premium-soundbar/pdp/dell-pro-premium-conf-soundbar-sb725-pdp-hero-gallery.psd?fmt=png-alpha&wid=1200&hei=630).

The address comes from Dell's page; the picture was not looked at. Pair the bar with the source of the rings in the map. Show it live from Dell (skill, step 8). Do not copy it.

## The map

An open office from above with thirteen desks. At one of them a monitor with the bar under it. **On the line to the outside stands a guard who turns away a radio and a keyboard and lets a voice through. From the bar rings spread over the room, and there is no guard on them.** Each ring is a little paler than the one before. The colleagues are coloured by what reaches them: both voices, one voice, none. At the edge a door that can be closed. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `call`. **Ledger:** the twelve colleagues in the room: hear both sides of the call, hear only you, hear nothing they could follow. The total is 12 on every step.

| Step | What happens | Both sides / only you / nothing | The caller also hears |
|---|---|---|---|
| 1 | A headset with an ordinary microphone, and a radio on the desk | 0 / 4 / 8 | the radio |
| 2 | The soundbar at the loudness of a conversation, and the same radio | 4 / 0 / 8 | nothing else |
| 3 | The caller speaks softly, and the bar is turned up by 6 dB | 8 / 0 / 4 | nothing else |
| 4 | Turned down again, and the chair moved closer to the screen | 2 / 2 / 8 | nothing else |
| 5 | The same call in a small room with the door closed | 0 / 0 / 12 | nothing else |

Step 2 makes the claim, in both directions at once: the caller has lost the radio, and four colleagues have won a caller. Step 5 is what the reviewer recommends, and it costs a room.

## Components, builds and tour

- **Categories:** loudspeaker, microphone, program that sorts, magnets, monitor, distance, loudness, colleagues, headset, door.
- **Builds:** Somebody who works at home alone. A desk in an open office where salaries are discussed on the telephone.
- **Signature step:** `one-guard-two-doors`
- **Question:** The caller says that it is wonderfully quiet where you are. What does that tell you about your colleagues? A: they hear nothing. B: they have stopped typing. C: nothing at all. Answer: C.

## Tests that only this twin has

- The three figures add to 12 on every step.
- The program never changes what the room hears.
- A louder bar never lowers the number of those who hear both sides.
- With a headset nobody in the room hears the caller.

## Open questions

- At what distance were the 90 dB measured? Until that is known the twin works with the 65 dB of a conversation.
- Dell says that the program works both ways. Does it also clean what the caller sends? The review tried one direction.
- Does it let through a colleague's voice at the next desk? It keeps voices and holds back noise, and that is a voice.
