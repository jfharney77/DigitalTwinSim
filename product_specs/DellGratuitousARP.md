# PowerScale moving addresses: the storage calls out that an address has a new door, and a careful network takes the unasked call for a trick

- **Twin:** `DellGratuitousARP` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellPowerScaleSmartConnect` counts who goes where when a node fails, and takes it for granted that they find the way. The spec for `DellDHCPSnooping` turns away false answers. The spec for `DellVRRP` has one switch play the part of another. This one is about a true message that looks like a false one.

## The idea

Four storage nodes, and each has addresses that the computers know. If one node is restarted, its addresses move to another, and work is supposed to go on after a hiccup. But a computer in the same network doesn't send to an address. It sends to a door, and which door belongs to which address it wrote down some time ago. So the node that takes over calls out to everybody: this address now lives with me. Nobody has asked for that. It is called out unasked, and it is right. Only, a thief would do just the same. Whoever wants to read along in a network calls out that somebody else's address now lives with them. So there are networks that are set up to be careful and don't pass on such a call, or don't believe it. Then the address has moved, the node is ready, everything in the storage is green, and fifty computers go on knocking at the old door, where nobody is in. They don't even know that there was a call.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| After a restart one by one, some computers in the same network could no longer reach addresses that had moved, and not even ping them | read from Dell, summarised ([article 000056945](https://www.dell.com/support/kbdoc/en-au/000056945/powerscale&)) |
| The node had sent its calls. Neither the other nodes nor the computers had received them, and the old entry stayed | read in the same article |
| "The cause is that ARP broadcasts are either dropped or blocked at the network level." | quoted from the same article |
| In the meantime it helps to delete the old entry on the computer with `arp -d`. It then asks for itself | read in the same article, summarised |
| With Cisco's ACI networks four settings have to be changed together, or it doesn't work. One of them passes the calls on, and another stops the network from taking a moved address for a rogue | read from Dell, summarised ([article 000028116](https://www.dell.com/support/kbdoc/en-us/000028116)) |
| That false calls of this kind are an old trick for reading along | from memory |
| That an old entry goes by itself after a while | from memory. How long it takes depends on the system |
| 50 computers, and how many have found the way after some minutes | illustrative |

**Added up:** one address, and 50 computers that use it. If the call gets through, all 50 find the new door at once. If not, 0 do. After some minutes 20 have asked again by themselves and 12 have had their entry deleted by hand, and 18 still knock.

## The picture

No address of a picture was seen. Use a drawing of a street with a town crier. Do not copy anything.

## The map

A street with four doors, and above door two the sign "moved". **At door three somebody leans out of the window and calls with both hands to their mouth: "number 12 is here now!"** Across the street is a wall with a gate, and in the gate stands a guard. **The guard holds up a hand, and the words of the call hang in the air on this side of the wall like a banner that has got stuck.** On the other side there are fifty letter carriers, and each has a small notebook. **In the notebooks it says "number 12, door two", and a long queue stands in front of door two and knocks.** A few at the back have torn out the page and are asking the way again. Beside the guard lies a picture of a thief, who also leans out of a window and also calls. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `nobody-asked`. **Ledger:** the 50 computers that use one address: at the right door by themselves, at the right door after help, at the old door. The total is 50 on every step.

| Step | What happens | By themselves / after help / at the old door | The storage shows |
|---|---|---|---|
| 1 | The address is at home on node two | 50 / 0 / 0 | green |
| 2 | Node two restarts, the address moves, and the call is held back | 0 / 0 / 50 | green |
| 3 | After some minutes 20 have asked again, and the help desk has been to 12 | 20 / 12 / 18 | green |
| 4 | The network is told to let such calls through | 50 / 0 / 0 | green |
| 5 | The next restart, and the address moves again | 50 / 0 / 0 | green |

Step 2 makes the claim: the storage has done everything right, and nobody can reach it. The last column shows why the search begins in the wrong place. Step 4 has its price. From now on the network also passes on the call of somebody who is lying. One can fence it in, so that calls are believed only on the cables where storage is plugged in, and somebody has to do that, and to remember it when a cable moves.

## Components, builds and tour

- **Categories:** door, sign, caller at the window, guard, notebook, queue, picture of the thief.
- **Builds:** A network that passes everything on. One that holds such calls back. One that believes them only from certain cables. Computers in another network, behind a router.
- **Signature step:** `the-call-stops-at-the-gate`
- **Question:** During an update of a PowerScale some computers can't reach the storage for a while, though the address has long moved to another node. What is the likeliest reason? A: the files are locked. B: the network didn't pass on the news that the address has moved. C: the new node is full. Answer: B.

## Tests that only this twin has

- The three figures add to 50 on every step.
- The storage sends its call on every move, whether it arrives or not.
- A computer whose old entry is gone always finds the right door.
- When the call gets through, nobody stands at the old door.

## Open questions

- What does it look like on Dell's own switches? Both articles speak of networks in general or of Cisco's. OS10 has a check on such calls too, and it should be read before this is called a PowerSwitch twin. If it behaves otherwise, the family has to be storage.
- What of computers that reach the storage through a router? Then only the router has an entry, and one stale line would stop all of them at once.
- How long does an entry last in Windows and Linux when it is in use? Step 3 depends on it.
- Does the storage call only once or several times? If it repeats the call, a short blockage does no harm.
