# PowerSwitch MAC address table: forgets whoever has been silent for a while, and then shouts their mail through the whole house

- **Twin:** `DellMACAddressAging` · **Family:** network · **Status:** proposed
- **Nearest twin:** The spec for `DellPortSecurity` counts the devices at a port. The spec for `DellIGMPSnooping` asks who is listening before it sends to many. The spec for `DellStormControl` holds back too many calls. This one is about a letter to one person whose door the postman has forgotten.

## The idea

A switch isn't told who sits at which port. It learns it by listening. If a packet comes from a device, the switch notes: that one is behind door twelve. From then on everything for it goes to door twelve and nowhere else. But devices move, and a note that is never thrown away is wrong one day. So each note gets a time. Whoever hasn't said anything for half an hour is forgotten. For most devices that doesn't matter, for they chatter all day. Some only listen. A server that collects logs receives thousands of messages and answers none. After half an hour the switch has forgotten it, although it has just sent it a packet, since only speaking counts. The next packet comes, and the switch doesn't know where to. So it sends it out of every door, and it does arrive. Nobody complains. It is just that from now on 46 others get the post as well, and can read it.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The switch learns from the sender of each packet which device is at which port | read from Dell, summarised, for Dell's SONiC ([article 000217932](https://www.dell.com/support/kbdoc/en-uk/000217932/dell-networking-sonic-media-access-control-mac-address)) |
| If it doesn't know the receiver, it sends the packet to all ports in that network | read in the same article |
| A learned entry disappears after a time: 600 seconds under Dell's SONiC, 1,800 under OS10 | read in the same article, and in Dell's guide for OS10 10.4.0, summarised ([page 188](https://www.manualowl.com/m/Dell/S4148U-ON/Manual/664893?page=188)) |
| The time counts from when the device was last heard. With 0 nothing is ever forgotten | read in the same guide |
| An entry can be made by hand, and then it stays | read in the SONiC article |
| On some N3248PXE switches entries stayed longer than they should have, and the matter was left open | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/networking-general/mac-address-aging-time-issue/64d49508b5233436677d6a79)) |
| A log server that speaks once an hour, 1,200 messages to it in that hour, and 48 ports in the network | illustrative |

**Added up:** 1,200 messages an hour are one every three seconds. With 1,800 seconds the first 600 find their door, and the other 600 go to all. Besides the sender and the receiver 46 ports get a copy, which makes 27,600 useless ones. With 600 seconds it is 1,000 messages and 46,000 copies.

## The picture

No address of a picture was seen. Use a drawing of a corridor with 48 doors and a postman. Do not copy anything.

## The map

A corridor has 48 doors, and a postman goes up and down. **On the wall hangs a board with slips, and on each are a name and a door, and a small hourglass is stuck on it.** **Whenever somebody calls out of their door, the postman turns the hourglass on their slip.** Behind most doors there is talk all the time. **Behind door twelve sits somebody who reads what comes in and never says a word.** **Their hourglass runs out, and the slip falls into the bin, while the postman has just put a letter under that very door.** With the next one the postman stands before the board, finds no slip, and copies it 47 times. **A sheet goes under each door, and behind most of them it is thrown away.** At door thirty somebody reads it. On the board is one slip with a nail through it, without an hourglass. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `hourglass`. **Ledger:** the 1,200 messages to the log server in an hour: to its own port only, to all ports, never arrived. The total is 1,200 on every step.

| Step | What happens | Own port / all ports / never arrived | Useless copies |
|---|---|---|---|
| 1 | The server says something each minute | 1,200 / 0 / 0 | 0 |
| 2 | It is silent, and the time is 1,800 seconds | 600 / 600 / 0 | 27,600 |
| 3 | The same with 600 seconds | 200 / 1,000 / 0 | 46,000 |
| 4 | The time is set to 0, so that nothing is forgotten | 1,200 / 0 / 0 | 0 |
| 5 | The same, and the server has moved behind another switch without a word | 0 / 0 / 1,200 | 0 |

Step 2 makes the claim: every message arrives, and half of them arrive everywhere. Step 4 looks like the cure, and step 5 is its price. A note that is never thrown away sends everything to a door behind which nobody sits any more. The best remedy is the cheapest, and it is step 1: a server that now and then says something.

## Components, builds and tour

- **Categories:** board, slip, hourglass, postman, silent door, copies, bin, nail.
- **Builds:** A talkative server. A silent one. An entry by hand.
- **Signature step:** `only-speaking-turns-the-glass`
- **Question:** A server receives packets all day and sends none. What does the switch do with packets to it after an hour? A: sends them to its port, since it gets so many. B: sends them to all ports. C: drops them. Answer: B.

## Tests that only this twin has

- The three figures add to 1,200 on every step.
- Receiving never turns the hourglass.
- As long as the time isn't 0, no message is lost for long.
- The number of useless copies is always 46 times the number of messages that went to all.

## Open questions

- A device that is plugged in somewhere else nearly always says something at once. Step 5 needs one that doesn't, or a switch in between that hides the move. How often does that really happen?
- Servers answer a question about their address now and then, and that counts as speaking. A really silent server is rare, and the build should say why this one is.
- Both times are defaults from older versions of the software. They should be read again for the version that the build names.
