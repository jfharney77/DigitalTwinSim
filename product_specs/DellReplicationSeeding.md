# Seeding a Data Domain copy: sends the first hundred terabytes by truck, because the line would need three months for what the truck does in two days

- **Twin:** `DellReplicationSeeding` · **Family:** storage · **Status:** proposed
- **Nearest twin:** `DellDataDomainLowBandwidth` squeezes what goes over a thin line. `DellDataDomainCloudTier` moves old backups up into the cloud. The spec for `DellDataDomainStaleReplication` waits for a site that was sold. In all of these the line is given. Here one leaves it out once, and only the first time.

## The idea

A company wants a copy of its backups in another town. Each night very little changes, and for that the line between the two is wide enough. So everything seems well planned. But on the first day the vault in the other town is empty, and a copy of changes is worth nothing without the thing that changed. Everything has to go over, once. At the speed of the line that takes three months. During those three months there is no copy, the line is full, and the work of each day comes on top. So one turns it round. The new vault isn't delivered to the other town at all at first. It is put beside the old one, with a short cable between, and a day later it is full. Then it is switched off, packed, and driven there. When it arrives it is three days behind, and three days are something the line can manage.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The first run of such a copy takes over all data and all snapshots from the source | read from Dell, summarised ([article 000010875](https://www.dell.com/support/kbdoc/en-us/000010875)) |
| After that, the two go on from the last point they have in common, and only what changed since is sent | read in the same article |
| Somebody asked how to fill a second vault at home and then move it. One answer was that this works. Another was that the copy needn't be broken off: switch it off before the move, and give the name its new address afterwards | read in Dell's forum, summarised ([thread](https://www.dell.com/community/Data-Domain/DD2500-Replication-Seeding/m-p/7174780/highlight/true)) |
| Somebody with 15 TB and a slow line got the advice to send a third vault as a carrier. It failed at first, because the two had no snapshot in common | read in Dell's forum, summarised ([thread](https://www.dell.com/community/Data-Domain/DD-Replication-over-WAN-How-to-make-initial-synchronization/td-p/7036013)) |
| A line of 100 Mb/s, 100 TB at the start and 0.4 TB of new data a day | illustrative |
| That the data on the truck should be encrypted | from memory, as ordinary care |

**Added up:** 100 Mb/s are 12.5 MB/s and 1.08 TB a day, so 100 TB take 93 days. A cable of 10 Gb/s in the same room is a hundred times as fast, and needs a day. In three days 1.2 TB of new data gather. The line takes off 1.08 a day while 0.4 come on top, so 0.68 a day, and is level after not quite two days.

## The picture

No address of a picture was seen. Use a drawing of a filled barrel on a cart beside a garden hose. Do not copy anything.

## The map

Two houses far apart, with a thin hose between them. In the left one stands a large barrel, full to the brim. **Beside it stands a second, equally large, and a short thick pipe joins the two.** Through the pipe it gushes. **Above the hose hangs a calendar with three months crossed out in pencil, and above the pipe one with a single day.** In the yard a cart is waiting. **On the road between the houses drives the cart with the barrel on it, and its lid is sealed.** In the meantime it drips into the first barrel without a pause, and a small mark shows how much has come since the cart left. In the right-hand house there is an empty place on the floor, and beside it the end of the hose is ready. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `by-cart-the-first-time`. **Ledger:** the 100 TB that were there on the first day: in the other town, in the second vault and not there yet, only in the first vault. The total is 100 on every step.

| Step | What happens | There / second vault / only here | Days so far / new data waiting |
|---|---|---|---|
| 1 | Both vaults stand in the same room. By line it would take 93 days | 0 / 0 / 100 | 0 / 0 TB |
| 2 | The short cable has done its work | 0 / 100 / 0 | 1 / 0.4 TB |
| 3 | The second one is on the road, switched off and sealed | 0 / 100 / 0 | 2 / 0.8 TB |
| 4 | It stands in the other town and has its new address | 100 / 0 / 0 | 3 / 1.2 TB |
| 5 | The line has brought over what came in the meantime | 100 / 0 / 0 | 5 / none |

Step 4 makes the claim: a hundred terabytes have travelled at the speed of a truck, and that was thirty times faster than the line. Nothing about the line has changed, and from now on it is enough. Step 3 is the price. For two days there is a complete copy of the company's memory on a loading area, and a hard brake is a danger to spinning disks. It also takes somebody at each end, a vehicle and a plan for the address. And it works only if nobody, after the move, starts the copy from the beginning again. One wrong word in the setup, and the three months begin.

## Components, builds and tour

- **Categories:** barrel, short pipe, hose, calendar, cart, seal, road, empty place.
- **Builds:** Everything over the line. Filled at home and driven. A third vault as a carrier. Driven and then started from scratch by mistake.
- **Signature step:** `faster-than-the-line`
- **Question:** A line is wide enough for each night's changes. Why does one still drive the new vault over by truck? A: because the line is insecure. B: because the first copy is everything, and that would take the line months. C: because vaults mustn't be switched on empty. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- Once the two have a point in common, only changes cross the line.
- With a line a hundred times as fast, the truck is slower.
- New data never goes missing during the drive. It waits at home.

## Open questions

- Does Dell describe this way in a document of its own? Two forum threads were read, and both are old. An official page should be found before building.
- What has to be done about the address and the name after the move? The two answers in the thread differ a little, and the newer software may differ from both.
- Dell surely has rules for moving a filled vault. Some makers want the disks taken out and packed by themselves. That wasn't read and matters for step 3.
- How much of the 100 TB would go over the line at all after the repeated pieces are left out? The 100 are meant as what is really stored. The page should say so.
