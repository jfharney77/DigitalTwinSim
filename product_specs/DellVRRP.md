# PowerSwitch VRRP: lets two switches share one address that belongs to neither, and asks only whether the other one is alive

- **Twin:** `DellVRRP` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellPowerSwitchS5448F` makes two switches look like one from below. The spec for `DellUplinkFailureDetection` turns off healthy ports because the way behind them is dead. The spec for `DellSpanningTree` elects a head for the cables. This one elects a doorkeeper.

## The idea

Every PC knows one address through which it gets out of its network, and only one. If the switch with that address fails, all stand before a closed door, although a second switch next to it could let them out. So the two invent a third one. It has an address and doesn't exist. One of the two plays it, and the other listens. Once a second the one who plays says: I am here. If that fails to come three times, the other puts on the coat and goes on playing. The PCs notice nothing, or a hiccup of three seconds. It is a neat trick, and it has a blind spot. "I am here" is a statement about the switch and not about its way out. If the line behind it is broken, it stands in the doorway, says each second that it is there, takes every packet and throws it away. The other one hears that all is well.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Two routers answer to one shared address. One is the primary and answers, and the backup takes over when it no longer hears the primary | read from Dell, summarised, for OS10 ([article 000223071](https://www.dell.com/support/kbdoc/en-mp/000223071/configuring-vrrp-on-dell-networking-smartfabric-os10)) |
| The primary speaks once a second. After three missed times a new choice is made | read from Dell, summarised, for Dell's SONiC ([article 000222069](https://www.dell.com/support/kbdoc/en-us/000222069/dell-networking-sonic-virtuel-router-redundansprotokol?lang=en)) |
| The one with the higher number wins. The default is 100 | read in the same article |
| If the stronger one comes back, it takes the address again at once. That is on by default and can be turned off | read from Dell, summarised ([article 000135491](https://www.dell.com/support/kbdoc/en-pr/000135491/dell-emc-networking-os10-how-configure-the-preempt-feature-in-vrrp-version-2-and-3?lang=en)), and in the SONiC article |
| A switch can watch its own way out and lower its number by 10 if that fails. This isn't on by default | read in the SONiC article |
| In a VLT pair both forward at the same time by default | read in article 000223071 |
| One minute, a failure at second 20, and a switch that needs ten seconds after its return until it knows its way | illustrative |

**Added up:** A minute has 60 seconds. If the first fails at second 20, three go by, and the second has the last 37. If it comes back at second 30 and takes the address at once without knowing the way, 10 more are lost, and 20 are left for it.

## The picture

No address of a picture was seen. Use a drawing of two doorkeepers and one coat. Do not copy anything.

## The map

A wall has two doors side by side, and beside each stands a doorkeeper. **Between them hangs one coat with one name on it, and everybody in the courtyard knows only the name.** **One of the two wears it and calls "I am here" each second, and the other counts along.** **When the calling stops, the other waits for three strokes, takes the coat and puts it on.** The people in the courtyard come to the coat and not to the face. A little later the first one returns. **They have the higher number on their cap and take the coat back at once, before they have even unlocked their own door.** On the far side of the wall two roads lead away. **The road behind the first door has collapsed, and the doorkeeper stands with their back to it and calls "I am here".** A small mirror hangs on the wall with which they could look behind them, and it is turned round. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `i-am-here`. **Ledger:** the 60 seconds of a minute, for a PC that wants to get out: through the first switch, through the second, not at all. The total is 60 on every step.

| Step | What happens | First / second / not at all | Who wears the coat at the end |
|---|---|---|---|
| 1 | All is well | 60 / 0 / 0 | the first |
| 2 | The first fails at second 20 | 20 / 37 / 3 | the second |
| 3 | The first comes back at second 30, takes the coat at once, and needs ten seconds to find its way | 20 / 30 / 10 | the first |
| 4 | It comes back, and taking back is turned off | 0 / 60 / 0 | the second |
| 5 | Both are well, and the line behind the first is broken | 0 / 0 / 60 | the first |

Step 2 makes the claim: three seconds, and nobody had to change anything. Step 3 is the odd one. The repair costs more than three times as much as the failure. Step 5 is the price of asking only whether somebody is alive. Nothing has failed in the eyes of either switch, and nobody gets out.

## Components, builds and tour

- **Categories:** coat, doorkeeper, call, three strokes, number on the cap, road, mirror.
- **Builds:** Plain. Without taking back. With the mirror turned the right way round.
- **Signature step:** `three-strokes-and-the-coat-changes`
- **Question:** Two switches share an address by VRRP. The line behind the first is cut, and the first runs on. What happens by default? A: the second takes over after three seconds. B: the first keeps the address, and the packets are lost. C: both answer. Answer: B.

## Tests that only this twin has

- The three figures add to 60 on every step.
- The coat is never worn by two at once in this trace.
- The second never takes the coat as long as it hears the call.
- With the mirror in use and a fitting number, step 5 turns into step 2.

## Open questions

- Ten points less help only if the two numbers lie closer together than ten. In Dell's own example they are 200 and 150, and there the mirror would change nothing. It should be a second test in the twin.
- In a VLT pair both forward, and step 5 may then look different, since packets can go over the link between the two. The build must say which kind it shows.
- How long does a switch need after its return to know its way? The ten seconds are made up. A waiting time before taking back exists in many products, and it wasn't read for OS10.
