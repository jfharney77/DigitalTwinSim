# Connectrix MDS-9396V: divides one box into networks that never meet, and moves a port to the other side without anyone touching a cable

- **Twin:** [`DellConnectrixMDS9396V/`](../DellConnectrixMDS9396V/README.md) · **Family:** network · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellConnectrixDCX7` decides who may talk to whom inside one network. `DellConnectrixDS7710B` keeps two networks apart by buying two switches. The spec for `DellConnectrixMDS9148V` is a sister switch and measures waiting. Here one switch behaves like several, and the border between them is a number on each port.

## The idea

The test department has a habit of breaking things. If its machines hang on the same storage network as production, a test server that keeps logging in and out disturbs everybody. So people buy a second switch for the testers. It has 48 ports, and they use 20. The production switch next to it is full. The free ports stand 30 centimetres away and are of no use, because they are in the wrong box. This switch has 96 ports, and each one belongs to exactly one network inside it, which Cisco calls a VSAN. Each of them has its own list of members, its own rules and its own upsets. When production needs eight more ports, somebody types eight numbers. No cable moves. The other side of it is that a wrong cable has become a wrong number, and that all the networks share one box.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 48 ports at the start, up to 96 in steps of 16, at 8, 16, 32 or 64 Gb/s, in 2 rack units | read from Cisco, summarised ([data sheet](https://www.cisco.com/c/en/us/products/collateral/storage-networking/mds-9300-series-multilayer-fabric-switches/nb-06-mds-9396v-64-gbps-96-port-fiber-ds-cte-en.html)) |
| Dell's sheet for it gives the same, with 420 W idle and 650 W with 96 optics at half load | read from Dell, summarised ([spec sheet](https://www.delltechnologies.com/asset/en-id/products/storage/technical-support/h19458-connectrix-mds-64g-switch-spec-sheet.pdf)) |
| VSANs are "hardware-based isolated environments", and each keeps its own services | read from the same Cisco sheet |
| A port belongs to one VSAN. Connections between switches can carry several | read from Cisco, summarised ([security paper](https://www.cisco.com/web/KR/products/pc/snp/iq/pdf/mds_security_whitepaper16.pdf), older than this switch) |
| Trouble in one is not passed to the others. Up to 256 on a switch | read from the same paper |
| The paper advises a VSAN of its own for unused ports, with everything forbidden | read from the same paper |
| A port moves when it is given another number. To take it out, you put it in another one, and Dell suggests number 1 | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/000019489/connectrix-cisco-mds-series-configuring-and-managing-vsans), September 2026) |
| Chosen devices can talk across the border if a licence is bought and a rule is written | read from both Cisco papers |
| How many ports each department has | illustrative |

**Added up:** 60 + 20 + 16 = 96. With two boxes of 48 and 60 ports for production, production alone would need both. In one box the 16 spare ports serve either side. Eight ports moved by typing make 68 + 20 + 8 = 96.

## The picture

No address of a picture was seen on Dell's [spec sheet](https://www.delltechnologies.com/asset/en-id/products/storage/technical-support/h19458-connectrix-mds-64g-switch-spec-sheet.pdf) through the tool. A front view would show 96 sockets, all alike, and that is worth saying: the border can't be seen on the metal. Use a drawing and colour the ports. Do not copy anything.

## The map

The front of the switch with 96 sockets in four groups. **Each socket has a colour: blue for production, orange for test, grey for parked. The colours don't follow the rows.** Behind the front there are two rooms with a wall between them, and in each a desk with its own list of members. No door is in the wall. **A hand at a keyboard changes a grey socket to blue, and the cable in it doesn't move.** At the back one pair of power supplies and one fan tray, shared by both rooms. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `divide`. **Ledger:** the 96 ports: production, test, parked. The total is 96 on every step. Beside it: ports in use that feel it when something goes wrong.

| Step | What happens | Production / test / parked | Ports that feel it |
|---|---|---|---|
| 1 | One network for all. A test server logs in and out all night | 80 / 0 / 16 | 80 |
| 2 | The box is divided. The same server does the same | 60 / 20 / 16 | 20 |
| 3 | Production grows by eight ports, by typing | 68 / 20 / 8 | 0 |
| 4 | A slip at the keyboard: a tester's port gets the number of production | 69 / 19 / 8 | 1 |
| 5 | The slip is put right. Then the whole box stops | 68 / 20 / 8 | 88 |

Step 3 makes the claim: the border moves and the cables stay. Step 4 shows how thin it is. The rules inside production still keep the stranger from the storage, if they forbid what isn't named. Step 5 is the cost. Two networks in one box go down together, so the second box for the second path is still needed.

## Components, builds and tour

- **Categories:** ports, optics, VSAN, list of members, rules inside it, parked ports, crossing with a licence, port licences, power, fans.
- **Builds:** A bank with production, test and backup in one pair of switches. A firm with 30 ports in all, which is better off with one network and good rules.
- **Signature step:** `the-border-is-a-number`
- **Question:** Production needs eight more ports, and the parked ones are next to the testers'. What has to be moved? A: eight cables. B: a wall in the rack. C: a number on eight ports. Answer: C.

## Tests that only this twin has

- The three figures add to 96 on every step.
- A port is never in two networks.
- An upset in one network never reaches a port of the other, unless the box itself is what fails.
- A move changes numbers and leaves the list of cables alone.

## Open questions

- Does this model carry as many as 256? The figure comes from an older paper for the whole family.
- What does a server notice when its port moves? It probably has to log in again. That was not read.
- How long is a port out of use during the move?
