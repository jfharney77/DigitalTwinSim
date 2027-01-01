# PowerEdge USB port lock: shuts out a stranger's stick, and the repairer's laptop with it until the server is switched off

- **Twin:** `DellFrontUSBPorts` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellIDRAC` names the port for a laptop on the front of a server as one of its doors. The spec for `DellIDRACSharedPort` is about a door that goes with the network card. The spec for `DellIDRACLockdown` stops people from changing settings. The spec for `DellServerIDLight` is about finding the machine. This one is about two different guests at the same door.

## The idea

A server has USB sockets on the front. Whoever stands before it can plug in a stick or a keyboard, and where a rack stands in a corridor or a shop that is a worry. So the sockets can be switched off in the start-up settings. That is quickly done, and it is right. Only, on the same front there is another socket, small, with a spanner beside it. Through it somebody can connect a laptop directly to the chip that manages the server, without any network. It is meant for the night on which the network is down and nobody can get at the server from afar. In two of the settings that shut the sockets, this one goes dark as well while the server is running. It comes back when the server is off. So the emergency door can be opened, on condition that one first does the thing one came to avoid.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A setting called User Accessible USB Ports has the values all on, only the back ones on, all off, and all off (dynamic). All on is the default | read from Dell's guide for the T550, summarised ([page 14](https://www.manualowl.com/m/Dell/PowerEdge-T550/Manual/653058?page=14)), in a copy |
| With "all off" and with "only back ports on", iDRAC Direct works only while the server is switched off, and stops working when it is on | read from Dell, summarised ([article 000434735](https://www.dell.com/support/kbdoc/ar-qa/000434735/poweredge-settings-that-disable-idrac-direct)). It is about servers with iDRAC10 |
| With "all off (dynamic)" a further choice appears, to enable the front ports only. If that is on, iDRAC Direct works in every state | read in the same article |
| That further choice turns the front ports on or off while the operating system is running | read in the T550 guide |
| iDRAC Direct needs no network and no extra licence. The laptop opens the address 169.254.0.3 | read from Dell, summarised ([article 000130077](https://www.dell.com/support/kbdoc/en-qa/000130077)) |
| Dell calls it a way in for emergencies, and it asks for a name and a password like any other | read from Dell, summarised ([article on iDRAC10](https://www.dell.com/en-us/infohub/articles/idrac10-direct-usb-access-for-full-poweredge-server-control)) |
| That the further choice opens the door to the stick again, along with the one for the laptop | inferred from the third and fourth rows |
| Twelve servers in a rack that visitors can reach | illustrative |

**Added up:** 12 servers. With everything on, a laptop can reach 12 of them and a stick as well. With "all off" a laptop can reach 0 of 12 that are running, and each one that is switched off.

## The picture

No address of a picture was seen. Use a drawing of a server's front with three sockets. Do not copy anything.

## The map

The front of a server is a house front with a wide door and a narrow one. **Through the wide one anybody can hand something in.** **The narrow one has a spanner on it and leads to a small room where the caretaker sits, and that room has its own light.** A lever hangs in the cellar. **If it is pulled, a shutter comes down over both doors.** In the street stand two people, one with a stick in their hand and one with a laptop and a pass. The telephone line to the caretaker hangs in pieces. In all the windows the light is on, and people are working. **Only if the whole house goes dark does the shutter over the narrow door go up.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `two-guests-one-shutter`. **Ledger:** the 12 servers: front ports open, only the narrow door open, everything at the front shut. The total is 12 on every step.

| Step | What happens | Open / only for iDRAC / shut | Servers switched off to get in |
|---|---|---|---|
| 1 | As delivered, everything is on | 12 / 0 / 0 | 0 |
| 2 | "All off" is set on all twelve | 0 / 0 / 12 | 0 |
| 3 | The network for managing them fails, and somebody stands there with a laptop | 0 / 0 / 12 | 0 |
| 4 | One server is switched off, and its narrow door answers | 0 / 1 / 11 | 1 |
| 5 | The other way: one server is set to "dynamic" with its front ports on, before the work | 1 / 0 / 11 | 0 |

Step 3 makes the claim: twelve servers are running and twelve caretakers are awake, and the person who is allowed in can't reach any of them from the front. Step 5 needs somebody who thinks of it beforehand, while the network is still there. Its cost is that on this one server the door is open to the stick again. In a room with a lock on it, step 1 is the sensible choice, and the lock is on the room.

## Components, builds and tour

- **Categories:** wide door, narrow door, shutter, lever, caretaker, stick, laptop, telephone line.
- **Builds:** All on. Only the back ones on. All off. All off (dynamic), with the front on.
- **Signature step:** `the-helper-needs-the-lights-out`
- **Question:** A server with iDRAC10 is set to "all ports off", it is running, and the network is down. You plug a laptop into the port with the spanner. What happens? A: iDRAC answers. B: nothing, until the server is switched off. C: the server restarts. Answer: B.

## Tests that only this twin has

- The three figures add to 12 on every step.
- With "all off", the narrow door never opens on a server that is running.
- No setting in the model opens the narrow door on a running server and keeps the wide one shut, unless a source is found.
- The iDRAC's own switch for this port is a second condition, and both must allow it.

## Open questions

- Is it the same with iDRAC9? The article is about iDRAC10, and the meaning of the values was read in a guide for an older server.
- Is there a setting that keeps the narrow door alone? It is the obvious wish. None was found in the two pages.
- The guide says that a keyboard still works in certain ports during start-up, whatever the setting. Which ones? It limits how safe "all off" is.
- Can the front ports in "dynamic" be turned on from afar without a restart? The name suggests it, and it wasn't read. It would make step 5 much cheaper.
