# Dell 100GbE to 4x25GbE breakout cable: joins four servers to one port, and to one plug that must not be pulled

- **Twin:** [`DellBreakoutCable100To25/`](../DellBreakoutCable100To25/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerSwitchS5232F` counts how many ports a fabric has, and `DellPowerSwitchS5224F` counts what is left when two switches are paired. Neither looks at the cable. This one shows what is shared when four links leave through a single plug.

## The idea

A switch port of 100 gigabits is too much for one ordinary server, which often has 25. So there is a cable that is thick at one end and has four thin ends at the other. The switch splits its port into four, and each server gets a port of its own, with its own speed and its own settings. From the servers' side nothing gives away that they share anything. It saves ports and plugs, and for that reason racks are often wired this way. Only the plug at the switch is not split. If one of the thin ends is pulled, one server is off the network. If the thick one is pulled, by mistake or because one of the four wires is damaged and the cable must be changed, four are off, and three of them had nothing wrong with them.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Copper, 2 metres, one 100 Gb/s plug and four 25 Gb/s plugs: $459.00 | read from Dell, summarised ([US shop, 470-ABQF](https://www.dell.com/en-us/shop/p/APD/470-ABQF/)), in a copy from 2026-11-30 |
| With optics built in, 10 metres: $1,407.60 | read from Dell, summarised ([US shop, 470-ACIJ](https://www.dell.com/en-us/shop/p/APD/470-ACIJ/)), in a copy from 2026-10-28 |
| Copper is also listed with 3 and 5 metres | the titles were read in Dell's shop addresses. Their pages were not read |
| Fits, among others, the S5212F, S5224F, S5448F, Z9264F, Z9432F and Z9864F switches | read on both shop pages |
| The switch must be told to split the port. "All breakout interfaces must have the same speed" | read from Dell, summarised ([article for SONiC](https://www.dell.com/support/kbdoc/en-in/000218535/c&)) |
| After the split, each part has a name of its own, such as Eth1/2/1 | read in the same article |
| A single damaged wire means changing the whole cable | inferred: both ends are fixed to it |
| Two switches, each server with a link to both | illustrative, but a usual way to build |

**Added up:** Four times 25 is 100, so nothing of the port is lost and nothing is shared in speed. The copper cable costs $114.75 for each server, the optical one $351.90. A switch with 32 ports of 100 Gb/s could feed 128 such links if every port may be split. One plug pulled is four links gone.

## The picture

Dell's address for the copper cable is `https://snpi.dell.com/snp/images/products/large/en-us~470-ABQF/470-ABQF.jpg`. The address comes from Dell's page; the picture was not looked at. Pair it with the cable in the middle of the drawing. Show it live from Dell (skill, step 8). Do not copy it.

## The map

At the top is a piece of the switch with one port, drawn large. **One thick plug sits in it, and inside it four strands can be seen, each in its own colour.** Below the plug the strands part and run to four servers. Each server has its own lamp in the colour of its strand. **A hand hovers over the thick plug, and all four lamps are joined to that hand by a thin dotted line.** A second hand hovers over one of the thin plugs, and only one lamp is joined to it. **To the right stands the same switch once more, pale at first, with a second cable to the same four servers.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `plug`. **Ledger:** eight possible links, two for each of four servers: working, broken, not cabled. The total is 8 on every step.

| Step | What happens | Working / broken / not cabled | Servers on the network |
|---|---|---|---|
| 1 | One cable joins four servers to switch A | 4 / 0 / 4 | 4 |
| 2 | The thin plug at server 2 comes loose | 3 / 1 / 4 | 3 |
| 3 | Its wire is damaged. The whole cable has to come out | 0 / 4 / 4 | 0 |
| 4 | A new cable, and a second one to switch B | 8 / 0 / 0 | 4 |
| 5 | The cable at switch A is changed once more | 4 / 4 / 0 | 4 |

Step 3 makes the claim: one damaged strand was the trouble of one server, and the repair is the trouble of four. Step 5 is the way out, and it has its price: a second cable and a port on a second switch. In step 4 the servers have twice the links they need, and that looks like waste until the day of step 5.

## Components, builds and tour

- **Categories:** thick plug, strands, thin plugs, port, split setting, server card, second switch, spare cable, length.
- **Builds:** Four servers beside the switch on 2 metres of copper. A rack at the end of the row on 10 metres of optical cable. Eight servers on two cables and two switches, crossed so that no server hangs on one plug.
- **Signature step:** `one-plug-four-servers`
- **Question:** One of the four thin ends is damaged. What has to be done? A: only that end is changed. B: the whole cable is changed, and four servers lose the link for that time. C: the switch must be replaced. Answer: B.

## Tests that only this twin has

- The three figures add to 8 on every step.
- Pulling a thin plug changes one link, and pulling a thick one always four.
- The four links of one cable have the same speed on every step.
- With two cables to two switches, no single plug takes a server off the network.

## Open questions

- Which ports may be split? On some switches ports are split only in groups, or a neighbouring port is switched off. The guide of the switch chosen for the build decides, and 128 links from 32 ports holds only if there is no such rule.
- Does splitting a port interrupt what runs on it? Dell's article says that the change is made while the switch runs, and says nothing about the port itself.
- Do the longer copper cables need error correction switched on? This is so for some 25 Gb/s cables. It was not looked up for these.
