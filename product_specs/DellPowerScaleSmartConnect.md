# PowerScale SmartConnect: sends every caller to a different door under one name, and four nodes need twelve doors to fail gently

- **Twin:** [`DellPowerScaleSmartConnect/`](../DellPowerScaleSmartConnect/README.md) · **Family:** storage · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerScale` shows files spread over the nodes, so that it doesn't matter which one is asked. This one is about who is asked. The spec for `DellSmartFabricStorageSoftware` gives sixty servers one address, and here one name stands for many addresses.

## The idea

A storage cluster has four nodes, and each can serve all the files. The users know one name for it. When a computer asks where that name lives, the cluster itself answers, and it tells each one something else: the first gets node one, the next node two, and so on. Six hundred callers spread out by themselves, 150 on each. The interesting part begins when a node dies. Its address moves to another node, and the callers go with it. If every node has one address, all 150 land on the same neighbour, which now carries twice its load, while the other two notice nothing. So each node is given three addresses, though one would do. Then the dead node leaves three small groups behind, and each goes somewhere else. It looks like waste, and it is only of use on a bad day.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The cluster answers the question for the name itself and picks an address for each caller | read from Dell, summarised ([paper on the network](https://www.dell.com/en-us/infohub/articles/dell-powerscale-network-design-considerations)), in a copy from 2026-12-28 |
| Addresses can be fixed to a node or movable. A movable one goes to another node when its own fails | read in the same paper |
| Dell's example: four nodes with 150 clients each. With one address for a node, one neighbour gets 300. With three, each of the others gets 200 | read in the same paper |
| The number of addresses in the example is the number of nodes times one less. Dell says that this isn't a rule for every cluster | read in the same paper |
| Movable addresses suit NFS. With SMB, the sharing used by Windows, a move breaks the session, which can hurt whoever is writing | read in the same paper |
| Some computers ask for the name only once and then stay with the address | read in the same paper |
| Four ways to choose: in turn, by number of connections, by traffic, by processor load. In turn is the default | read from Dell, summarised ([article on the policies](https://www.dell.com/support/kbdoc/en-lt/000008416/onefs-how-smartconnect-connection-policies-distribute-client-connections?lang=en)) |
| Existing connections are not spread anew when a node comes back | read in the same article, about the choice in turn. How movable addresses go home was not read |
| 60 of the 600 use Windows and have a file open | illustrative |

**Added up:** 4 times 150 are 600. 4 times 3 are 12 addresses, so 50 callers on each. If a node fails, three groups of 50 move, and 150 and 50 make 200. With one address it is 150 and 150, so 300. That is half as much again as 200.

## The picture

No address of a picture was seen for this software. Use the picture of the cluster from the `DellPowerScale` twin and a drawing of the doors. Do not copy anything.

## The map

**A long house with four rooms, and over the entrance one single name. In front of it stands a doorman, who gives each arriving person a slip with a number.** **On the front of the house are twelve narrow doors, three for each room, each with a number.** Behind the rooms lies one common store that all four can reach. **When a room is dark, its three doors slide along the wall and settle in front of the three others, one each.** Beside the house stands a second, smaller one with only four doors, for comparison. Over each room hangs a counter. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `answer`. **Ledger:** the 600 callers: on node one, two, three, four. The total is 600 on every step.

| Step | What happens | One / two / three / four | Addresses on each living node |
|---|---|---|---|
| 1 | All have asked for the same name. Each node has one address | 150 / 150 / 150 / 150 | 1 |
| 2 | Node four fails, and its one address goes to node one | 300 / 150 / 150 / 0 | 2, 1, 1 |
| 3 | The node is repaired, and each is given three addresses | 150 / 150 / 150 / 150 | 3 |
| 4 | Node four fails again. Its three addresses go three ways | 200 / 200 / 200 / 0 | 4 |
| 5 | It comes back, and its addresses go home | 150 / 150 / 150 / 150 | 3 |

Step 4 makes the claim: the same failure as in step 2, and nobody is standing in a crowd. The cost is in the moves themselves. Of the 150 who changed doors, about 15 were writing with Windows, and for them the line broke off, once in step 4 and once more in step 5.

## Components, builds and tour

- **Categories:** nodes, addresses, name, service address, name server, fixed pool, movable pool, clients with NFS, clients with SMB, policy.
- **Builds:** Four nodes with one address each. The same with three. Two pools side by side, a movable one for NFS and a fixed one for Windows, as the paper suggests.
- **Signature step:** `three-ways-and-not-one`
- **Question:** Four nodes with three addresses each. One fails. How much more has each of the others to do? A: a third more. B: twice as much. C: nothing. Answer: A.

## Tests that only this twin has

- The four figures add to 600 on every step.
- The number of addresses never changes when a node fails, only where they are.
- In a fixed pool no address ever moves, and its callers wait.
- With three addresses for each of four nodes, no node ever has more than 200 callers after one failure.

## Open questions

- Do the addresses go home by themselves when the node is back, or does somebody have to order it? Step 5 assumes that they do.
- How many seconds pass until an address has moved? No figure was read, and the callers feel exactly that.
- What do the callers see who asked only once, years ago? They are the reason why a new policy changes so little at first.
