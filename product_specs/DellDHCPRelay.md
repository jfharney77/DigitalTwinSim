# PowerSwitch DHCP relay: carries a new computer's call for an address to a distant office, and the sender on the envelope decides which drawer it gets one from

- **Twin:** `DellDHCPRelay` · **Family:** network · **Status:** proposed
- **Nearest twin:** The spec for `DellDHCPSnooping` throws away answers that come through the wrong door. The spec for `DellOS10ZeroTouch` has a switch ask for an address itself. The spec for `DellVoiceVLAN` puts phones in a network of their own. This one is about a call that nobody hears any more, and about a messenger who writes a letter out of it.

## The idea

A computer that joins a network has no address, so it can't write to anybody. It can only call into the room. As long as the office that gives out addresses sits in the same room, that works. But today every floor is a room of its own, on purpose, so that the noise of one doesn't bother the others. A call doesn't get out of the room. So one would need an office on every floor. Or one asks the switch at the door to listen. It hears the call, writes a letter from it, sends it to the office in the cellar and calls the answer back into the room. That saves three offices. But now the office in the cellar has never heard the computer. It has only the letter. It has a drawer of addresses for each floor, and it takes the one that fits the sender on the envelope. If the switch puts another of its own names there, and it has several, then the office doesn't find a drawer, or takes the wrong one. The letter was right, and so was the answer. Only the sender wasn't.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A new computer's call goes to everybody in its own network. Routers don't pass it on by themselves | read from Dell, summarised ([article 000218658](https://www.dell.com/support/kbdoc/en-au/000218658/dell-networking-sonic-&)) |
| The relay takes the call, sends it on as a letter to one server, and brings the answer back | read in the same article |
| A field named giaddr tells the server which network the computer is in. If a sending interface has been set, the field follows that one, and the server must be able to reach it | read in the same article |
| Up to four servers can be entered for each interface under Dell's SONiC | read in the same article |
| Two S5048 switches used the address of their loopback as the sender, and a Windows server couldn't find the right range. The answer was a newer software version, in which the sender can be set for each network | read in Dell's forum, summarised ([thread](https://www.dell.com/community/Networking-General/Dell-S5048f-DHCP-Relay-Helper-address-uses-wrong-source-ip/m-p/7322997)) |
| Under OS10 the command `ip helper-address` at each network is normally enough | read in Dell's forum, answered by Dell, summarised ([thread](https://dell.com/community/en/conversations/networking-general/dhcp-relay-ip-helper-configuration-questions/647f9552f4ccf8a8de7d5268)) |
| Four floors with 50 computers each, all turned on on a Monday, and an office on the first floor | illustrative |

**Added up:** Four floors with 50 make 200. Without the relay the office hears only its own floor, which is 50. The other 150 call into a room without an office.

## The picture

No address of a picture was seen. Use a drawing of a house cut open, with four floors. Do not copy anything.

## The map

A house is cut open, with four floors, and on each there are fifty desks. **On the first floor sits an office with four drawers, one for each floor.** **On every floor people call out, and the call stops at the ceiling.** **At the door of each floor stands a messenger, who writes down the call and puts it in an envelope.** **On the back of the envelope they write a sender, and the office looks only at that.** It opens the drawer with the same name, takes out a card and puts it back into the envelope. **The messenger has several name badges in a pocket: one for each floor, and one that belongs to no floor at all.** If they copy from that one, the office stands before its drawers and shrugs. On the wall of each floor there is room for four office addresses. Mostly only one is written there. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `who-wrote-this`. **Ledger:** the 200 computers on a Monday morning: with an address for their floor, with one for another floor, with none. The total is 200 on every step.

| Step | What happens | Right floor / wrong floor / none | Letters a morning |
|---|---|---|---|
| 1 | No messengers. The office hears its own floor | 50 / 0 / 150 | 0 |
| 2 | Three messengers, and each writes its floor on the envelope | 200 / 0 / 0 | 150 |
| 3 | The messengers write the badge that belongs to no floor | 50 / 0 / 150 | 150 |
| 4 | The badge happens to fit the first floor's drawer | 50 / 150 / 0 | 150 |
| 5 | The senders are right again, and the office is closed for repairs | 0 / 0 / 200 | 150 |

Step 2 makes the claim: one office serves four floors that it can't hear. Step 3 looks exactly like step 1 from the desk, though 150 letters are written and all arrive. Step 4 is worse, because every computer has an address and is content, and 150 can't get anywhere with it. Step 5 is the cost of having only one. Before, a closed office would have been one floor's trouble.

## Components, builds and tour

- **Categories:** office, drawer, call, ceiling, messenger, envelope, sender, badge.
- **Builds:** An office on each floor. One office with messengers. Two offices.
- **Signature step:** `the-sender-picks-the-drawer`
- **Question:** How does a DHCP server know from which range a computer behind a relay is to get its address? A: from the computer's name. B: from the relay's address in the request. C: it tries all of them. Answer: B.

## Tests that only this twin has

- The three figures add to 200 on every step.
- No call ever goes through a ceiling.
- The first floor needs no messenger on any step.
- A computer with an address from the wrong drawer reaches nobody on its own floor's way out.

## Open questions

- What does today's OS10 put in the field if nothing is set? The case with the loopback was read for the older FTOS on the S5048. If OS10 always takes the floor's own address, step 3 only happens with a second setting.
- Step 4 assumes that the first floor's drawer holds 200 cards. With fewer, some of the 150 get none, and the row has to change.
- Two switches that stand in for each other both hear the call and may both write. The article doesn't say what the office does then, and it isn't in the trace.
