# PowerSwitch native VLAN: puts everything that arrives without a label into one network, and each end of the cable decides alone which

- **Twin:** `DellNativeVLAN` · **Family:** network · **Status:** proposed
- **Nearest twin:** The spec for `DellVoiceVLAN` gives a phone's packets a label. The spec for `DellOS10AccessList` stops packets by a list. The spec for `DellSwitchMTU` has two ends that must agree on a size. This one has two ends that must agree on what silence means.

## The idea

One cable between two switches carries many networks. So that they don't get mixed up, each packet wears a label with the number of its network. But one network may travel without a label, for old devices that don't know any. It is called the native one. If a packet comes without a label, the switch says: that must be from number 1. That works as long as both ends mean the same number. If somebody changes it at one end, say to 20, then something odd happens. A packet from network 1 goes off without a label, as always. At the other end it counts as 20. It isn't lost, and no error is reported. It has simply arrived in another network. And back again it is the same the other way round. Two networks that were meant to be separate have a door between them, and it isn't written down anywhere, because each switch by itself is set correctly.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A trunk port carries the labelled packets of several networks. A packet that comes without a label counts as belonging to the native one | read from Dell, summarised, for the N series ([article 000104748](https://www.dell.com/support/kbdoc/en-us/000104748/switchport-modes-configureren-op-dell-emc-networking-n-series-switches?lang=en)) |
| By default that is number 1, on every trunk | read in the same article |
| On OS10 the number is set at the trunk with `switchport access vlan`, and the labelled ones with `switchport trunk allowed vlan` | read in the US military's security rules for OS10, summarised ([V-269971](https://stigviewer.com/stigs/dell_os10_switch_layer_2_switch/2024-12-11/finding/V-269971)), and the commands in Dell's own article ([000201923](https://www.dell.com/support/kbdoc/en-in/000201923/dell-emc-networking-os10-interface-trunk-mode-configuration)) |
| The rules demand that no device's port be in the native network. Otherwise somebody there can give a packet two labels. The first switch takes off the outer one, and the inner one takes it into another network | read in the same rules |
| That two ends with different numbers mix two networks without an error | from memory, and it follows from the first fact |
| That some switches warn of it | from memory. For OS10 it wasn't read |
| 1,000 packets on the cable, and how they are shared out | illustrative |

**Added up:** 800 packets have a label. 100 come from network 1 at the left end and 100 from network 20 at the right. If the left end takes no label for 1 and the right end takes it for 20, those 200 land in the wrong network, and the 800 in the right one.

## The picture

No address of a picture was seen. Use a drawing of two sorting offices and a railway wagon. Do not copy anything.

## The map

Two sorting offices stand left and right, and between them runs a wagon. **Most of the parcels in it have a coloured label, and in each office there is a shelf for each colour.** Some have none. **In each office a small sign hangs over the unloading ramp: "no label = ...", and behind it a number.** On the left it says 1. **On the right somebody climbs a ladder and changes the 1 into a 20.** At once the plain parcels go on to another shelf there. **Nobody looks up, and no lamp lights.** Between shelf 1 on the left and shelf 20 on the right a dotted line appears, and it runs both ways. In a corner sits somebody who sticks two labels on a parcel, one over the other. **Beside the ladder stands a crate with the number 999 on it, and it is empty.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `no-label-means`. **Ledger:** 1,000 packets on the cable, in both directions: into the right network, into a wrong one, into none. The total is 1,000 on every step.

| Step | What happens | Right / wrong / none | Error messages |
|---|---|---|---|
| 1 | Both ends say that no label means 1. Network 20 wears a label | 1,000 / 0 / 0 | 0 |
| 2 | At the right end it is changed to 20 | 800 / 200 / 0 | 0 |
| 3 | Both ends are set to 999, which nobody uses, and 1 and 20 both wear a label | 1,000 / 0 / 0 | 0 |
| 4 | The same, and an old device without labels sends 50 of the packets | 950 / 0 / 50 | 0 |
| 5 | Step 1 again, and somebody in network 1 sends one packet with two labels | 999 / 1 / 0 | 0 |

Step 2 makes the claim: a fifth of the packets arrive in a network to which they don't belong, and every switch is content. Step 3 is the usual remedy, and step 4 is its cost. Whatever has no label now lands in an empty crate, also what was honest and merely old. Step 5 is why the remedy is demanded even where both ends agree.

## Components, builds and tour

- **Categories:** parcel, label, shelf, sign, ladder, wagon, crate 999, double label.
- **Builds:** Two switches set alike. Two that differ. An old device on a trunk.
- **Signature step:** `one-sign-changed-two-networks-joined`
- **Question:** One end of a trunk takes unlabelled packets for VLAN 1, the other for VLAN 20. What happens to them? A: they are dropped. B: they change from one network to the other. C: the link goes down. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- A packet with one label never lands on a wrong shelf.
- With the same number at both ends, nothing without a label goes wrong either.
- The change at one end never changes anything about the other switch.

## Open questions

- Does OS10 notice the difference between the two ends and say so? Some switches of other makers do. If OS10 does as well, the column with the errors is wrong.
- Spanning tree also talks without a label and may block such a link by itself. `DellSpanningTree` is the place to look, and it must be settled before building, because it could end step 2 after a few seconds.
- The rule about the native network was read for the N series and in the military's rules. Dell's own guide to OS10 should be read for the same sentence.
