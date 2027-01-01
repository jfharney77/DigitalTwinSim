# PowerEdge SR-IOV: gives a virtual machine a piece of the network card for itself, and ties it to the server that holds the card

- **Twin:** `DellSRIOV` · **Family:** server · **Status:** proposed
- **Nearest twin:** The spec for `DellNICPartitioning` makes four cards out of one for the host. `NvidiaMIG` cuts a graphics chip into slices. `DellVxRail` moves its guests about as it likes. This one is about a guest that gets something better and can no longer leave.

## The idea

A server has ten guests, virtual machines, and one network card. As a rule a clerk sits between them, a part of the host's software. Every packet goes over the clerk's desk. That costs processor time, and the more traffic there is, the more of the server works only for the clerk. So one can do without. The card pretends to be many small ones, and a guest gets one of them for its own. Its packets go straight to the card, and the clerk has nothing to do. That is fast and cheap. But a guest is worth so much because it isn't tied to anything. If the server has to be updated, all move to the next one while they are running, and nobody notices. A guest that holds a piece of real hardware in its hand can't do that. Under VMware it stays where it is until somebody switches it off. Nobody says so on the day on which it gets faster. It is noticed on the day of the next update.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| One network card can give several guests a small card each, and their packets no longer pass through the host. That saves processor time | read from Dell, summarised, for Windows Server ([article 000129905](https://dell.com/support/kbdoc/fr-tn/000129905/sr-iov-nettverk-i-o-forbedring-i-en-virtualisert-milj%C3%B8-i-windows-server-2012?lang=en)) |
| Under VMware such guests can't be moved while running, can't be suspended, have no snapshots and aren't started elsewhere after a failure | read from VMware, summarised ([vSphere 8.0](https://docs.vmware.com/en/VMware-vSphere/8.0/vsphere-networking/GUID-E8E8D7B2-FE67-4B4F-921F-C3D6D7223869.html)) |
| On VxRail they have to be switched off before a node can be updated | read from Dell, summarised ([article 000048938](https://www.dell.com/support/kbdoc/en-us/000048938/vxrail-single-root-i-o-virtualization-sr-iov-support)) |
| With Microsoft's Hyper-V they can move. If there is no free piece on the other side, the guest goes back to the slow way | read in article 000129905 |
| It has to be switched on in two places, for the whole server and at the port of the card | read in Dell's forum, in the accepted answer, for the R740 and R750, summarised ([thread](https://www.dell.com/community/en/conversations/poweredge-hardware-general/sr-iov-enablement-in-system-setup-for-r740r750/647f9cb5f4ccf8a8de0e0f9b)) |
| Ten guests, and six processor cores that the clerk keeps busy for them | illustrative |

**Added up:** Ten guests keep the clerk busy with six cores, 0.6 each. If four get a piece of the card, six guests and 3.6 cores are left. If all ten have one, it is none. And on the day of the update four or ten can't move.

## The picture

No address of a picture was seen. Use a drawing of a post office with a counter and private boxes. Do not copy anything.

## The map

A house with ten tenants is cut open. **On the ground floor sits a clerk at a counter, and all the post goes over it.** In front of the clerk lies a heap, and behind them a big part of the house's engine turns only for them. **Beside the counter is a wall with small doors, and behind each one is a private way straight to the street.** **Four tenants have a key to one, and the key is fastened to the wall with a chain.** The heap before the clerk gets smaller, and the engine turns for the tenants. Then a removal van stands at the door, because the house is to be painted. **Six tenants walk over into the next house with their cup of coffee in their hand, and don't spill a drop.** **Four are at the end of their chain.** In a second drawing, another builder has made the same wall in both houses, and there one key is given back and a new one handed out. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `moving-day`. **Ledger:** the ten guests on the day the server is to be updated: move while running, have to be switched off, stay and hold up the update. The total is 10 on every step.

| Step | What happens | Move / switched off / stay | Cores busy with their packets |
|---|---|---|---|
| 1 | All go through the clerk, under VMware | 10 / 0 / 0 | 6 |
| 2 | Four have a piece of the card | 6 / 4 / 0 | 3.6 |
| 3 | All ten have one, and nobody is allowed to switch any off | 0 / 0 / 10 | 0 |
| 4 | The same ten under Hyper-V, and the other server has ten pieces free | 10 / 0 / 0 | 0 |
| 5 | Under Hyper-V, and the other server has none free | 10 / 0 / 0 | 6 |

Step 2 makes the claim: nearly half of the clerk's work is saved, and four guests have to be switched off for an update that the other six don't feel. Step 3 is where it leads if nobody thinks of it. The server isn't updated. Steps 4 and 5 show that the chain belongs to the builder and not to the card, and that even without a chain there may be no door on the other side.

## Components, builds and tour

- **Categories:** tenant, clerk, heap, private door, key, chain, removal van, next house.
- **Builds:** VMware without. VMware with. Hyper-V with.
- **Signature step:** `at-the-end-of-the-chain`
- **Question:** A virtual machine under VMware gets a piece of the network card by SR-IOV. What does it lose? A: speed. B: the ability to move to another server while running. C: its address. Answer: B.

## Tests that only this twin has

- The three figures add to 10 on every step.
- A guest without a piece of the card can always move.
- The clerk's cores depend only on the guests that go through them.
- Under Hyper-V no guest is ever stuck, and some become slower.

## Open questions

- How many cores does the clerk really need? It depends on packets a second, and the six are made up.
- Newer versions of VMware and newer cards have other ways that let such guests move. Whether that holds on a Dell server wasn't read, and it would loosen the chain.
- How many pieces a card gives is fixed for each card. The build should name one and take its number.
