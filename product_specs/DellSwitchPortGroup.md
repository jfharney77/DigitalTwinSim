# PowerSwitch port groups: give four neighboring sockets one speed between them, so making room for one old server turns three new ones away

- **Twin:** `DellSwitchPortGroup` · **Family:** network · **Status:** proposed
- **Nearest twin:** The spec for `DellPowerSwitchS4148U` also has sockets that change in fours, and its choice is between two kinds of network. `DellBreakoutCable100To25` makes four links of one port. `DellFECSetting` keeps a good cable dark over a recipe. Here four separate sockets with four separate servers have to agree on a speed.

## The idea

A switch has 48 sockets for servers, and they look like 48 separate things. Each has its own number, its own light and its own line in the settings. So when an old server arrives whose card can do only 10 gigabits, somebody puts its plug into the next free socket and tells that socket to run at 10. The switch refuses, and says that this speed isn't supported there. That is true and it misleads. The speed is supported. It just isn't a matter for one socket. Behind the front the sockets hang together in fours, and each four have a single speed. So the person finds the right command and sets the whole four to 10. The old server comes up. In the same second the three beside it, which were bought for 25, may go dark. Nobody has touched them. What the plan of the rack needed was to put old servers next to old ones, and nothing on the front of the switch says so.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| On switches of the S5200 series, sockets 1 to 48 belong to twelve groups of four. Each group has a mode, such as "Eth 25g-4x" or "Eth 10g-4x" | read from Dell, summarised ([article 000128222](https://www.dell.com/support/kbdoc/en-ly/000128222/dell-emc-networking-os10-s5200-s4148u-port-won-t-come-up-due-to-wrong-port-group-profile?lang=en)) |
| With the wrong mode a socket stays dark, though cable and plug are good and the socket isn't shut. Dell calls this working as designed | read in the same article |
| A customer who set one socket to 10 gigabits was told "Speed 10000 not supported on interface ethernet1/1/45". Setting the group solved it | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/networking-general/s5248f-on-link-to-servers-not-working/647f8e6bf4ccf8a8def4b879)) |
| Out of the box a group on the S5248F-ON is set to 25 gigabits | read in a copy of Dell's guide, summarised ([page](https://www.manualowl.com/m/Dell/S3048-ON/Manual/664849?page=46)) |
| On another Dell switch, the N2200 series, "All four SFP28 ports must be configured to operate at the same speed", and its screens don't enforce it | quoted from Dell ([article 000123662](https://www.dell.com/support/kbdoc/en-us/000123662/)) |
| Whether a 25-gigabit server goes dark or falls back to 10 when its group is changed | not known. It depends on the card and its setting. The trace takes cards that are fixed at 25 |
| 43 new servers and one old one | illustrative |

**Added up:** 48 sockets in fours are 12 groups. Group 11 holds sockets 41 to 44, and group 12 holds 45 to 48. With 43 new servers in a row, group 11 has three of them and one free socket, and group 12 is empty.

## The picture

No address of a picture was seen. Use a drawing of a street of houses in which every four share a cellar. Do not copy anything.

## The map

The front of a switch, drawn as a row of 48 small doors, each with a lamp over it. Above ground nothing joins them. **Below the floor the front is cut open, and there every four doors stand on one cellar with one wheel in it.** On the wheel are two marks, 25 and 10. **In the eleventh cellar three pipes lead to new servers and one to an old server, and all four hang on the same wheel.** The twelfth cellar is empty, and its wheel can be turned without anybody noticing. Beside the switch stands a person with a plug in one hand, in front of the first door without a cable. On the wall hangs the plan of the rack. It lists the doors and doesn't show the cellars. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-wheel-for-four`. **Ledger:** the 48 sockets: working, cabled and dark, free. The total is 48 on every step.

| Step | What happens | Working / dark / free | Speed of group 11 / group 12 |
|---|---|---|---|
| 1 | 43 new servers are in sockets 1 to 43 | 43 / 0 / 5 | 25 / 25 |
| 2 | An old server goes into the next free socket, 44, and can't be set to 10 by itself | 43 / 1 / 4 | 25 / 25 |
| 3 | The whole group is set to 10. The old one comes up, and its three neighbors go dark | 41 / 3 / 4 | 10 / 25 |
| 4 | Somebody turns it back and pulls the old server's plug | 43 / 0 / 5 | 25 / 25 |
| 5 | The old server goes into socket 45, and the empty group is set to 10 | 44 / 0 / 4 | 25 / 10 |

Step 3 makes the claim: one guest is let in, and three who lived there are put out. They were doing nothing wrong, and nothing was done to them by name. Step 5 puts it right, and its cost is easy to miss. Of the four free sockets only one is still of use to a new server. The other three are promised to old servers that may never come. One old machine has taken a twelfth of the front. Whoever has four of them pays no more for it than whoever has one.

## Components, builds and tour

- **Categories:** door, lamp, cellar, wheel, pipe, plan of the rack.
- **Builds:** All new. One old server beside three new ones. One old server in a group of its own. Four old servers in one group.
- **Signature step:** `one-old-guest-turns-three-away`
- **Question:** An old server runs at 10 gigabits, and its neighbors at 25. Where should its plug go? A: into the next free socket. B: into a group of four that is empty or holds only old servers. C: into any socket, because each has its own speed. Answer: B.

## Tests that only this twin has

- The three figures add to 48 on every step.
- All four sockets of a group have the same speed on every step.
- A server lights up only when its speed is the speed of its group.
- The change at step 3 names a group and no socket, and it changes four.

## Open questions

- What does a 25-gigabit card do when its group goes to 10? Some cards try lower speeds by themselves, and then step 3 slows three servers down and turns none of them off. Both are worth showing, and somebody should try it.
- Does the newer switch software, SONiC, hold to the same fours on the same switch? Dell has an article about setting speeds there, and it wasn't read for this.
- Do the newest switches still have groups? The article also names larger models, where a group is a single cage.
- Can the plan of the rack warn of it? Dell's fabric manager draws cabling, and whether it knows the groups wasn't checked.
