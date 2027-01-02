# VxRail express patch: closes an urgent hole before the tested parcel is ready, and carries a red mark until the parcel comes

- **Twin:** `DellVxRailExpressPatch` · **Family:** platform · **Status:** proposed
- **Nearest twin:** `DellTrustedUpdateExperience` brings all repairs for a PC on one day a month, and an early one waits. `DellVxRail` builds the cluster. `DellOpenManageVMware` updates eight servers one at a time. Here there is a way to jump the queue, and the twin is about what it costs to be safer than the plan.

## The idea

VxRail is sold with a promise. You don't have to find out which version goes with which. Dell tries out all of it together, the servers, the disks, VMware's software, and sends one parcel in which everything fits. Your cluster goes from one known state to the next. That is worth a great deal, and it takes time. Now VMware's maker reports a hole through which somebody could break in, and sends the repair the same day. Dell has to put it into the parcel and try everything again. Until then the promise and the danger stand against each other. For a long time one could only choose between waiting and working by hand. Today the plug-in has a door of its own for this one kind of repair. One puts it in, the hole is closed, all machines go on running, and the cluster is marked as no longer in a known state. The mark is true. It is also the strange case in which the system that is better off is the one that gets the red light.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Some repairs are "so critical that you may not want to wait for Dell validation to complete" | quoted from Dell, summarised ([article 000332034](https://www.dell.com/support/kbdoc/en-gd/000332034/vxrail-perform-a-standalone-esxi-express-patch-upgrade-before-vxrail-simship-version-is-released)) |
| Since release 8.0.361 VxRail can put such an express patch on all hosts of a cluster without disturbing the work on them | read in the same article |
| "After an ESXi Express Patch is applied, the cluster is noncompliant". VxRail's own patch or its next update ends that | quoted from the same article |
| It isn't for the ordinary quarterly patches, and not for vCenter | read in the same article |
| A node that is added in the meantime must come with the old version and is patched afterwards | read in the same article |
| One may keep the mark and do nothing about it. The report goes on showing it | read from Dell, summarised ([article 000509330](https://www.dell.com/support/kbdoc/en-us/000509330/vxrail-esxi-express-patch-deployment-guidelines)) |
| In a case from 2025 Dell wrote that whoever puts in the security patches by hand keeps "full support" | quoted from Dell, summarised ([article 000343605](https://www.dell.com/support/kbdoc/en-us/000343605)) |
| The patch is in on day 2 and the parcel on day 16 | illustrative |

**Added up:** Of 30 days the hole is open on 2, if one takes the patch. For 14 days the cluster is closed and marked, and for 14 it is closed and in order. Whoever waits has 16 open days, 14 in order, and no mark at all.

## The picture

No address of a picture was seen. Use a drawing of a roof with one new tile of another color. Do not copy anything.

## The map

A house with a well-kept roof. All tiles are of one kind, and a sign by the door says that they were chosen together. **In the middle is a hole, and above it a dark cloud.** On the left a ladder leans against the wall, and at its top somebody is just setting in a single tile. **The tile is tight, and it has another color than all the rest.** **At the garden gate stands an inspector with a list. Behind the house is a tick for every window and every door, and behind the roof a red cross.** Below, in the house, people are sitting at table and haven't noticed anything. **Far off on the road comes a large cart with a whole new roof, and on it is written that everything on it has been tried out together.** Next door is a second house. It has the same hole and a bucket under it, and the inspector has given it nothing but ticks. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-tile-ahead`. **Ledger:** the first 30 days after the hole became known: open, closed and marked, closed and in order, still to come. The total is 30 on every step.

| Step | What happens | Open / marked / in order / to come | What the report says |
|---|---|---|---|
| 1 | The hole and its repair are made known on the same day | 0 / 0 / 0 / 30 | all in order |
| 2 | On day 2 the patch is put in, one host after the other | 2 / 0 / 0 / 28 | all in order, until the evening |
| 3 | Day 14. The work goes on, and nobody notices a thing | 2 / 12 / 0 / 16 | not in a known state |
| 4 | Day 16. Dell's parcel is there and is put in | 2 / 14 / 0 / 14 | all in order |
| 5 | Day 30 | 2 / 14 / 14 / 0 | all in order |

Step 3 makes the claim: the report is red, and the cluster is safer than its neighbor with the green one. Both reports are correct. They answer the question "is it as tested?", and everyone reads them as an answer to "is it all right?". The price is real all the same. For fourteen days one runs a mix that only its owner has tried. Whoever adds a server in these days has to bring it in with the hole and close that afterwards. And somebody has to remember why the light is red, or else a second cause may hide behind the first.

## Components, builds and tour

- **Categories:** roof, hole, cloud, odd tile, ladder, inspector, list, cart, neighbor's house.
- **Builds:** The patch on day 2. Waiting for the parcel. The patch and no parcel for two months. A node added in between.
- **Signature step:** `red-and-safer`
- **Question:** A VxRail cluster has got an urgent patch ahead of Dell's own release and is now shown as noncompliant. What does that mean? A: the patch has failed. B: the cluster isn't in a state that Dell has tested as a whole. C: the hole is still open. Answer: B.

## Tests that only this twin has

- The four figures add to 30 on every step.
- The mark is there exactly as long as the patch is ahead of the parcel.
- Whoever waits is never marked and has more open days.
- The work on the cluster runs on every step.

## Open questions

- How long does Dell's parcel really take after such a patch? No dates were on the pages that were read. The fourteen days are made up, and real ones would make the twin much stronger.
- Is a marked cluster held up at its next update? One article says to ask Dell's support if one wants to put things in order before that. What happens otherwise should be read.
- The promise of full support was given for one case in 2025. Is there a general sentence of that kind?
- If one report shows the red mark for this and for other reasons alike, a second cause may be overlooked. Does the report tell them apart? It wasn't seen.
