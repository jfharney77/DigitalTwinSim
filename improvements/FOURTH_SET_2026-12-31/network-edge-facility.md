# Network, edge and facility: IMP-484 to IMP-594

111 of the 1,000 items of the [fourth set](README.md), 2026-12-31. None is built.

## DellConnectrixDCX7

#### IMP-484. Fail a whole blade and move its cables

P2, effort M, not visual

- **Problem:** The director's reason to exist is that parts can fail while it serves.
- **Change:** Add a scenario where one port blade stops and hosts use their second path.
- **Done when:** No host with two paths loses its storage and the healthy trace is unchanged.

#### IMP-485. Add a host that logs in with a copied address

P2, effort M, not visual

- **Problem:** Zoning trusts a name that a device reports.
- **Change:** Add a step on spoofed names and the port-based defence, if the guide describes it.
- **Done when:** The scenario cites the guide and shows both outcomes.

#### IMP-486. Draw a zone as a closed curtain

P3, effort S, visual

- **Problem:** A zone is a list and the picture shows only connected lines.
- **Change:** Shade everything a chosen host cannot see.
- **Done when:** The unshaded set equals the host's name-server answer.

## DellConnectrixDS7710B

#### IMP-487. Buy the kit before or after the ninth host

P2, effort M, not visual

- **Problem:** Port nine stays dark until a kit is applied.
- **Change:** Add a growth plan that gives the month each kit is needed.
- **Done when:** With no growth no kit is bought.

#### IMP-488. Do both switches' upgrades in the right order

P2, effort M, not visual

- **Problem:** A fault is shown and planned work is not.
- **Change:** Add a scenario that upgrades switch A and then B with a path check between.
- **Done when:** No host has fewer than one path on any step.

#### IMP-489. Show dark ports as licensed or empty

P3, effort S, visual

- **Problem:** A port without light can be unlicensed, uncabled or failed.
- **Change:** Give the three states three shapes and a key.
- **Done when:** The shapes can be told apart in black and white.

## DellConnectrixDS7730B

#### IMP-490. Plan repairs by which pairs share an optic

P2, effort M, not visual

- **Problem:** One double optic takes two links down.
- **Change:** Let the reader place a server's two links and check that they are not in the same optic.
- **Done when:** The check fails for the story's badly wired case.

#### IMP-491. Compare the price per link for both optics

P2, effort M, not visual

- **Problem:** Links come in lots and the reader sees counts.
- **Change:** Add price fields per optic and per port lot, empty by default.
- **Done when:** The cheaper fill changes only when prices or port count do.

#### IMP-492. Draw the two links inside one optic in two colours

P3, effort S, visual

- **Problem:** The double optic looks like one link until it fails.
- **Change:** Split its drawing into two halves that darken together.
- **Done when:** Both halves go dark on the failure step.

## DellConnectrixDS8820B

#### IMP-493. Draw the reader's own mix of server ages

P2, effort M, not visual

- **Problem:** The cable mix is fixed at 48 cables of four ages.
- **Change:** Add four number fields and return which optic serves most links.
- **Done when:** The story's mix returns the story's answer.

#### IMP-494. Show what one slow reader does to the fast storage

P2, effort M, not visual

- **Problem:** The last step has a slower server read from fast storage.
- **Change:** Add the credit arithmetic from `DellConnectrixDCX7` for that link.
- **Done when:** The storage port's rate for that server never exceeds the server's link.

#### IMP-495. Draw a compatibility grid

P3, effort S, visual

- **Problem:** Which optic speaks which speed is told in lines.
- **Change:** Show speeds across and optics down with a mark where they meet.
- **Done when:** The grid equals the served lists and has a text table.

## DellConnectrixMDS9396V

#### IMP-496. Move a port to the wrong department

P2, effort M, not visual

- **Problem:** One wrong number is shown as a step.
- **Change:** Add a what-if of which port is typed wrong and who loses access.
- **Done when:** Ports outside the two departments touched are never affected.

#### IMP-497. Ask when two boxes beat one divided box

P2, effort M, not visual

- **Problem:** The whole box stops in the last step.
- **Change:** Add a second box and count what still works with it.
- **Done when:** With two boxes and two paths nobody stops.

#### IMP-498. Draw the division as tape on the front

P3, effort S, visual

- **Problem:** The box's split is logical and its front looks whole.
- **Change:** Lay two coloured strips with names over the ports.
- **Done when:** The strips follow every port move.

## DellConnectrixMP7850B

#### IMP-499. Mirror traffic over the reader's distance

P2, effort M, not visual

- **Problem:** The line has one length.
- **Change:** Add a distance field and return the wait for a write with and without the local answer.
- **Done when:** The wait without the answer grows by two trips per exchange.

#### IMP-500. Size the line for the busiest minute

P2, effort M, not visual

- **Problem:** The circuits carry what they are given.
- **Change:** Add write rate and line speed and show the queue when one circuit is cut.
- **Done when:** The queue is zero while the remaining circuit is fast enough.

#### IMP-501. Show light travelling to scale

P3, effort S, visual

- **Problem:** How long light takes is a number in milliseconds.
- **Change:** Draw a dot that crosses the line at a stated slow-down.
- **Done when:** The slow-down factor is printed and reduced motion shows three still frames.

## DellPowerSwitchE3200

#### IMP-502. Fail the boot image and recover it

P2, effort M, not visual

- **Problem:** The boot goes through ONIE and always finds a system.
- **Change:** Add a scenario where the image is broken and ONIE installs it again.
- **Done when:** The switch forwards nothing until the system runs.

#### IMP-503. Put the access points and phones on two supplies

P2, effort M, not visual

- **Problem:** PoE planning treats one budget.
- **Change:** Add the loss of one supply and the order in which ports go dark.
- **Done when:** Power delivered never exceeds the remaining budget.

#### IMP-504. Draw the forwarding tables filling

P3, effort S, visual

- **Problem:** The tables are a sentence in the trace.
- **Change:** Show a small gauge per table with its published size.
- **Done when:** A gauge appears only for tables with a cited size.

## DellPowerSwitchN1108EP

#### IMP-505. Try every two-device pair

P2, effort M, not visual

- **Problem:** The camera needs the second cable and other pairs are not tried.
- **Change:** Add a grid of device pairs with one and two cables.
- **Done when:** The story's pair appears with the story's result.

#### IMP-506. Ask how long the cable may be

P2, effort M, not visual

- **Problem:** Power over the cable falls with its length.
- **Change:** Add a length field using the shared PoE code.
- **Done when:** At the story's length the watts are the story's.

#### IMP-507. Mark the order of who is fed first

P3, effort S, visual

- **Problem:** The README says the order in which devices lose power is the twin's own rule.
- **Change:** Print small numbers on the sockets and the label beside them.
- **Done when:** The numbers change if the rule is changed in the engine.

## DellPowerSwitchN2248PX

#### IMP-508. Choose which ports go dark

P2, effort M, not visual

- **Problem:** 27 ports turn off when a supply is pulled.
- **Change:** Let the reader set a priority for phones, cameras and access points and run the same loss.
- **Done when:** Ports of a higher priority never go dark while a lower one stays lit.

#### IMP-509. Ask what an electrician costs against a second supply

P2, effort M, not visual

- **Problem:** Two ways out of the budget are shown.
- **Change:** Add price fields for a new outlet and a supply.
- **Done when:** With no prices the page compares watts only.

#### IMP-510. Show the reserved and the used watts as two fills

P3, effort S, visual

- **Problem:** A port reserves more than its device draws.
- **Change:** Draw both in each port row.
- **Done when:** The used fill never passes the reserved one.

## DellPowerSwitchN3248TE

#### IMP-511. Restart the pile one box at a time

P2, effort M, not visual

- **Problem:** New software restarts all boxes together in the last step.
- **Change:** Compare with separate boxes upgraded in turn.
- **Done when:** The separate case never has every box down.

#### IMP-512. Ask who becomes the boss next

P2, effort M, not visual

- **Problem:** The boss fails and another takes over by a rule.
- **Change:** Let the reader set the priorities and predict the next boss.
- **Done when:** The answer follows the rule quoted from the guide for every tested set.

#### IMP-513. Draw two rings after two cuts

P3, effort S, visual

- **Problem:** One cut leaves a line and two cuts split the pile.
- **Change:** Colour each part that can still talk.
- **Done when:** The number of colours equals the number of parts.

## DellPowerSwitchS3248T

#### IMP-514. Order the racks by what goes dark

P2, effort M, not visual

- **Problem:** One switch holds 39 management ports for three racks.
- **Change:** Add the loss of the whole switch and list what can no longer be reached.
- **Done when:** The data fabric is not affected in that scenario.

#### IMP-515. Plan ports for the next racks

P2, effort M, not visual

- **Problem:** Nine ports are left.
- **Change:** Add a field for endpoints per rack and return the rack that does not fit.
- **Done when:** With 13 per rack a fourth rack needs 13 and is refused.

#### IMP-516. Draw the two networks in two layers

P3, effort S, visual

- **Problem:** The point is that management does not use the data fabric.
- **Change:** Separate the layers vertically with no line between.
- **Done when:** The fault step darkens only one layer.

## DellPowerSwitchS5212F

#### IMP-517. Add a thirteenth server

P2, effort M, not visual

- **Problem:** Twelve server ports fill the switch.
- **Change:** Show the next step, a second pair, and what it costs in rack space and uplinks.
- **Done when:** The first pair's numbers do not change.

#### IMP-518. Compare one failed fan across three switches

P2, effort M, not visual

- **Problem:** A fan fault replaces this whole switch.
- **Change:** Add a table with the S5224F and Z9432F and what is replaced there.
- **Done when:** Each cell cites the manual that was read.

#### IMP-519. Draw the tray with its two halves

P3, effort S, visual

- **Problem:** Two switches share one rack unit.
- **Change:** Show the seam between them and the one pulled out for service.
- **Done when:** The other half stays lit on the replacement step.

## DellPowerSwitchS5224F

#### IMP-520. Use 25G ports for the pair link and see the servers lost

P2, effort M, not visual

- **Problem:** The scenarios cover 100G and 25G links.
- **Change:** Add servers lost beside uplinks gained for every split.
- **Done when:** Every split uses each port once.

#### IMP-521. Ask how many servers the rack can hold at 3:1 or better

P2, effort M, not visual

- **Problem:** The ratio is an outcome in the trace.
- **Change:** Let the reader set a target ratio and get the server count.
- **Done when:** At the story's ratio the count is 24.

#### IMP-522. Draw uplinks as four tickets, two of them spent

P3, effort S, visual

- **Problem:** The lesson is a budget of four ports.
- **Change:** Show the four as tokens that move to the pair link.
- **Done when:** Tokens on the uplink side equal `portsUp100` in use as uplinks.

## DellPowerSwitchS5232F

#### IMP-523. Grow without recabling

P2, effort M, not visual

- **Problem:** Two more spines are added in the story and each leaf's links move.
- **Change:** Count the cables touched when going from two spines to four.
- **Done when:** The count is the difference of two served cable maps.

#### IMP-524. Split ports to hold more leaves

P2, effort M, not visual

- **Problem:** The README says breakouts are not modelled.
- **Change:** Add them from the installation guide with the port groups it lists.
- **Done when:** No group mixes speeds the guide forbids.

#### IMP-525. Draw the largest row each spine count can hold

P3, effort S, visual

- **Problem:** 16 and 32 leaves are numbers on two steps.
- **Change:** Draw the leaves as a row that grows as spines are added.
- **Done when:** The row lengths equal the served leaves.

## DellPowerSwitchS5448F

#### IMP-526. Plan the whole row's upgrade night

P2, effort M, not visual

- **Problem:** One pair is upgraded in the story.
- **Change:** Add a count of pairs and how many may run at once.
- **Done when:** The night's length falls and the capacity at risk rises with more at once.

#### IMP-527. Give one server a single cable

P2, effort M, not visual

- **Problem:** The README says single-homed ports are not modelled.
- **Change:** Add one such server and show that it goes down during the reload.
- **Done when:** The 2-cable servers still never lose their bond.

#### IMP-528. Draw the two leaves as one shape to the servers

P3, effort S, visual

- **Problem:** The pair looks like one partner.
- **Change:** Wrap both in a single outline seen from below.
- **Done when:** The outline breaks only in the split-brain scenario.

## DellPowerSwitchSN5600D

#### IMP-529. Count supplies for a full rack of these switches

P2, effort M, not visual

- **Problem:** One switch loses supplies one at a time.
- **Change:** Size a power shelf for several switches with one spare.
- **Done when:** The story's shelf appears in the table.

#### IMP-530. Compare the losses of two ways to feed a switch

P2, effort M, not visual

- **Problem:** The same switch is shown with its own supplies and with a bar.
- **Change:** Add conversion loss for both with cited efficiency.
- **Done when:** Watts in equal watts used plus loss.

#### IMP-531. Draw who shares a supply

P3, effort S, visual

- **Problem:** A shelf's fault is shared and a switch's own is not.
- **Change:** Shade everything that depends on the failed part.
- **Done when:** The shading equals the steps' own list.

## DellPowerSwitchSN5610

#### IMP-532. Let the reader set alpha

P2, effort M, not visual

- **Problem:** The twin assumes an alpha of 1 because Dell's setting was not found.
- **Change:** Add a control over the values the guide allows, -6 to 3.
- **Done when:** Alpha of 1 gives the story and the total never passes the store.

#### IMP-533. Jam a port for a millisecond only

P2, effort M, not visual

- **Problem:** The jams in the story last.
- **Change:** Add a short burst and show whether it drops.
- **Done when:** Bytes in equal bytes out plus dropped plus waiting.

#### IMP-534. Draw the store as one tank with moving shelves

P3, effort S, visual

- **Problem:** Each port's limit moves as others fill.
- **Change:** Show the limit as a shelf that sinks for all ports at once.
- **Done when:** The shelf height equals the served limit.

## DellPowerSwitchSN6000

#### IMP-535. Put two jobs on one fabric

P2, effort M, not visual

- **Problem:** One job fills the links.
- **Change:** Add a second job and show each one's share with and without adaptive routing.
- **Done when:** Shares on a link add to no more than its speed.

#### IMP-536. Lose a leaf in the middle of a job

P2, effort M, not visual

- **Problem:** The failures cover a gray link and a pause storm.
- **Change:** Add a dead leaf and name the GPUs that stop.
- **Done when:** Only endpoints under that leaf lose their path.

#### IMP-537. Draw queue depth as a column over each port

P3, effort S, visual

- **Problem:** Congestion is a percentage.
- **Change:** Show a small column at the hot port with the mark and pause lines on it.
- **Done when:** The marks match `ecnMarkedPercent` and the pause counter being above zero.

## DellPowerSwitchSN6600

#### IMP-538. Fill and bleed one branch after a repair

P2, effort M, not visual

- **Problem:** The loop floods once at the start.
- **Change:** Add a scenario that isolates one switch, drains it and refills it.
- **Done when:** The other seven keep their flow within the model's limits.

#### IMP-539. Ask how much warmer the coolant may be

P2, effort M, not visual

- **Problem:** Flow is varied and inlet temperature is not.
- **Change:** Add a slider for it with the headroom left.
- **Done when:** At the trace's inlet the headroom is the trace's.

#### IMP-540. Draw nitrogen leaving as coolant enters

P3, effort S, visual

- **Problem:** The venting is one line of text.
- **Change:** Show the gas pushed out of each branch in turn.
- **Done when:** The step ends with no gas drawn and a text description says so.

## DellPowerSwitchZ9432F

#### IMP-541. Fill the ports with the reader's optics

P2, effort M, not visual

- **Problem:** The twin has a few builds.
- **Change:** Add counts for each optic class and check them against Dell's rule for both airflows.
- **Done when:** The four served builds give the same verdicts.

#### IMP-542. Estimate the exhaust on the cold side

P2, effort M, not visual

- **Problem:** A switch with the wrong airflow also warms the next rack.
- **Change:** Add the air temperature behind the ports.
- **Done when:** The heat equals the optics' and switch's watts.

#### IMP-543. Draw the four special cages

P3, effort S, visual

- **Problem:** Four ports may take the 20 W optic.
- **Change:** Mark them on the faceplate before the optics are placed.
- **Done when:** Marks are on the ports Dell's guide lists.

## DellPowerSwitchZ9864F

#### IMP-544. Plan a real mix of whole and split cages

P2, effort M, not visual

- **Problem:** The last step leaves some whole.
- **Change:** Add counts for each split and return the spare cages and ports.
- **Done when:** The total never passes the chip's published port limit.

#### IMP-545. Ask what one broken cage costs

P2, effort M, not visual

- **Problem:** A cage cut in eight carries eight links.
- **Change:** Show how many servers lose a link for each split.
- **Done when:** The number equals the split.

#### IMP-546. Draw the same chip lanes regrouped

P3, effort S, visual

- **Problem:** Cutting does not change the chip.
- **Change:** Colour the lanes by group as the split changes.
- **Done when:** The lane count is the same on every step.

## DellPowerSwitchZ9964F

#### IMP-547. Ask how the two-tier fabric grows

P2, effort M, not visual

- **Problem:** The story shows the full ceiling.
- **Change:** Add a slider from one leaf to the ceiling with optics and watts at each size.
- **Done when:** The end values equal the trace.

#### IMP-548. Lose a whole switch of 512 ports

P2, effort M, not visual

- **Problem:** A larger switch is a larger thing to lose.
- **Change:** Show the endpoints hit at the leaf and the capacity lost at the spine.
- **Done when:** The two cases are worked from the served port counts.

#### IMP-549. Draw the tier that is not there

P3, effort S, visual

- **Problem:** Two tiers replace three.
- **Change:** Keep the third as an empty dashed row.
- **Done when:** The row's switch count is the difference in the served counts.

## DellQuantumX800

#### IMP-550. Let two jobs share the adding switches

P2, effort M, not visual

- **Problem:** One all-reduce uses SHARP.
- **Change:** Add a second job and the limit the documents give for shared trees.
- **Done when:** With no published limit the page says so and shows one job.

#### IMP-551. Break a cable while the manager is away

P2, effort M, not visual

- **Problem:** The manager-lost scenario changes nothing until something breaks.
- **Change:** Combine both and show the routes that stay broken.
- **Done when:** With a standby manager the routes heal.

#### IMP-552. Draw credits as tokens in a tray

P3, effort S, visual

- **Problem:** Losslessness is about credits and they are a counter.
- **Change:** Show tokens given and returned at one port.
- **Done when:** The sender stops when the tray is empty.

## NvidiaBlueField3

#### IMP-553. Update the card's own software while the tenant works

P2, effort M, not visual

- **Problem:** The card is a second computer and will need updates.
- **Change:** Add a scenario for a card restart and what the tenant's traffic does.
- **Done when:** The claim about traffic is sourced, or the README records that it is not.

#### IMP-554. Count the watts the card itself adds

P2, effort M, not visual

- **Problem:** Host cores are saved and the card draws power all day.
- **Change:** Put both in one yearly sum with the card's published watts.
- **Done when:** At no traffic the card only costs.

#### IMP-555. Draw the two computers as two boxes with one slot

P3, effort S, visual

- **Problem:** The card sits inside the host and is not owned by it.
- **Change:** Separate the two with a border and two power states.
- **Done when:** The card's box is lit on steps when the host is off.

## NvidiaConnectX8

#### IMP-556. Send many small messages

P2, effort M, not visual

- **Problem:** One 64 GB transfer hides the cost of each message.
- **Change:** Add a message size control with rate and processor cost for both paths.
- **Done when:** At the largest size the rates equal the trace.

#### IMP-557. Drop one packet

P2, effort M, not visual

- **Problem:** The transfer is perfect.
- **Change:** Add a loss and show what is sent again.
- **Done when:** Bytes delivered are 64 GB in each case.

#### IMP-558. Draw the kernel stepping out of the room

P3, effort S, visual

- **Problem:** The last kernel call is a sentence.
- **Change:** Fade the kernel block after it and keep a count of calls.
- **Done when:** The count does not change after that step.

## NvidiaQuantumXPhotonics

#### IMP-559. Plan the spare lasers

P2, effort M, not visual

- **Problem:** A laser module fails and takes eight ports.
- **Change:** Add the spares needed for a year with a failure rate the reader sets.
- **Done when:** The rate is empty until set or cited.

#### IMP-560. Follow a laser repair minute by minute

P2, effort M, not visual

- **Problem:** The module fails and the next step has it mended.
- **Change:** Add the visit as steps with what may be touched while the switch runs.
- **Done when:** Each step cites the manual or is marked as the twin's assumption.

#### IMP-561. Draw loss along the light's path

P3, effort S, visual

- **Problem:** 4 dB against more for the older way is one counter.
- **Change:** Draw a falling line from laser to fibre for both.
- **Done when:** The line's drops add to the served losses.

## DellIR7000

#### IMP-562. Size the door and the plates together

P2, effort M, not visual

- **Problem:** The split of heat between liquid and air is fixed.
- **Change:** Add a slider for the share caught by the plates and show both flows.
- **Done when:** Heat in equals heat out at every setting.

#### IMP-563. Warm the facility water by ten degrees

P2, effort M, not visual

- **Problem:** The water arrives at one temperature.
- **Change:** Add a control and name the part that reaches its limit first.
- **Done when:** The named part agrees with the margins served.

#### IMP-564. Draw the leak checks as ticks on each branch

P3, effort S, visual

- **Problem:** Commissioning is a list that the reader does not see.
- **Change:** Put a tick on a branch when its check passes.
- **Done when:** No heat load is drawn before all ticks are there.

## NvidiaKyber800VDC

#### IMP-565. Ask what a 54 V rack of the same watts weighs in copper

P2, effort M, not visual

- **Problem:** The current ratio is shown and the metal is drawn in one section.
- **Change:** Give the kilograms per metre for both from the served sections.
- **Done when:** The mass ratio equals the area ratio.

#### IMP-566. Ride through a grid dip

P2, effort M, not visual

- **Problem:** Storage sits on the bus and the trace never uses it.
- **Change:** Add a dip and show how long the store holds the load.
- **Done when:** The energy drawn never passes the energy stored.

#### IMP-567. Draw one gate where there used to be several

P3, effort S, visual

- **Problem:** AC becomes DC once.
- **Change:** Show this design's single conversion above the older path's.
- **Done when:** The gates equal the served number of stages.

## DellNativeEdge

#### IMP-568. Retire a device safely

P2, effort M, not visual

- **Problem:** The story brings devices in and never takes them out.
- **Change:** Add a scenario that revokes a device and wipes it, as the documents describe.
- **Done when:** A revoked device gets no workload.

#### IMP-569. Update four hundred sites in waves

P2, effort M, not visual

- **Problem:** One site is onboarded.
- **Change:** Add a wave planner with the WAN panel's transfer times.
- **Done when:** No site loses both nodes in one wave.

#### IMP-570. Draw four hundred sites as four hundred dots

P3, effort S, visual

- **Problem:** One site is shown and the point is scale.
- **Change:** Light dots as sites come online with one act each.
- **Done when:** Dots lit equal acts done.

## DellPowerEdgeXR5610

#### IMP-571. Follow a filter through a dusty month

P2, effort M, not visual

- **Problem:** The bezel asks for a change in the last step.
- **Change:** Add days in service and the degrees lost with a clogged filter.
- **Done when:** A new filter loses nothing.

#### IMP-572. Turn the rack round

P2, effort M, not visual

- **Problem:** The server is ordered facing one way for good.
- **Change:** Show a site whose hot side changes and what the wrong order costs.
- **Done when:** The cost equals `orientationCostC`.

#### IMP-573. Draw both orders of the server back to back

P3, effort S, visual

- **Problem:** The two versions are two builds on two runs.
- **Change:** Show them together with cables and air on each side.
- **Done when:** The chosen order is outlined.

## DellPowerEdgeXR8610t

#### IMP-574. Choose sleds by what one failure may take

P2, effort M, not visual

- **Problem:** Two tall sleds lose half and four flat ones a quarter.
- **Change:** Add a field for the largest loss allowed and return the layouts that meet it.
- **Done when:** The mixed layout is judged by its largest sled.

#### IMP-575. Ask which layout leaves room to grow

P2, effort M, not visual

- **Problem:** All layouts fill the box.
- **Change:** Add an empty place to each and show the next sled that fits.
- **Done when:** Heights never pass the box.

#### IMP-576. Draw the box from the front with sleds sliding in

P3, effort S, visual

- **Problem:** Heights and widths decide everything.
- **Change:** Draw to scale with the slots numbered.
- **Done when:** The drawing agrees with the legal layouts.

## DellPowerEdgeXR8720t

#### IMP-577. Lose one radio link and keep the rest

P2, effort M, not visual

- **Problem:** Timing loss takes everything off air.
- **Change:** Add a cut fibre to one radio.
- **Done when:** Only that radio's sectors go off air.

#### IMP-578. Compare two clock sources at a remote site

P2, effort M, not visual

- **Problem:** The sled takes time over the network.
- **Change:** Add a satellite receiver as a second source with the switch-over between them.
- **Done when:** No sector drops while one source is locked.

#### IMP-579. Draw the three locks as three gates

P3, effort S, visual

- **Problem:** Frequency, phase and sectors follow in order.
- **Change:** Put three gates on a line that open in turn.
- **Done when:** The sectors' gate never opens before the other two.

## DellPowerEdgeXR9700

#### IMP-580. Shade the box and see the margin

P2, effort M, not visual

- **Problem:** The sun's heat is a fixed case.
- **Change:** Add a sun shield with a share blocked.
- **Done when:** With nothing blocked the hottest afternoon is the trace's.

#### IMP-581. Ask which cities are too hot

P2, effort M, not visual

- **Problem:** The weather panel works for one set of data.
- **Change:** Return the margin for the five climates already stored by `PhysicsCDU`.
- **Done when:** No new weather download is needed and the source is named.

#### IMP-582. Draw heat leaving on all sides

P3, effort S, visual

- **Problem:** The shell is the only way out.
- **Change:** Show arrows from every face as wide as its share.
- **Done when:** The shares add to `shellWatts`.

## NvidiaDRIVEHyperion

#### IMP-583. List what the two computers still share

P2, effort M, not visual

- **Problem:** Two channels help only where they are really separate.
- **Change:** Add a table of power, sensors, clock and wiring with what is known to be doubled.
- **Done when:** Each row cites NVIDIA or says that it is not published.

#### IMP-584. Blind one camera

P2, effort M, not visual

- **Problem:** The faults are in the computers.
- **Change:** Add a lost sensor group and show which channel can still see.
- **Done when:** The scenario cites NVIDIA's sensor list or labels the split as the twin's.

#### IMP-585. Draw what each computer believes

P3, effort S, visual

- **Problem:** Both compute the same drive and one is wrong in a scenario.
- **Change:** Show two small pictures of the road, one for each channel.
- **Done when:** They differ only in the silent-wrong-answer scenario.

## NvidiaIGX

#### IMP-586. Check the checker once a day

P2, effort M, not visual

- **Problem:** The safety computer is trusted to be awake.
- **Change:** Add a planned self-test with the minutes the machine must stand still, if the manual gives one.
- **Done when:** No motion is allowed during the test.

#### IMP-587. Restart the line after the safe stop

P2, effort M, not visual

- **Problem:** The story ends when the machine stops.
- **Change:** Add the steps to start again and who must act.
- **Done when:** Motion never begins without the reset step.

#### IMP-588. Draw two paths that never touch

P3, effort S, visual

- **Problem:** Safety is off the AI path.
- **Change:** Colour both paths and mark the places where they share nothing.
- **Done when:** No part belongs to both in the served data, and a test checks it.

## NvidiaJetsonAGXThor

#### IMP-589. Slow the clock for a hot day

P2, effort M, not visual

- **Problem:** The loop has 3.1 ms of slack at full power.
- **Change:** Use the published power modes and show which ones miss the period.
- **Done when:** The full mode equals the trace.

#### IMP-590. Act on an old picture

P2, effort M, not visual

- **Problem:** The loop meets its deadline with data that is already some milliseconds old.
- **Change:** Add the age of the camera frame at the moment the arm moves.
- **Done when:** The age is the sum of the stages that follow the exposure.

#### IMP-591. Draw slack as the gap before the next tick

P3, effort S, visual

- **Problem:** The margin is a number on the last step.
- **Change:** Keep a shrinking gap visible on every step.
- **Done when:** The gap equals `slackUs`.

## NvidiaJetsonOrinNanoSuper

#### IMP-592. Pick a mode by battery hours

P2, effort M, not visual

- **Problem:** The modes are compared by tokens.
- **Change:** Add a battery size and give hours and tokens per charge in each mode.
- **Done when:** Tokens per charge equal rate times time.

#### IMP-593. Squeeze the larger model with fewer bits

P2, effort M, not visual

- **Problem:** The model that does not fit ends its scenario.
- **Change:** Add bits per weight and show the size that first fits.
- **Done when:** The engine's own memory limit decides.

#### IMP-594. Show what stayed the same

P3, effort S, visual

- **Problem:** The parts list does not change between modes.
- **Change:** Print the parts list with a mark beside every unchanged part.
- **Done when:** All parts are marked on the mode-change step.
