# PowerEdge system ID light: blinks blue at the front and at the back at once, so that you come round the rack to the same server

- **Twin:** `DellServerIDLight` · **Family:** server · **Status:** proposed
- **Nearest twin:** The spec for `DellNVMePrepareToRemove` has a drive say when it may be pulled. The spec for `DellCableManagementArm` is about cables at the back. `DellPowerEdgeHS5610` saves the walk to the back altogether. This one is about what one forgets on the way there.

## The idea

A rack holds forty servers, and from the front they have names. On each is a small tag with a number that can be pulled out. So one finds the right one, server 23, and has to pull a cable at the back. One walks to the end of the row, turns, comes back on the other side, and there are forty times the same grey back, and the numbers aren't there. Was it the fourteenth from the top or the fifteenth? Whoever guesses wrong switches off a server that was well, and now two are out. For this there is a button with a small i. If it is pressed at the front, a blue light blinks at the front and also at the back. It can also be done from far away, before anybody has set out. That is all it does. It knows nothing about the fault. And it blinks until somebody turns it off. If a colleague forgot that last week, two are blinking, and each looks like the right one.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The button is at the front and at the back. Pressed, it lights the ID lights on both sides, so that a server can be found in a rack | read in Dell's forum, in the accepted answer, about the T440, summarised ([thread](https://www.dell.com/community/en/conversations/poweredge-hardware-general/t440-system-health-and-system-id-indicator/647f952ff4ccf8a8de7a8d93)) |
| Solid blue means on and well. Blinking blue means that somebody is looking for it. Blinking amber means a fault | read in Dell's T440 manual at a manuals site, summarised ([page 16](https://www.manualslib.com/manual/2742589/Dell-Vty3t.html?page=16)) |
| It can be turned on from afar through iDRAC, by the web page or with the command `setled` | read in Dell's iDRAC8 guide, summarised ([page 87](https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=87)) |
| There are five choices: off, on, and on for a day, a week or a month | read in the same guide |
| The same button held for about 15 seconds restarts the iDRAC | read in the forum answer. Another of Dell's pages says 16 |
| That the light needs the server's standby power | inferred, since the iDRAC drives it |
| Forty servers in a rack, and that counting at the back is off by one | illustrative |

**Added up:** Forty servers. Without any mark each could be the one, so 39 wrong ones could be pulled. If somebody has counted at the front and may be off by one, there are three, and 2 of them are wrong. With the light there is one.

## The picture

No address of a picture was seen. Use a drawing of a rack from the front and from the back, side by side. Do not copy anything.

## The map

Two pictures stand side by side, the front of a rack and the back of the same one. **At the front there are forty boxes with small name tags.** **At the back there are forty boxes and no tags, and the order from left to right is the wrong way round.** Between the two runs a long corridor with a bend, and on it walks a person who murmurs a number. **At the bend a little of the number falls off.** **At the front they press a button with a small i. In both pictures the same box begins to blink blue.** Now they may murmur what they like. A thin wire comes from far away and can press the button as well. **In the upper part of the rack a second box blinks, and on it hangs a yellowed slip from last week.** At the bottom stands a box with its cord pulled out, and it stays dark. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `round-the-corner`. **Ledger:** the forty servers as somebody sees them from the back: ruled out, still possible, found. The total is 40 on every step.

| Step | What happens | Ruled out / possible / found | Wrong ones that could be pulled |
|---|---|---|---|
| 1 | The person stands at the back and has only the name | 0 / 40 / 0 | 39 |
| 2 | They have counted at the front and may be off by one | 37 / 3 / 0 | 2 |
| 3 | The light was turned on before they set out | 39 / 0 / 1 | 0 |
| 4 | Last week's light is still on at another server | 38 / 2 / 0 | 1 |
| 5 | The server in question has no power at all, and no light blinks | 0 / 40 / 0 | 39 |

Step 3 makes the claim: a light that says nothing about the fault prevents the second one. Step 4 is the cost of forgetting, and why there is a choice that ends after a day. Step 5 is where it fails, and it does so on the very server that somebody is most likely to be looking for.

## Components, builds and tour

- **Categories:** front, back, name tag, button, blue light, corridor, forgotten light, day limit.
- **Builds:** No light. Light at the server. Light from afar, with a limit.
- **Signature step:** `the-same-box-on-both-sides`
- **Question:** At the back of a rack one server blinks blue. What does it tell you? A: it is faulty. B: somebody has marked it so that it can be found. C: it is starting up. Answer: B.

## Tests that only this twin has

- The three figures add to 40 on every step.
- Front and back always show the same server.
- The light never changes because of a fault.
- The number of wrong ones is one less than those still possible, and 0 if one is found.

## Open questions

- Which of today's servers have the light at the back only as an option or on another part? On some the cable arm is said to have a light of its own. The build should name one model.
- Do the choices of a day, a week and a month still exist in iDRAC9 and iDRAC10? They were read for iDRAC8.
- Is the light really dark without standby power? It follows from what drives it, but it wasn't read.
