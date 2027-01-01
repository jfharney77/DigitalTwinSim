# OneFS and the company directory: one node that restarted at the wrong moment knows nobody, while the other three let the same people in

- **Twin:** `DellOneFSDirectoryOutage` · **Family:** storage · **Status:** proposed
- **Nearest twin:** The spec for `DellOneFSClockSkew` turns everybody away because of the time. `DellPowerScaleAccessZones` decides which directory is asked. `DellPowerScaleSmartConnect` sends callers to the nodes in turn. This one is about nodes of one cluster that give different answers to the same person.

## The idea

A storage cluster of four boxes looks from outside like a single one. It keeps the files, and it doesn't keep the people. Who somebody is, it asks the company's directory, as a porter rings up head office. If the directory is away, nobody new gets in, and that is at least clear. It gets odd afterwards. Each box asks for itself. When it starts, it makes itself known to the directory once, and notes what the company's directory is. If one box happens to restart in the ten minutes in which the directory was away, it can go on without this note, and then it doesn't know anybody, even when the directory has long been back. The other three are fine. So a quarter of the people can't get to their files, and the colleague at the next desk can. They have the same rights, the same program and the same name for the storage. Whoever tries again is sent to the next box, and it works, and the fault is taken for a whim. And so it is reported last of all, and as something that has gone away by itself.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| When the directory shows as offline, people can't sign in to some or all nodes of the cluster. That can be now and then or altogether | read from Dell, summarised ([article 000055836](https://www.dell.com/support/kbdoc/en-id/000055836/isilon-onefs-smb-clients-are-unable-to-authenticate-or-connect-to-nodes-when-ad-domain-shows-offline)) |
| If a node restarts, or its sign-in service does, while no directory server can be reached, the mark of the company's domain can stay empty on this node, and signing in then fails there | read in the same article |
| `isi auth status` shows whether the directory counts as offline. `lwsm refresh lsass` on the node has it ask again | read in the same article |
| Restarting the sign-in service interrupts signing in on that node for up to a minute | read in the same article |
| It can also be the cables, wrong entries in the name service, or a second cluster with the same account | read in the same article |
| Very slow directory servers can also bring a single node to a halt for sign-ins. The waiting time is one minute by default | read from Dell, summarised ([article 000216978](https://www.dell.com/support/kbdoc/en-us/000216978/powerscale-onefs-delayed-responses-from-slow-dcs-to-nodes-may-result-in-intermittent-access-issues-to-the-cluster-over-smb)) |
| That each node asks for itself | inferred. Dell's commands are given for single nodes, and the fault can sit on one |
| That a new try usually reaches another node | inferred from how the cluster hands out addresses. It depends on the settings and on what the PC has remembered |
| 200 people, four nodes, and how many try again | illustrative |

**Added up:** 200 people on 4 nodes are 50 on each. One node knows nobody: 50 are turned away. If each of them tries once more and is sent to any of the four, one in four meets the same node again, which is about 12, and 38 get in.

## The picture

No address of a picture was seen. Use a drawing of a building with four equal doors. Do not copy anything.

## The map

A large building with four equal doors, and behind them a single hall full of shelves. **At each door sits a porter with a telephone, and all four lines lead to the same house in the distance.** On each porter's desk there should be a card with the address of that house. **On the third desk there is none, and this porter shakes their head at everybody.** In front of the building stands a fifth person who sends each newcomer to the next door. **At door three a man is turned away, and the same man goes in by door four with a wave.** In the distant house the light is on. On the wall hangs a clock, and ten minutes on it are marked in red. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `ask-at-the-other-door`. **Ledger:** the 200 people who want to sign in on a morning: let in at once, let in at the second try, turned away. The total is 200 on every step.

| Step | What happens | At once / second try / turned away | The directory |
|---|---|---|---|
| 1 | An ordinary morning | 200 / 0 / 0 | is there |
| 2 | A morning on which the directory is away | 0 / 0 / 200 | is away |
| 3 | It is back, but the third node restarted in between | 150 / 0 / 50 | is there |
| 4 | Those who were turned away try once more | 150 / 38 / 12 | is there |
| 5 | The third node is told to ask again | 200 / 0 / 0 | is there |

Step 3 makes the claim: the directory is there, the cluster is healthy, and a quarter of the people are strangers. Step 4 is why it takes so long to be found, because most of them help themselves. The command in step 5 takes a moment. What costs something is the question before it: somebody has to ask the people who report it which node they were on, and no PC shows that by itself.

## Components, builds and tour

- **Categories:** door, porter, telephone, card with the address, distant house, person who sends people on, hall with shelves.
- **Builds:** All four know the directory. The directory is away. One node restarted meanwhile. Two nodes restarted meanwhile.
- **Signature step:** `the-third-porter-has-no-card`
- **Question:** Some people can't get to the files on a PowerScale, and at the second try most of them can. The company's directory works. What is the likeliest reason? A: their passwords are about to run out. B: one node of the cluster has lost touch with the directory. C: the disks are full. Answer: B.

## Tests that only this twin has

- The three figures add to 200 on every step.
- The files are whole on every step.
- While only one node is out of touch, nobody is turned away by another node.
- The directory's coming back changes nothing on a node that has no mark of the domain.

## Open questions

- Does a node in this state find back by itself after a while? Dell gives a command for it, which speaks against it, and nothing says so plainly.
- What happens to people who were already signed in when the directory went away? The article doesn't say, and the trace therefore counts only new sign-ins.
- In which versions does it occur? The article names no range that was seen.
- How long do PCs remember the address they were given? If they keep it, the second try ends at the same door, and step 4 looks worse.
