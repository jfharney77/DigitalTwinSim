# Dell monitor with HDR on: makes the whole desktop look pale, because it saves its brightest light for a film that isn't running

- **Twin:** `DellMonitorHDRDesktop` · **Family:** client · **Status:** proposed
- **Nearest twin:** `PhysicsDisplay` works out how bright an HDR peak may be and how large. `DellAlienwareOLED39` lights each pixel by itself. The spec for `DellDynamicBacklightControl` turns the light down to save current. This one is about the eight hours in which there is no HDR at all and it is on all the same.

## The idea

The monitor can do HDR, and it says so on the box. So one switches it on in Windows, and at once everything looks worse. The white of a page is grey, the colours are dull. One would think that something is broken. Dell writes that it works as designed. In HDR a picture says for each spot how bright it is to be, and the brightest are for the sun and for sparks. So that they stand out, there has to be room above everything else. The ordinary white of a page goes down to a middle level, and the space above it is kept free. In a film that is splendid. In a spreadsheet there is no sun. The space stays empty all day, and one looks at a page that is less than half as bright as the monitor could make it. The other way round is wrong too. If HDR is off and an HDR film runs, its colours come out too strong. Somebody has to switch over each time.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| With HDR on in Windows, "all non-HDR content" looks dull and faded, the desktop included. Only real HDR content looks right | read from Dell, summarised ([article 000143830](https://www.dell.com/support/kbdoc/en-us/000143830)) |
| With HDR off, an HDR film has colours that are too strong and distorted | read in the same article |
| Dell says the monitors work as they were designed, and advises switching HDR on only to watch HDR | read in the same article |
| For the U2723QE a Dell community manager gave the same advice, with steps at the monitor and in Windows | read in Dell's forum, summarised ([thread of 2022](https://www.dell.com/community/en/conversations/monitors/u2723qe-when-to-enable-smart-hdr/647f9d13f4ccf8a8de148189)) |
| Windows has a slider for how bright ordinary content is beside HDR content, on an external monitor | read from Microsoft, summarised ([HDR settings](https://support.microsoft.com/en-us/kb/4040263)) |
| By default Windows switches HDR off on a laptop that runs on its battery | read on the same page |
| That the ordinary white is set lower to leave room above it | from memory, and it fits Microsoft's slider |
| A monitor with 400 nits at most, and all the levels | illustrative. Four hundred is near what a customer in the thread names for the U2723QE |

**Added up:** 400 nits at most. Without HDR someone has set the white to 250 and leaves 150 unused. With HDR the white lies at 160, and 240 are kept for highlights.

## The picture

No address of a picture was seen. Use a drawing of a choir with one empty row at the back. Do not copy anything.

## The map

A tall ladder stands beside a monitor, and on it are the numbers from 0 to 400. **On a rung stands a sheet of paper. It is the white of the desktop.** Above it the ladder goes on. **When HDR is switched on, the sheet climbs down a few rungs, and a rope is stretched above it with a sign: kept for the sun.** The spreadsheet on the monitor turns pale at the same moment. **When a film begins, a small sun and sparks climb up into the free space, and the picture comes alive.** When it is over, the space is empty again. **On the wall is a slider that pushes the sheet back up, and the space above gets narrower.** A clock beside it shows a working day with eight hours of spreadsheet and two of film. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `kept-for-the-sun`. **Ledger:** the 400 nits of the monitor: used by ordinary white, used by highlights, unused. The total is 400 on every step.

| Step | What happens | White / highlights / unused | How it looks |
|---|---|---|---|
| 1 | Morning, HDR off, set for the office | 250 / 0 / 150 | right |
| 2 | HDR is switched on, the same spreadsheet | 160 / 0 / 240 | pale |
| 3 | Evening, an HDR film | 160 / 240 / 0 | right, with a sun |
| 4 | The next morning, HDR still on, the slider pushed up | 250 / 0 / 150 | bright enough, colours still not quite right |
| 5 | HDR off, and somebody starts the film all the same | 250 / 0 / 150 | colours too strong |

Step 2 makes the claim: nothing is broken, and 240 of 400 nits wait for a sun that doesn't rise in a spreadsheet. Step 4 is the half remedy, and its cost shows in the evening. There are only 150 left above the white for the highlights, and the film is flatter. The full remedy is to switch over twice a day. In steps 4 and 5 the figures are those of step 1, and the picture isn't.

## Components, builds and tour

- **Categories:** ladder, sheet, rope, sun, slider, film, spreadsheet, switch.
- **Builds:** An office with HDR on by mistake. A film evening. A monitor with much more light, where the loss is smaller.
- **Signature step:** `room-for-a-sun-in-a-spreadsheet`
- **Question:** You switch HDR on, and Windows looks pale. What is the matter? A: the cable is too slow. B: the monitor keeps its brightest levels for HDR content. C: the panel is worn. Answer: B.

## Tests that only this twin has

- The three figures add to 400 on every step.
- With HDR off, "highlights" is always 0.
- A spreadsheet never uses the space above the rope.
- Pushing the slider up never makes the space above it larger.

## Open questions

- At how many nits does Windows put the white on a Dell monitor when HDR is first switched on? 160 is assumed. It should be measured.
- Do Dell's newest monitors, or Windows itself, now switch over on their own when a film begins? If so, the twin needs that as a build, and the idea is getting old.
- Part of the paleness comes from the colours and not from the brightness. The ledger shows only the brightness, and the twin should say so.
