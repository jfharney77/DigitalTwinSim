# Connectrix domain number: keeps a new switch outside with its lamp lit, because somebody in the fabric already has its number

- **Twin:** `DellConnectrixDomainID` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellConnectrixDCX7` lets a server talk only to what it was zoned with. `DellConnectrixMDS9396V` divides one switch by number. The spec for `DellGratuitousARP` has an address that moves. `DellSmartFabricManager` finds crossed cables before anything is sent. This one is about a cable that is right, a lamp that is green, and a door that stays shut all the same.

## The idea

Several storage switches that are joined by cables become one: a fabric. Each has a number in it, and from the number every other one knows where to send something. Two with the same number can't be, just as a street can't have two houses with the number three. So when a new switch is joined, the first thing that happens is a comparison. If its number is taken, it stays out. Nothing falls over, nobody is thrown out, and the old fabric goes on working as if nobody had knocked. That is well thought out. But look at the lamp on the port. It is green. The cable is good, the light arrives, the two have greeted each other. The port is "online". It just doesn't carry anything. Whoever goes by the lamp changes the cable, and then the optics. And when one knows the cause, one thing remains: the number can only be changed while the switch is off. So one should think about which of the two gets a new one.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "The E-port can be online but non-operational due to Domain ID overlap." | quoted from Dell, summarised ([article 000222171](https://www.dell.com/support/kbdoc/en-us/000222171/connectrix-brocade-b-series-domain-overlap-error-reported-on-e-port-resulting-in-e-port-being-online-but-not-operational)) |
| The cause is "identical Domain IDs" on a switch that is there and the one that is added | read in the same article |
| The cure: turn the switch off, give it a number that is free, turn it on. "Changing/Modifying the Domain ID is a disruptive activity." | read and quoted from the same article |
| Different lists of who may talk to whom also keep two fabrics apart, even if all the numbers are different | read in Dell's forum, summarised ([conversation](https://www.dell.com/community/en/conversations/connectrix/why-wont-my-fabric-merge/647e87b7f4ccf8a8de93b177)) |
| New switches often arrive with the number 1 | from memory |
| Four switches with 10 servers each, and a new one with 8 | illustrative |

**Added up:** Four times 10 are 40 servers in the fabric, and 8 wait on the new switch. 48 in all. If the old switch with the same number were turned off in place of the new one, 10 would be cut off and not 8.

## The picture

No address of a picture was seen. Use a drawing of two houses with the same number. Do not copy anything.

## The map

A short street with four houses, and on them the numbers 1 to 4. Between them runs a path on which messengers go to and fro. At the end a fifth house is being added, and the path has already been laid up to its door. **On the new house there is a number too: 1.** **Over the gate between the path and the new house a green lamp is burning, and under it the gate is shut.** Before it eight people are waiting with parcels. On the near side a messenger with a letter "to number 1" looks first to the left and then to the right. **Behind the gate two gatekeepers are shaking hands, and with the other hand each is holding up a card with the same figure.** A workman is pulling a new cable out of a box and doesn't look at the cards. In the second picture the new house is dark, and somebody is standing on a ladder with a 5. **Beside it, drawn in thin lines, is the other way of doing it: the old number 1 goes dark, and ten people are standing in front of it.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `same-number`. **Ledger:** 48 servers: in the common fabric, outside. The total is 48 on every step.

| Step | What happens | In / outside | The port between them says |
|---|---|---|---|
| 1 | Four switches are working, and a fifth is being set up | 40 / 8 | no cable |
| 2 | The cable goes in. Both have the number 1 | 40 / 8 | online |
| 3 | A new cable, and then new optics | 40 / 8 | online |
| 4 | The new switch is turned off and gets the number 5 | 40 / 8 | dark |
| 5 | It is turned on again, and it is let in | 48 / 0 | online |

Step 3 makes the claim: the same word stands in steps 2, 3 and 5, and only in one of them is it the whole truth. "Online" answers the question of whether light is arriving. Nobody asked whether anybody may come in. In step 4 the eight servers lose even what they had, the connection among themselves. That was cheap here, for the switch was new. If it has been in use for years in another room, those eight are somebody's databases. Then a second way to them is needed first, or a night. And after step 5 a server still sees only what it has been allowed to see. That is another list, and it can keep two fabrics apart just as well.

## Components, builds and tour

- **Categories:** house, number, path, gate, lamp, gatekeepers with cards, ladder, people with parcels.
- **Builds:** A new switch with a free number. The same number. The old switch turned off in place of the new one. Free number and lists that don't match.
- **Signature step:** `green-lamp-shut-gate`
- **Question:** A new storage switch is joined to the others by a good cable. The port says "online", and still the switches don't work together. What should you compare? A: the color of the cables. B: the numbers of the switches. C: their weight. Answer: B.

## Tests that only this twin has

- The two figures add to 48 on every step.
- The old fabric's 40 servers notice nothing on any step.
- No new cable and no new optics change the ledger.
- Two equal numbers never end up in the same fabric.

## Open questions

- A Brocade switch can look for a free number by itself if it is allowed to, from memory. When does it do that, and when not? It decides how often this happens at all.
- Cisco's switches, which Connectrix sells as well, handle it in their own way. The page should name the maker.
- Does a switch's number form part of each server's address? From memory it does, and then some older systems must be told about it. That would be a further cost of changing an old number.
- In the forum conversation the lists were alike but in another order, and the joining still failed. Whether that is so today isn't known.
