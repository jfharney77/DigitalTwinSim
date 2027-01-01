# PowerSwitch private VLAN: lets twenty hotel rooms out to the internet and not to each other, until somebody goes round by the front desk

- **Twin:** `DellPrivateVLAN` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellConnectrixMDS9396V` divides a storage switch by number into networks that never meet. `DellPowerScaleAccessZones` keeps two firms apart on one cluster. The spec for `DellPortSecurity` watches who sits behind a port. Here all sit in the same network, with the same exit, and only the doors between them are missing.

## The idea

A hotel has twenty rooms with a network socket each. All of them want the same thing, the internet, and none has any business with the next room. But sockets on one network can see each other. So a guest's infected laptop can knock at nineteen doors. One could build twenty separate networks, with twenty sets of addresses, for people who stay two nights. A private VLAN does it more simply. All rooms stay in one network and get their addresses from one pot. The switch only carries nothing from room to room. Everything goes to the one door that everybody may use, and everything comes from there. There is one thing to know. The switch looks only at its own floor. If a guest sends something for the next room to the router at the exit, and the router is obliging, it hands it back in at the other door. The switch sees a letter from the front desk, and letters from the front desk are allowed.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A private VLAN has isolated ports, which may send only to a promiscuous port and not to each other. A promiscuous port may talk to all | read in a copy of Dell's command guide for the N1100, summarised ([page](https://www.manualslib.com/manual/1285675/Dell-N1100-On.html?page=787)) |
| Ports of one community may talk among themselves and to the promiscuous port. There can be several communities and only one isolated part | read in the same guide |
| Dell's OS10 has it too. A Dell moderator points to a chapter with two examples in the guide for release 10.5.3 | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/networking-general/dell-smartfabric-os10-pvlan-setting/647fa068f4ccf8a8de56b41b)) |
| Hotels, hosting and backup networks are common uses. It saves a set of addresses for each customer | read at Wikipedia, summarised ([article](https://en.wikipedia.org/wiki/Private_VLAN)) |
| "communication at higher layers may still be possible depending on further network configuration" | quoted from the same article |
| That a router may hand a packet back into the network it came from, and that a rule on the router stops it | from memory |
| Twenty rooms, and a family with three of them | illustrative |

**Added up:** among 20 rooms there are 20 times 19 divided by 2, which is 190 pairs. With the 20 ways from a room to the exit that makes 210. A family with three rooms has 3 pairs among them.

## The picture

No address of a picture was seen. Use a drawing of a hotel corridor without doors between the rooms. Do not copy anything.

## The map

A long corridor with ten rooms on each side, and at the end the front desk with the door to the street. **Threads run from every room to the front desk, and between the rooms there are none.** Over the corridor hangs a transparent sheet on which the threads that are missing are drawn very faintly, 190 of them. **A guest from room seven leans over the desk and hands the clerk a letter for room twelve.** The clerk's hand is already on its way to the pigeonhole. **On the desk lies a small rule in a frame: no letters from guest to guest.** Three rooms at the end have a different carpet, and they are joined by a door that stands open. In the cellar is a single basket with room numbers, from which each guest takes one. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `no-door-between-the-rooms`. **Ledger:** the 210 ways between two rooms or from a room to the exit: open, shut, round by the router. The total is 210 on every step.

| Step | What happens | Open / shut / by the router | Rooms that an infected laptop in room 7 can reach |
|---|---|---|---|
| 1 | All twenty are in one ordinary network | 210 / 0 / 0 | 19 |
| 2 | The sockets are made isolated, and only the exit is open to all | 20 / 190 / 0 | 0 |
| 3 | The router hands on letters for other rooms | 20 / 0 / 190 | 19 |
| 4 | The router gets a rule of its own | 20 / 190 / 0 | 0 |
| 5 | A family with three rooms becomes a community | 23 / 187 / 0 | 0 |

Step 3 makes the claim: the switch does exactly what it was told, and every room can be reached again. Nobody has changed anything on it. It guards the corridor, and the letter came through the front door. Step 4 costs one line on a second device, and the two lines must be kept in step by people who may not know of each other. And the separation costs something for honest guests too. Two colleagues in rooms four and five can't play against each other or share a printer, and nobody tells them why.

## Components, builds and tour

- **Categories:** room, corridor, front desk, thread, letter, rule in a frame, family door, basket of numbers.
- **Builds:** One ordinary network. Isolated, with an obliging router. Isolated, with a rule. Isolated with two communities.
- **Signature step:** `the-clerk-hands-it-back`
- **Question:** Isolated ports carry nothing from room to room. A guest reaches the next room all the same. How? A: through a broken switch. B: through the router at the exit, which hands it back. C: through the wall socket. Answer: B.

## Tests that only this twin has

- The three figures add to 210 on every step.
- Every room can reach the exit on every step.
- The change at step 3 leaves the switch's settings as they were.
- A community of n rooms opens exactly n times n less 1, halved, ways.

## Open questions

- Dell's own text was read for the small N1100. The chapter for OS10 should be read before building, above all on what happens with a pair of joined switches.
- Would a router of today hand the letter back without being told to? Many settings differ, and a drawing of step 3 should name the one it means.
- Does Wi-Fi in the same hotel keep its guests apart as well? It is another device with a rule of its own, and it would make a good build.
- Is the word promiscuous to be used? It is the real name, and the page can say once that it means a port open to all.
