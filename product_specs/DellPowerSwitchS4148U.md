# PowerSwitch S4148U-ON: has 24 sockets that can belong to either of two networks, and the choice costs a restart

- **Twin:** `DellPowerSwitchS4148U` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellConnectrixDS7710B` is a switch for Fibre Channel only, and `DellPowerSwitchS5224F` one for Ethernet only. The spec for `DellNetworkingMXG610s` hides a storage switch from its network. This one is both kinds, and nobody has to know at the order how much of each.

## The idea

Servers have two networks, one for everything and one for storage, and usually two kinds of switch. Whoever buys today has to know how many ports of each kind will be needed in five years. Nobody does. Half the ports of this switch are undecided. The same socket takes a plug for Ethernet or one for Fibre Channel, and a line in the settings says what it is. So a company can leave its old storage network step by step, and the ports move over with it. It is less free than it sounds. The sockets change in groups of four. At the higher speed of Fibre Channel only two of the four can be used, and two stay dark.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 24 sockets for 10 Gb Ethernet, 24 that can be either (10 Gb Ethernet, or 8 or 16 Gb Fibre Channel), 2 for 40 Gb Ethernet and 4 large ones that can be either | read in Dell's spec sheet at a reseller, summarised ([spec sheet](https://www.netsolutionworks.com/datasheets/dell-networking-s4100-series-spec-sheet.pdf)) |
| 300 W in normal use, 460 W at most | read in the same sheet |
| The settings come as ready-made profiles. The first makes the 24 sockets Fibre Channel, with two ports of 16 Gb in each group. The second makes them Ethernet. In all of them 8 Gb can be used on all 24 | read in Dell's guide for OS10 at a manuals site, summarised ([page 83](https://www.manualowl.com/m/Dell/S4148U-ON/Manual/664893?page=83)) |
| Dell lists the switch among its 10 Gb models | read from Dell, summarised ([series page](https://www.dell.com/en-au/shop/povw/networking-s-series-10gbe), stored copy of 2026-11-22). The page asks to contact sales and does not say whether it can be ordered |
| The sheet gives the largest number of Fibre Channel ports as 28 in one place and 40 in another | read in the same sheet |
| Another profile takes effect only after a restart | from memory. To check with Dell before building |

**Added up:** 24 + 24 = 48 small sockets. Six groups of four with two ports in use each are 12, and 12 are dark.

## The picture

- **The series, stacked:** [Dell's series page](https://www.dell.com/en-au/shop/povw/networking-s-series-10gbe) has a picture whose name includes this model. Its full address was not seen.

The picture was not looked at. Pair the 24 sockets on the left, the 24 on the right and the six large ones. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The front of the switch, wide. **The 24 undecided sockets are framed in six groups of four, and each group is filled with the colour of its network.** At 16 Gb **every second socket in the group has a lid on it**. On the left leads a cable to the office, on the right one to the storage, and both end in the same box. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `either-or`. **Ledger:** the 48 small sockets: Ethernet, Fibre Channel, dark. The total is 48 on every step.

| Step | What happens | Ethernet / Fibre Channel / dark |
|---|---|---|
| 1 | The first profile, with storage at 16 Gb | 24 / 12 / 12 |
| 2 | The servers only need 8 Gb, and all sockets can be used | 24 / 24 / 0 |
| 3 | Three years later most storage has moved to Ethernet. One group is kept at 16 Gb for an old array | 44 / 2 / 2 |
| 4 | The old array goes as well. The second profile is chosen, and the switch starts again. For some minutes nobody is connected | 0 / 0 / 48 |
| 5 | It is back, and is an Ethernet switch like any other | 48 / 0 / 0 |

Steps 2, 3 and 5 make the claim together: one box, three divisions. Step 1 is the cost in sockets and step 4 the cost in minutes. A second switch beside it pays for the minutes.

## Components, builds and tour

- **Categories:** sockets of three kinds, groups, profiles, plugs for each network, speeds, uplinks, how it joins an existing storage network, the second switch, power supplies and fans.
- **Builds:** A hospital with a storage network from 2015 and a plan to be rid of it. A new hall with Ethernet only, for which a plain switch is cheaper.
- **Signature step:** `either-or-in-fours`
- **Question:** You need 14 ports of 16 Gb Fibre Channel on the small sockets. Does one switch do? A: yes, 24 are there. B: no, it has 12 at that speed. C: only without Ethernet. Answer: B.

## Tests that only this twin has

- Sockets add to 48 on every step.
- A group of four is never split between the two networks.
- At 16 Gb a group has two dark sockets, and at 8 Gb none.
- The right-hand 24 sockets are Ethernet in every profile.

## Open questions

- Whether it is still sold. It is from about 2018 (from memory), and its series has newer relatives without the undecided sockets.
- Whether single groups can be changed without a restart. Then step 3 is free and only step 4 costs minutes.
- Which side of the front holds the undecided sockets. The guide numbers them 1 to 24.
