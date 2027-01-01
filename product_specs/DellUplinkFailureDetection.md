# PowerSwitch Uplink Failure Detection: switches off healthy ports, because the way behind them is dead and the servers can't see it

- **Twin:** [`DellUplinkFailureDetection/`](../DellUplinkFailureDetection/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerSwitchS5448F` lets one switch of a pair be restarted without a server losing its connection. `PhysicsFabric` has the fault that looks healthy. Here one makes such a fault look worse on purpose.

## The idea

A server has two cables to two switches, so that one may fail. Its rule for that is simple. If the light on one cable goes out, it takes the other. But suppose the switch is well, and only its cable upwards has been pulled out. Then the light at the server stays on. The server sends everything there, and it ends in a room without an exit. It has a second way, in perfect order, and doesn't use it, because nothing tells it to. This function makes the switch honest. It keeps an eye on the way up, and when that is dead it puts out the lights on the way down as well. It breaks forty good connections so that one bad one can be seen. That is right as long as there is another way. If the second switch has the same trouble, it does it too, and then the forty servers can't even talk to each other any more, though nothing between them was broken.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Without it, servers below usually don't notice that a switch has lost its way up, since their own link stays up | read in Dell's guide to OS10 at a manuals site, summarised ([page 1071](https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591955?page=1071)) |
| Ports are put into a group, some as the way up and some as the way down. If all of the first go, all of the second are turned off | read in the same guide |
| If only some of the ways up fail, a set number of the ways down can be turned off | read in the same guide |
| The ports can come back by themselves when the way up returns | read in the same guide |
| On Dell's older switch system, there were up to 16 groups and none at the start, and by default no port was turned off | read from Dell, summarised ([article how10716](https://www.dell.com/support/article/how10716)) |
| Meant to go with servers that have two network ports working as a team | read in [an older manual](https://www.manualslib.com/manual/1190661/Dell-S4820t.html?page=1017) |
| Two switches side by side that don't share their ways up. Forty servers, half of them using each | illustrative |

**Added up:** Without the function, a dead way up on one switch cuts off the 20 servers that happen to use it. With it, 40 ports are turned off, and all 40 servers go by the other switch. So 40 good ports are the price for 20 servers.

## The picture

No address of a picture was seen. Use a drawing of two houses with a bridge each. Do not copy anything.

## The map

Below stands a row of servers, and above it two switches. **From each server two lines go up, one to each switch, and at each end is a small green light.** From each switch a thick line leads to the world. **The thick line on the left is cut. The small green lights below it are still on, and parcels pile up inside the switch.** In a second picture beside it the switch has put out all its own lights, and the parcels go to the right. **In a third, both thick lines are cut, and both switches are dark.** Between two servers standing next to each other a parcel lies on the floor. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `honest`. **Ledger:** 40 servers: reach the world, send into a dead end, no light at all. The total is 40 on every step.

| Step | What happens | Reach the world / dead end / no light | Healthy ports turned off |
|---|---|---|---|
| 1 | Both switches have their way up | 40 / 0 / 0 | 0 |
| 2 | The left one loses it, without the function | 20 / 20 / 0 | 0 |
| 3 | The same with the function | 40 / 0 / 0 | 40 |
| 4 | The right one loses it as well | 0 / 0 / 40 | 80 |
| 5 | The left one's way up is back, and its ports come on by themselves | 40 / 0 / 0 | 40 |

Step 3 makes the claim: 40 ports are turned off, and because of it nobody is cut off. Step 4 is the cost. Without the function the servers would at least still reach each other.

## Components, builds and tour

- **Categories:** ways up, ways down, group, lights, server with two ports, second switch, coming back, partial loss.
- **Builds:** Two single switches with a server team. A pair of switches joined by VLT, which can pass traffic across to each other. A server with only one cable, for which this is no good at all.
- **Signature step:** `forty-lights-out-on-purpose`
- **Question:** A switch has lost its only connection upwards. Why does it now turn off the ports to its servers, which work perfectly? A: to save power. B: so that the servers take their other cable. C: to protect itself from attack. Answer: B.

## Tests that only this twin has

- The three figures add to 40 on every step.
- With the function on, no server ever sends into a dead end.
- Ports are only turned off when the last way up in their group is gone, unless a number has been set for less.
- A server with one cable is never better off with the function than without.

## Open questions

- If only part of the ways up is lost, one source says that a number of ports is turned off, and another that nothing is until all are gone. The two are about different versions, and the twin has to choose one.
- Do people still need it with a pair joined by VLT? There the healthy neighbour can take the traffic, and turning off ports may be the worse choice.
- How long does it wait before it turns the ports off? A way up that flickers would otherwise make forty servers flicker along.
