# PowerSwitch IGMP snooping: sends a video only to those who asked for it, and has to go on asking them all the time

- **Twin:** `DellIGMPSnooping` · **Family:** network · **Status:** proposed
- **Nearest twin:** The spec for `DellStormControl` cuts off what is too much, whoever wants it. The spec for `DellPortMirroring` sends a copy to one listener. This one is about a stream that some want and most don't, and about how a switch finds out who is who.

## The idea

Twelve cameras each send one picture to several people at once. A switch that knows nothing about it does the simple thing. It sends every picture out of every port, also to the printer and the phone. So it listens. If somebody wants a picture, the device says so aloud, and the switch, through whose hands it all goes, notes the port and from then on sends it only there. This is called snooping. One would think that this is all. But devices are switched off without saying goodbye, and then the note would stay for ever. So it has a date. Someone in the network has to call out every minute: who is still watching? Those who are, answer, and the note is renewed. That someone is called the querier. If there is none, everything works beautifully at first. Then after a few minutes the notes expire, and the picture goes dark for people who never stopped watching. Nothing is broken. Nobody asked.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| On OS10 snooping and the limit on unknown streams are on by default | read in a copy of Dell's guide, summarised ([S5212F-ON guide, 10.4.3](https://www.manualowl.com/m/Dell/PowerSwitch-S5212F-ON/Manual/592172?page=620)) |
| Each part of the network has a querier, which is a multicast router. It asks every 60 seconds by default | read in the same guide |
| In a network with no such router, a switch can be made the querier | read in Dell's forum, summarised ([thread of 2022](https://www.dell.com/community/en/conversations/networking-general/os10-flood-restrict-or-not-restrict/647fa104f4ccf8a8de62db37)) |
| A Dell moderator there says that snooping governs only streams for which it has seen both a question and an answer | read in the same thread |
| Several queriers in one VLAN aren't supported on OS10, and there is no vote between them | read in Dell's forum, summarised, the last of several answers that differ ([thread](https://www.dell.com/community/Networking-General/One-IGMP-Querier-or-Multiple-Queriers/td-p/8155027)) |
| On the N series, streams that nobody registered go only to router ports. AppleTalk and Bonjour then stop working, and Dell gives a command that lets them through | read from Dell, summarised ([article 000148828](https://dell.com/support/kbdoc/en-us/000148828/appletalk-and-bonjour-services-are-not-working-when-connected-to-dell-networking-n-series-switch-in-a-vlan-with-igmp-snooping-enabled)) |
| A note expires after about two and a bit missed questions. With questions every 125 seconds that is 260 seconds | from memory, of the general standard. For OS10 it wasn't read |
| Twelve cameras of 5 Mb/s, a switch with 48 ports, and who watches | illustrative |

**Added up:** Twelve cameras of 5 Mb/s are 60 Mb/s. To 48 ports that is 2,880 Mb/s. If ten people watch four cameras each, 40 streams are wanted, and that is 200 Mb/s.

## The picture

No address of a picture was seen. Use a drawing of a post office with pigeonholes. Do not copy anything.

## The map

In the middle stands a wall with 48 pigeonholes, and behind it someone sorts newspapers. **At the back twelve printing presses each push out one paper after the other.** Before the wall hands come out of some holes, and a voice says a title. **The sorter sticks a slip to that hole, and on each slip is a small hourglass.** From then on he puts the paper only there. **Beside him stands a crier with a bell. Every minute he calls: who is still reading? Hands go up, and the hourglasses are turned.** A few holes stay silent, and their slips fall off. **If the crier is missing, all goes on as before until the sand has run out. Then all the slips fall, also those of the readers.** A pile of papers grows beside the sorter. In the corner hangs a drawing of how it was without slips: every hole stuffed full. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `who-is-still-watching`. **Ledger:** 576 possible deliveries, which is twelve streams to each of 48 ports: wanted and delivered, delivered without being wanted, not delivered. The total is 576 on every step.

| Step | What happens | Wanted / unwanted / not delivered | People before a dark screen |
|---|---|---|---|
| 1 | Without snooping. Ten people watch four cameras each | 40 / 536 / 0 | 0 |
| 2 | With snooping and a querier | 40 / 0 / 536 | 0 |
| 3 | Five people have switched off without a word. The notes still hold | 20 / 20 / 536 | 0 |
| 4 | Three minutes later their notes have expired | 20 / 0 / 556 | 0 |
| 5 | Step 2 again, but there is no querier, and some minutes have passed | 0 / 0 / 576 | 10 |

Step 5 makes the claim: not a cable is out and not a camera is off, and ten people see nothing, for want of a question. Step 3 is the price of every date on a note. For a while papers are delivered to people who have gone. In step 5 the streams that nobody is known to want aren't delivered at all. If the limit on unknown streams were off, they would go to everybody again, as in step 1.

## Components, builds and tour

- **Categories:** press, pigeonhole, slip, hourglass, sorter, crier, pile, router.
- **Builds:** An office with cameras and a querier. The same without one. A network in which printers are found by Bonjour.
- **Signature step:** `nobody-asked-who-is-watching`
- **Question:** The video always runs for some minutes and then stops, until it is started again. What is probably missing? A: bandwidth. B: a querier. C: a better camera. Answer: B.

## Tests that only this twin has

- The three figures add to 576 on every step.
- With a querier, nobody who is watching ever loses the picture.
- Without one, the first minutes look the same as with one.
- The crier never says a title. He only asks.

## Open questions

- After how long does a note expire on OS10? With questions every 60 seconds it should be shorter than 260 seconds. It must be read before the twin shows a clock.
- Does the crier sit in a router or in a switch in the network that is shown? Both exist, and Dell's answers in the forum don't agree on whether a switch must do it if a router is there.
- The guide read is for 10.4.3. The defaults in today's OS10 should be checked.
