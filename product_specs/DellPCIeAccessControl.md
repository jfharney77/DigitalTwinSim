# PowerEdge access control between cards: makes two neighbors write to each other by way of the head office, for safety and at a price

- **Twin:** `DellPCIeAccessControl` · **Family:** server · **Status:** proposed
- **Nearest twin:** `NvidiaConnectX8` sends data from one GPU to another without the processor. `DellPowerEdgeR760xa` has cards that sit at different processors. `DellFortZero` checks every request in a network. This one is inside one server, and it is about a short way that exists and is closed.

## The idea

In a server for AI the graphics card and the network card often sit side by side, on the same small crossing. What the one has worked out, the other should send away. The way from card to card is a hand's breadth. But there is a rule in the server which forbids neighbors to hand each other anything directly. Everything goes up to the processor first, is looked at there, and comes down again. The rule has a good reason. If several virtual machines share the server and each has a card of its own, no card should be able to reach into another's memory. Where strangers live in a house, one wants a porter. But in a server that does one large job for one owner there are no strangers. There the porter stops everybody and the same family waits. Dell says that the rule has to be off on such servers. Only, the switch for it is also the switch for the virtual machines.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The feature is called Access Control Services. It "enforces rules that prevent devices on the same PCIe bus from communicating directly." | quoted from Dell, summarised ([article 000491107](https://www.dell.com/support/kbdoc/en-mk/000491107/how-to-disable-acs-on-dell-poweredge-platforms?lang=en)) |
| Dell says it must be off on every PowerEdge that moves data between cards and network in this way | read in the same article |
| On servers of the 16th generation it follows the setting for virtualization. With that off, a virtual machine can no longer be given a card of its own | read in the same article |
| It can also be switched off from the running system by a script, and then it comes back with the next restart | read in the same article |
| With the rule off, related cards count as one group and are no longer separate | read in the same article |
| The traffic is redirected to the processor, and that can cause "a significant performance reduction or even a hang." Virtual machines need the rule | read at NVIDIA, summarised ([guide](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/troubleshooting/gpu_troubleshooting.html)) |
| Newer servers are to get a switch for this alone | read in a Dell paper, summarised ([paper](https://www.dell.com/en-us/infohub/articles/resolving-acs-disable-on-dell-poweredge-platforms)) |
| How much slower it gets | not known. Neither Dell nor NVIDIA gives a figure on these pages |
| 100 gigabytes and the way they are divided | illustrative |

**Added up:** of 100 GB, 60 take the long way and 40 the short one. On the long way each passes the same connection to the processor twice, once up and once down, so 60 GB make 120 GB of traffic there.

## The picture

No address of a picture was seen. Use a drawing of two offices on one corridor and a registry on the floor above. Do not copy anything.

## The map

A corridor with two doors side by side. Behind the left one sits the graphics card with a stack of finished pages, behind the right one the network card with a mailbag. **Between the rooms is a hatch, just large enough for the pages.** **A bar lies across it, and beside it a sign points to the stairs.** Upstairs sits the registry, which is the processor. Every page is carried up, stamped and carried down again into the next room. **On the stairs the same pages meet, some on their way up and some on their way down.** Further along the corridor are two more doors with other names on them, and for these the bar is meant. In the cellar is a lever for the bar. On the same lever hangs a second cord, and it opens and closes the rooms that are let to strangers. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `up-the-stairs-to-the-next-room`. **Ledger:** the 100 GB that the graphics card wants to send away: gone through the hatch, gone by the stairs, still to go. The total is 100 on every step.

| Step | What happens | Hatch / stairs / to go | Can a virtual machine have a card to itself? |
|---|---|---|---|
| 1 | The job is ready, and the server is set as it came | 0 / 0 / 100 | yes |
| 2 | Everything takes the stairs | 0 / 40 / 60 | yes |
| 3 | A script opens the bar in the running system | 30 / 40 / 30 | no |
| 4 | The server restarts for another reason, and the bar is back | 30 / 60 / 10 | yes |
| 5 | The lever in the start-up settings is thrown, and the bar stays open | 40 / 60 / 0 | no |

Step 2 makes the claim: the two cards are neighbors, and every byte has gone by way of the processor. Nothing is broken and no message appears. It is only slow, and people look for the reason in the network. Step 4 is the trap in the quick cure, for the script's work is forgotten at each restart. And the last column shows the price of the lasting one. Hatch and strangers don't go together. Whoever wants to run a large job by day and let the cards to others by night has to restart in between and remember which way the lever stands.

## Components, builds and tour

- **Categories:** room, hatch, bar, stairs, registry, page, mailbag, lever, second cord.
- **Builds:** As delivered. Opened by a script. Opened by the lever. Several virtual machines with a card each.
- **Signature step:** `neighbors-by-way-of-the-head-office`
- **Question:** A graphics card and a network card sit side by side, and their exchange is slow. No fault is shown. What should one look at first? A: the cable to the next building. B: whether a rule sends the traffic up to the processor. C: the color of the lamps. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- While the bar is down, nothing goes through the hatch.
- A script's change doesn't outlive a restart, and the lever's does.
- On no step are the bar open and a card safely let to a stranger.

## Open questions

- How large is the difference? The twin shows ways and no seconds, since no figure was read. Somebody with such a server could measure it in an afternoon.
- On servers with AMD processors the lever is locked by another setting, by Dell's article. That makes one more step, and the trace leaves it out.
- Which of Dell's newest servers already have the separate switch? With it the last column would change, and it should be a build then.
- Does a server for AI leave Dell's factory with the rule on? The article implies it, because it tells people to turn it off, and doesn't say so.
