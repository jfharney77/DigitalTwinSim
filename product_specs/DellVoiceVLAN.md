# PowerSwitch voice VLAN: gives a phone a lane of its own on a cable it shares with a PC, as long as the phone wears the right label

- **Twin:** `DellVoiceVLAN` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellPowerSwitchN2248PX` gives phones their current. The spec for `DellPortSecurity` asks how many devices may speak on a socket. The spec for `DellNICPartitioning` makes several lanes out of a server's cable. This one makes two out of an office cable, and lets the traveller choose his own.

## The idea

On a desk stands a phone, and the PC hangs on the phone, because there is only one socket in the wall. So two quite different things travel on one cable. The phone sends a tiny packet fifty times a second, and each must arrive on time, or a syllable is missing. The PC sends nothing for an hour and then a large file. When that happens, the syllables stand in the queue behind the file. The switch can help. It gives the phone a network of its own and lets that go first. But how does it know which packet is from the phone? It doesn't look at it. The phone writes a label on each of its packets, and the switch reads labels. So everything hangs on the phone knowing which label. The switch tells it in a short message when it is plugged in. If the phone doesn't understand the message, it writes nothing, and then to the switch it is a computer like any other.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A voice VLAN lets one socket carry phone and data and gives the phone a priority that the administrator sets. It is there for switches with Dell's Edge Standard SONiC from 4.0, on the E3200-ON and N3200-ON | read from Dell, summarised ([article 000218151](https://www.dell.com/support/kbdoc/en-us/000218151/dell-networking-sonic-voice-vlan)) |
| The phone learns its VLAN by hand, from the address server, or from the switch by a message called LLDP-MED | read in the same article |
| If neither phone nor PC writes a label, the switch can't tell them apart, and then no priority is possible | read in the same article |
| The message alone doesn't set any priority. That has to be configured as well | read in the same article |
| On the older N series it is off until someone switches it on, for the switch and for each socket | read from Dell, summarised ([article 000120400](https://www.dell.com/support/kbdoc/en-qa/000120400/how-to-enable-the-voice-vlan-feature-on-dell-emc-networking-n-series-switches)) |
| After an update from 6.3 to 6.5, some older Cisco phones on those switches landed in the data network. The switch had added two lines to its message, and the phones got confused | read from Dell, summarised ([article 000144674](https://www.dell.com/support/kbdoc/en-ph/000144674/dell-networking-c&)) |
| On the old 5500 series the switch also looks at the first half of the device's address, to see whether it belongs to a maker of phones | read from Dell, summarised ([article 000140837](https://dell.com/support/kbdoc/en-vc/000140837/configurazione-dell-powerconnect-5500-serie-switch-for-voice-vlan?lang=en)) |
| 50 packets a second for one direction of a call | from memory, usual for 20 ms of speech in each |
| How many are late when the PC copies a file | illustrative |

**Added up:** 50 packets of about 200 bytes are 80,000 bits a second. On a line of 1 Gb/s that is less than a hundredth of a percent. So it isn't the amount that needs help, but the place in the queue.

## The picture

No address of a picture was seen. Use a drawing of a bicycle courier and a removal van at the same gate. Do not copy anything.

## The map

From a desk a single cable leads to a switch. **On it travel small couriers from the phone, evenly spaced, and now and then a convoy of heavy vans from the PC.** Before the switch the way divides into two gates. **At the gates stands a guard who looks at nothing but a coloured band on the arm. Blue goes through the narrow gate, which is always free. No band means the wide one, with the queue.** When the phone is plugged in, a slip of paper goes from the switch to the phone, and on it stands "blue". **In one build the slip has two lines more at the end, and the phone puts it aside unread. From then on its couriers stand between the vans.** At the other end a loudspeaker says a sentence, and in it there are holes. **At the edge a van sticks a blue band on its bonnet.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `blue-band`. **Ledger:** the 50 packets of speech in one second: on time, too late, lost. The total is 50 on every step.

| Step | What happens | On time / late / lost | Who goes through the narrow gate |
|---|---|---|---|
| 1 | Phone and PC in one network, and the PC is quiet | 50 / 0 / 0 | nobody |
| 2 | The PC copies a large file | 31 / 12 / 7 | nobody |
| 3 | The phone gets its own network with priority, and the PC copies | 50 / 0 / 0 | the phone |
| 4 | After an update the phone doesn't understand the switch's message | 31 / 12 / 7 | nobody |
| 5 | The PC writes the phone's label on its own packets | 31 / 12 / 7 | the phone and the PC |

Step 4 makes the claim: everything is configured as in step 3, and it sounds as in step 2. Step 5 is the weakness behind it, for a label is only a label. The figures for late and lost are assumed and the same in all three cases, so that one sees that the reason and not the size is meant.

## Components, builds and tour

- **Categories:** phone, PC, cable, label, guard, narrow gate, message, call.
- **Builds:** One network for all. Two networks. Two networks and a phone that can't read.
- **Signature step:** `without-its-label-a-phone-is-a-computer`
- **Question:** Since the switches were updated, calls break up whenever somebody copies files. The settings are unchanged. What do you look at? A: the cables. B: which network the phones are in. C: the loudspeakers. Answer: B.

## Tests that only this twin has

- The three figures add to 50 on every step.
- With an empty line, all 50 are on time, with or without a lane of its own.
- The switch never looks into a packet, only at its label.
- A phone without a label is treated exactly like a PC.

## Open questions

- Does the SONiC version check who may use the voice label, as the old 5500 did? If not, step 5 belongs in every tour.
- What does the PC get while the phone has priority? The twin should show that it loses practically nothing.
- Many offices have no phones on desks any more. The spec holds for any small device that shares a cable, but the articles speak of phones.
