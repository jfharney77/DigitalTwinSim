# Storage, protection, management and platforms: IMP-595 to IMP-780

186 of the 1,000 items of the [fourth set](README.md), 2026-12-31. None is built.

## DellAX770

#### IMP-595. Plan a switch-off for patches

P2, effort M, not visual

- **Problem:** One server is off for an hour while a drive dies.
- **Change:** Add a control for how long the work lasts and when the drive fails.
- **Done when:** With four copies no data is lost in any cell where only two parts are out.

#### IMP-596. Ask for a third server

P2, effort M, not visual

- **Problem:** Two servers keep four copies each way.
- **Change:** Add a three-server what-if with the usable space and failures survived, from Microsoft's or Dell's pages.
- **Done when:** Each count cites its page.

#### IMP-597. Draw where each of the four copies lives

P3, effort S, visual

- **Problem:** Copies are counted in the ledger.
- **Change:** Follow one piece of data and mark its four places.
- **Done when:** The marks left after each failure equal the served count.

## DellExascale

#### IMP-598. Lose one data server during the read

P2, effort M, not visual

- **Problem:** The parallel read never fails.
- **Change:** Add a scenario with one server gone and the rate that remains.
- **Done when:** The metadata server still carries no file data.

#### IMP-599. Start with cold caches on a thousand clients

P2, effort M, not visual

- **Problem:** Every client asks for a layout before it reads.
- **Change:** Show the layout requests per second at job start.
- **Done when:** Each client asks once per file and the small-files panel agrees.

#### IMP-600. Draw metadata and data on two scales

P3, effort S, visual

- **Problem:** The metadata stream is too thin to see beside the data.
- **Change:** Print both rates on the same line with a zoomed inset.
- **Done when:** The inset says by how much it is enlarged.

## DellObjectScale

#### IMP-601. Overwrite an object that is being read

P2, effort M, not visual

- **Problem:** The story writes once and reads later.
- **Change:** Add two clients and the version each sees, from the documented rule.
- **Done when:** Nobody reads a mixture of both versions.

#### IMP-602. List by prefix in parallel

P2, effort M, not visual

- **Problem:** Listing 120 million keys is the honest cost.
- **Change:** Split the key range among several readers and return the time.
- **Done when:** With one reader the time is the trace's.

#### IMP-603. Draw the flat table with folders crossed out

P3, effort S, visual

- **Problem:** Keys look like paths and are not.
- **Change:** Show one long key with its slashes as ordinary letters.
- **Done when:** The view counts zero directories from served data.

## DellObjectScaleX560

#### IMP-604. Lose a building while another is being repaired

P2, effort M, not visual

- **Problem:** One of four buildings burns in the story.
- **Change:** Add a second loss and show what can still be read.
- **Done when:** The result follows the served layout rules at two, three and four buildings.

#### IMP-605. Count the traffic between buildings

P2, effort M, not visual

- **Problem:** Space is compared and the lines between sites are not.
- **Change:** Add bytes sent between sites for one terabyte written.
- **Done when:** Two sites with full copies send one terabyte.

#### IMP-606. Draw overhead as extra boxes beside the real one

P3, effort S, visual

- **Problem:** Space for safety falls with each building.
- **Change:** Show one box of data and the boxes of extra space at each count.
- **Done when:** The boxes' ratio equals the served overhead.

## DellPERC13

#### IMP-607. Mix reads into the burst

P2, effort M, not visual

- **Problem:** The story is about writes.
- **Change:** Add a read of a block still in cache and show that it comes from there.
- **Done when:** The read returns the newest data on every step.

#### IMP-608. Let power return late

P2, effort M, not visual

- **Problem:** The saved data waits in flash.
- **Change:** Add a field for how long the server is off.
- **Done when:** The flash copy is not tied to the energy pack once the save is complete.

#### IMP-609. Draw one write as a numbered card

P3, effort S, visual

- **Problem:** Many writes move at once.
- **Change:** Follow one card through cache, flash and drive.
- **Done when:** The card is always in at least one place after it is acknowledged.

## DellPowerFlex

#### IMP-610. Add a node to a busy cluster

P2, effort M, not visual

- **Problem:** Nodes leave in both scenarios.
- **Change:** Add a join and the chunks that move to it.
- **Done when:** The move ends with equal shares and no loss of protection.

#### IMP-611. Put nodes in three racks

P2, effort M, not visual

- **Problem:** Losing a rack is not the same as losing a node.
- **Change:** Add fault sets from Dell's guide and run a rack loss.
- **Done when:** Both copies of a chunk are never in one fault set.

#### IMP-612. Draw one volume's chunks only

P3, effort S, visual

- **Problem:** The map shows every chunk and no volume.
- **Change:** Let the reader pick a volume and dim the rest.
- **Done when:** The lit chunks equal that volume's size times two copies.

## DellPowerFlexPublicCloud

#### IMP-613. Price the third set aside

P2, effort M, not visual

- **Problem:** One third of the space waits for a zone to fail.
- **Change:** Add a cost field per terabyte and give the price of readiness.
- **Done when:** With no price the page gives terabytes only.

#### IMP-614. Count traffic between zones

P2, effort M, not visual

- **Problem:** Every write goes to a second zone.
- **Change:** Return terabytes crossing zones for a write rate.
- **Done when:** The amount equals one copy of all writes.

#### IMP-615. Draw the spare as empty seats in every zone

P3, effort S, visual

- **Problem:** The set-aside is a number.
- **Change:** Show it as outlined slots that fill when zone A goes dark.
- **Done when:** Filled slots equal the copies remade.

## DellPowerMax

#### IMP-616. Replace a director while the array serves

P2, effort M, not visual

- **Problem:** The story is a start and two failure panels.
- **Change:** Add a planned director swap.
- **Done when:** Front-end paths never reach zero.

#### IMP-617. Fill the array and watch the flash pool

P2, effort M, not visual

- **Problem:** The pool is assembled and never filled.
- **Change:** Add a capacity view with Dell's published layouts.
- **Done when:** Usable and protection space add to raw.

#### IMP-618. Draw the start as a long thin clock

P3, effort S, visual

- **Problem:** Fourteen steps differ widely in length.
- **Change:** Show one bar with each step as wide as its seconds and the present one lit.
- **Done when:** The widths add to the served total.

## DellPowerPath

#### IMP-619. Choose between two ways to spread the work

P2, effort M, not visual

- **Problem:** PowerPath benches a bad path.
- **Change:** Compare simple turn-taking with an optimised policy when one path is slow.
- **Done when:** With four equal paths both give the same rate.

#### IMP-620. Let the cable heal by itself

P2, effort M, not visual

- **Problem:** The bench is not a repair.
- **Change:** Add the ageing period and show the path returning.
- **Done when:** The path returns only after the period quoted from the guide.

#### IMP-621. Draw the four routes as roads with their own wait

P3, effort S, visual

- **Problem:** Paths are lines with a state.
- **Change:** Print the wait on each and thicken the busiest.
- **Done when:** The chosen path is the one the rule picks.

## DellPowerScale

#### IMP-622. Let one client write a huge file while others read

P2, effort M, not visual

- **Problem:** The namespace view is calm.
- **Change:** Add a write load and the nodes that take part.
- **Done when:** The stripe width equals the served layout.

#### IMP-623. Remove a node on purpose

P2, effort M, not visual

- **Problem:** The story grows from four to six nodes.
- **Change:** Add a planned removal and its time.
- **Done when:** The cluster never goes below its minimum of nodes.

#### IMP-624. Draw one file across the nodes

P3, effort S, visual

- **Problem:** One file system over every node is an idea and not a picture.
- **Change:** Show one file as coloured cells on each node, with protection cells marked.
- **Done when:** Cells lost with one node are always fewer than can be rebuilt.

## DellPowerScaleAzure

#### IMP-625. Add the cloud bill for waiting

P2, effort M, not visual

- **Problem:** The cluster in Azure stands ready all year.
- **Change:** Add fields for machine and disk prices and show the cost by month.
- **Done when:** The fields are empty by default.

#### IMP-626. Shrink the first copy by choosing folders

P2, effort M, not visual

- **Problem:** The first sync takes thirty hours.
- **Change:** Let the reader include part of the tree.
- **Done when:** Time follows bytes over the served link.

#### IMP-627. Draw both trees with the same branch lit

P3, effort S, visual

- **Problem:** The same tree exists twice.
- **Change:** Show one path open in both places.
- **Done when:** The path text is the same letter for letter.

## DellPowerScaleF910

#### IMP-628. Empty the old pool and retire it

P2, effort M, not visual

- **Problem:** Data moves for one directory.
- **Change:** Add the steps to move the rest and remove the F600 nodes.
- **Done when:** The namespace stays one on every step.

#### IMP-629. Undo the policy

P2, effort M, not visual

- **Problem:** A wrong policy can move data to the wrong pool.
- **Change:** Add the time and traffic to bring it back.
- **Done when:** The way back takes as long as the way there at the same rate.

#### IMP-630. Draw the two pools as two rooms in one house

P3, effort S, visual

- **Problem:** The namespace is one and the pools are two.
- **Change:** Put a shared front door over both.
- **Done when:** The door's path does not change on any step.

## DellPowerScaleH710

#### IMP-631. Ask what the archive read costs the reader in time

P2, effort M, not visual

- **Problem:** A burst finds the file on the slow pool.
- **Change:** Show time to read from each pool.
- **Done when:** The rates come from the twin's own disk data.

#### IMP-632. Choose the day limits from a real pattern

P2, effort M, not visual

- **Problem:** The rules are 30 and 180 days.
- **Change:** Let the reader paste counts of reads by age and return the share moved too early.
- **Done when:** An even pattern gives the trace's answer.

#### IMP-633. Draw the file's path as a name tag that never changes

P3, effort S, visual

- **Problem:** The file moves three times.
- **Change:** Keep the tag fixed at the top while the file moves below.
- **Done when:** The tag's text is equal on every step.

## DellPowerScaleMetadataIQ

#### IMP-634. Ask a question and see how old the answer is

P2, effort M, not visual

- **Problem:** The index lags by one cycle.
- **Change:** Attach an age to each query result.
- **Done when:** The age is zero only right after an export.

#### IMP-635. Find what the index got wrong

P2, effort M, not visual

- **Problem:** Files change between cycles.
- **Change:** Add a list of the files whose indexed facts differ.
- **Done when:** The list is empty after the next cycle.

#### IMP-636. Draw the walk that was avoided

P3, effort S, visual

- **Problem:** The question never opens a folder.
- **Change:** Show the count of folders a walk would open beside zero.
- **Done when:** The walk count comes from the counterfactual route.

## DellPowerScaleSmartConnect

#### IMP-637. Spread clients by load and not by turn

P2, effort M, not visual

- **Problem:** Three addresses a node soften a failure.
- **Change:** Compare the documented policies when clients differ in weight.
- **Done when:** With equal clients the policies agree.

#### IMP-638. Keep the name for an hour in a client's memory

P2, effort M, not visual

- **Problem:** Clients may reuse an old address.
- **Change:** Add a cache time and count the clients that go to a dead node.
- **Done when:** With a cache time of zero nobody does.

#### IMP-639. Draw the doorman handing out numbers

P3, effort S, visual

- **Problem:** One name leads to many addresses.
- **Change:** Show each client with its ticket and where it leads.
- **Done when:** Tickets move only when an address moves.

## DellPowerScaleSmartQuotas

#### IMP-640. Warn one person and not everyone

P2, effort M, not visual

- **Problem:** The alarm rings at three quarters.
- **Change:** Add soft and advisory limits with who is told.
- **Done when:** Only the documented kinds of limit block a write.

#### IMP-641. Count snapshots inside or outside the line

P2, effort M, not visual

- **Problem:** Space is also taken by old versions.
- **Change:** Add the option to count them, if the guide has it.
- **Done when:** Turning it on never lowers the used figure.

#### IMP-642. Draw who is stopped next

P3, effort S, visual

- **Problem:** The disk fills with nobody over a limit.
- **Change:** Order the folders by room left and light the first to be refused.
- **Done when:** The first refused is the one in the trace or the whole disk.

## DellPowerStore

#### IMP-643. Upgrade both nodes in turn

P2, effort M, not visual

- **Problem:** Failover is a fault in the twin.
- **Change:** Add a planned upgrade that moves the work twice.
- **Done when:** Serving never stops and the healthy trace is unchanged.

#### IMP-644. Fill the array with data that does not shrink

P2, effort M, not visual

- **Problem:** Space depends on reduction.
- **Change:** Add a data type choice with the capacity that results.
- **Done when:** No reduction returns raw less protection.

#### IMP-645. Draw both nodes' clocks

P3, effort S, visual

- **Problem:** The nodes start in lockstep.
- **Change:** Add a small clock per node that reads the same time on every step.
- **Done when:** They part only in the failover scenario.

## DellPowerStore1200T

#### IMP-646. Choose which side is preferred

P2, effort M, not visual

- **Problem:** The same fire ends well or badly by that choice.
- **Change:** Let the reader set it and run each disaster.
- **Done when:** With a witness the choice no longer decides.

#### IMP-647. Lose the witness first

P2, effort M, not visual

- **Problem:** The witness is assumed present.
- **Change:** Add its loss and a fire after it.
- **Done when:** The outcome equals the no-witness case.

#### IMP-648. Draw three sites and what each can still see

P3, effort S, visual

- **Problem:** The decision rests on who can reach whom.
- **Change:** Show lines of sight that vanish with the cut.
- **Done when:** The array with no line stops serving.

## DellPowerStoreElite

#### IMP-649. Retire the old array at the end

P2, effort M, not visual

- **Problem:** The story ends with two generations.
- **Change:** Add the steps that empty and remove the older one.
- **Done when:** Downtime stays at zero and no volume is left behind.

#### IMP-650. Run a mixed cluster for a year

P2, effort M, not visual

- **Problem:** Two generations differ in speed.
- **Change:** Show which volumes gain from the move first.
- **Done when:** The order follows served load and not size.

#### IMP-651. Draw volumes as boats crossing one at a time

P3, effort S, visual

- **Problem:** Data on the new array is one percent figure.
- **Change:** Show each volume's place at the cursor.
- **Done when:** The crossed share equals `dataOnElitePct`.

## DellPowerVaultMD2424

#### IMP-652. Share the shelf between two servers at once

P2, effort M, not visual

- **Problem:** The cables move after a server dies.
- **Change:** Add a case with both servers connected if the guide supports it.
- **Done when:** The case cites the guide or is not built.

#### IMP-653. Lose one of the two cables

P2, effort M, not visual

- **Problem:** Two cables run to one card.
- **Change:** Add the cut and the rate left.
- **Done when:** Data stays whole with one cable.

#### IMP-654. Draw the drives' names following them

P3, effort S, visual

- **Problem:** The data is whole because the drives know their set.
- **Change:** Print a set name on each drive.
- **Done when:** The names are the same under both servers.

## DellDiskLibraryDLm8700

#### IMP-655. Recall a month of tapes at once

P2, effort M, not visual

- **Problem:** Tapes are written and expire in the story.
- **Change:** Add a restore that needs many at once and the drives it uses.
- **Done when:** The drives used never pass 3,072.

#### IMP-656. Change when erasing starts

P2, effort M, not visual

- **Problem:** Dell's guide gives 85% and steps of 5%.
- **Change:** Let the reader move the line and see how long a mistake can be undone.
- **Done when:** At 85 the trace is unchanged.

#### IMP-657. Draw expired tapes as grey and still there

P3, effort S, visual

- **Problem:** Thrown away is not erased.
- **Change:** Show three states: live, expired and gone.
- **Done when:** The counts add to all tapes ever written.

## DellSRDFAsynchronous

#### IMP-658. Slow the line until sets pile up

P2, effort M, not visual

- **Problem:** Sets leave on time in the story.
- **Change:** Add a line speed and show how old the far copy gets.
- **Done when:** At the story's speed the age is the story's.

#### IMP-659. Bring the first building back

P2, effort M, not visual

- **Problem:** The far building opens in the last step.
- **Change:** Add the return with only the changes sent.
- **Done when:** Bytes sent home equal changes since the fire.

#### IMP-660. Draw each set as a sealed envelope

P3, effort S, visual

- **Problem:** A part that arrives alone is thrown away.
- **Change:** Close the envelope only when all of it is there.
- **Done when:** Only closed envelopes reach the far book.

## DellContainerStorageModules

#### IMP-661. Be wrong about the silent server

P2, effort M, not visual

- **Problem:** The module checks the array first.
- **Change:** Show the case without that check and the two writers it allows.
- **Done when:** With the check there is never more than one writer.

#### IMP-662. Restart all twelve at once

P2, effort M, not visual

- **Problem:** Databases start on two other servers.
- **Change:** Add a limit on the work each can take.
- **Done when:** Databases that do not fit are named and wait.

#### IMP-663. Draw the disk's single key

P3, effort S, visual

- **Problem:** Cut off first, then deleted.
- **Change:** Show a key that leaves one server before another gets it.
- **Done when:** Two servers never hold the key at the same time.

## DellLiveOptics

#### IMP-664. Choose how much of the top to leave out

P2, effort M, not visual

- **Problem:** Leaving out the busiest moments changes the size.
- **Change:** Add a slider from 90 to 100 percent.
- **Done when:** At 100 the answer is the measured peak.

#### IMP-665. Forecast next month from seven days

P2, effort M, not visual

- **Problem:** A week with a month's end is measured.
- **Change:** Show what the week would have missed without that day.
- **Done when:** The gap equals the served difference.

#### IMP-666. Draw six lines and their sum

P3, effort S, visual

- **Problem:** Groups are busy at different hours.
- **Change:** Stack the six curves over the day and mark both peaks.
- **Done when:** The stacked peak equals the "same moment" answer.

## DellCyberDetect

#### IMP-667. Restore only what was hit

P2, effort M, not visual

- **Problem:** The story restores the named copy.
- **Change:** Add a restore of altered files alone with its time.
- **Done when:** Files outside the altered set are untouched.

#### IMP-668. Test the detector on an honest big change

P2, effort M, not visual

- **Problem:** Encryption and a large re-compression both change many bytes.
- **Change:** Add a day with a lawful change.
- **Done when:** The false alarm rate is shown with its source or as an estimate.

#### IMP-669. Draw a file's bytes before and after

P3, effort S, visual

- **Problem:** Content inspection sees what names and sizes do not.
- **Change:** Show a strip of bytes with order and one with none.
- **Done when:** The strips are generated with fixed seeds and described in text.

## DellDataDomainCloudTier

#### IMP-670. Move the line for what counts as old

P2, effort M, not visual

- **Problem:** A rule sends old backups up.
- **Change:** Add a slider for the age and show space here and there.
- **Done when:** At the story's age the numbers are the story's.

#### IMP-671. Ask what a restore from the cloud costs

P2, effort M, not visual

- **Problem:** One old backup is wanted back.
- **Change:** Add traffic and time with a price field.
- **Done when:** Pieces that are still local are not fetched.

#### IMP-672. Draw shared pieces with two owners

P3, effort S, visual

- **Problem:** Some pieces cannot leave.
- **Change:** Mark pieces used by more than one backup.
- **Done when:** Marked pieces stay when one owner leaves.

## DellFortZero

#### IMP-673. Steal a badge and a laptop together

P2, effort M, not visual

- **Problem:** One attacker takes a host in the story.
- **Change:** Add a stolen identity with a healthy device.
- **Done when:** The reach is never more than that person's own leases.

#### IMP-674. Add a resource that cannot speak the protocol

P2, effort M, not visual

- **Problem:** Old machines cannot prove themselves.
- **Change:** Add a gateway in front of one and say what trust it adds.
- **Done when:** The implicit trust counter shows one and names it.

#### IMP-675. Draw reach before and after in two circles

P3, effort S, visual

- **Problem:** The breach reaches nothing.
- **Change:** Show a flat network's reach as an outline and this one's as filled.
- **Done when:** The filled count equals `resourcesReachable`.

## DellNetWorker

#### IMP-676. Put all twenty through the node

P2, effort M, not visual

- **Problem:** Most servers send their own.
- **Change:** Add a slider for how many use the old road.
- **Done when:** The story's two are one point and the node's load grows with the count.

#### IMP-677. Run two nights with the node off

P2, effort M, not visual

- **Problem:** One node is off for one night.
- **Change:** Add the servers whose last good backup grows old.
- **Done when:** Servers that send their own are not on the list.

#### IMP-678. Draw the catalogue as a book on the desk

P3, effort S, visual

- **Problem:** The list is not the data.
- **Change:** Show the list and the data as two places.
- **Done when:** The data's place never passes through the book.

## DellPowerProtect

#### IMP-679. Recover the one server that runs everything else

P2, effort M, not visual

- **Problem:** The clean copies return in the last step.
- **Change:** Add the order: names, sign-in, then applications.
- **Done when:** Nothing starts before what it needs.

#### IMP-680. Test the vault every quarter

P2, effort M, not visual

- **Problem:** The vault is trusted until used.
- **Change:** Add a rehearsal with time and findings.
- **Done when:** The gap's open time does not grow.

#### IMP-681. Draw the map the attacker sees

P3, effort S, visual

- **Problem:** The vault is not on the network when the attack begins.
- **Change:** Show the site as it looks from a taken server beside the real one.
- **Done when:** The vault is absent from the attacker's map whenever the gap is closed.

## DellPowerProtectDD9410

#### IMP-682. Finish a job that had begun

P2, effort M, not visual

- **Problem:** A controller dies for ten minutes.
- **Change:** Add a job that must start again and one that goes on.
- **Done when:** The night's end matches the steps for the story's jobs.

#### IMP-683. Let clients send only new pieces

P2, effort M, not visual

- **Problem:** There are two ways to send a backup.
- **Change:** Add the share already known and show the load on the line.
- **Done when:** At zero known both ways send the same bytes.

#### IMP-684. Draw the eight hours as a track

P3, effort S, visual

- **Problem:** The night is a race.
- **Change:** Place jobs on the track with the finish line at eight.
- **Done when:** Late jobs are past the line in text as well.

## DellPowerProtectDDReadyNode

#### IMP-685. Ask when the second box should be ordered

P2, effort M, not visual

- **Problem:** 50 TB are due when no bay is empty.
- **Change:** Add growth and delivery time.
- **Done when:** The order date is before the full date in every cell.

#### IMP-686. Sort the jobs badly and measure it

P2, effort M, not visual

- **Problem:** Like goes with like in the story.
- **Change:** Let the reader place jobs and see the extra space.
- **Done when:** The best order is the one that the twin recommends.

#### IMP-687. Draw a block kept twice in two boxes

P3, effort S, visual

- **Problem:** Two boxes do not share pieces.
- **Change:** Highlight the same block in both.
- **Done when:** The count of doubles equals the served extra space.

## DellPowerProtectDM5500

#### IMP-688. Shrink instead of grow

P2, effort M, not visual

- **Problem:** Steps only go up.
- **Change:** Add what can be taken back when data falls, if Dell says so.
- **Done when:** The answer cites a page or reads "not found".

#### IMP-689. Order licences before or after drives

P2, effort M, not visual

- **Problem:** Ten drives are worth nothing before the cache.
- **Change:** Add a shopping order with the usable space after each purchase.
- **Done when:** The best order never buys idle space.

#### IMP-690. Draw three lines over one tank

P3, effort S, visual

- **Problem:** Fitted, allowed and licensed differ.
- **Change:** Mark all three and fill to the lowest.
- **Done when:** The fill line equals the smallest served value.

## DellPowerProtectDataManager

#### IMP-691. Back up a busy machine at lunch and at night

P2, effort M, not visual

- **Problem:** The usual way stalls a busy machine.
- **Change:** Add the time of day and the stall for both methods.
- **Done when:** The quiet machine keeps its one second.

#### IMP-692. Restore one file from the machine's copy

P2, effort M, not visual

- **Problem:** The story makes copies.
- **Change:** Add the return of a single file.
- **Done when:** The machine keeps running.

#### IMP-693. Draw the pause as a gap in the heartbeat

P3, effort S, visual

- **Problem:** 600 or 900 slow seconds are words.
- **Change:** Show a pulse that thins and stops for the pause.
- **Done when:** Gap lengths follow the served seconds.

## DellPowerProtectOne

#### IMP-694. Let two teams share one console

P2, effort M, not visual

- **Problem:** One policy is written once.
- **Change:** Add a role that may see and not change.
- **Done when:** The role's refused action is shown with the page that describes it.

#### IMP-695. Lose the system itself

P2, effort M, not visual

- **Problem:** One control plane is one thing to lose.
- **Change:** Add its loss and the way to rebuild.
- **Done when:** Backups already written stay readable in the scenario's source, or it is not built.

#### IMP-696. Draw the setting typed once and used five times

P3, effort S, visual

- **Problem:** No hand carries a value.
- **Change:** Show the one field and the places that read it.
- **Done when:** The number of places equals the served hand-offs avoided.

## DellPowerScaleCybersecurity

#### IMP-697. Let the attacker use two accounts

P2, effort M, not visual

- **Problem:** One account is locked.
- **Change:** Add a second and show what each lock saves.
- **Done when:** Files lost never fall below the one-account case.

#### IMP-698. Give the lock back to an innocent person

P2, effort M, not visual

- **Problem:** A busy user can be locked out.
- **Change:** Add the steps and time to clear it.
- **Done when:** No other user is interrupted.

#### IMP-699. Draw people at doors, one door shut

P3, effort S, visual

- **Problem:** The account is cut off and the cluster serves.
- **Change:** Show six people and their shares.
- **Done when:** Only the named person's doors close.

## DellRecoverPointForVMs

#### IMP-700. Recover four machines to the same second

P2, effort M, not visual

- **Problem:** One computer goes back.
- **Change:** Add a group and show what a mismatch does.
- **Done when:** All members land on one time mark.

#### IMP-701. Try a point before choosing it

P2, effort M, not visual

- **Problem:** The reader picks the minute before the mistake.
- **Change:** Add a test copy that runs beside the real one.
- **Done when:** The real machine does not stop during the test.

#### IMP-702. Draw the mistake as one red minute

P3, effort S, visual

- **Problem:** The machine goes back to just before it.
- **Change:** Show minutes as cells with the red one and the chosen one beside it.
- **Done when:** The chosen cell is the step's own.

## DellSafeBIOS

#### IMP-703. Change the reference when Dell ships an update

P2, effort M, not visual

- **Problem:** A lawful update changes the image as well.
- **Change:** Add an update and the moment both values agree again.
- **Done when:** A lawful update never ends as tampered.

#### IMP-704. Act on a failed verdict

P2, effort M, not visual

- **Problem:** The image is saved for study.
- **Change:** Add who is told and how the machine is kept off the network.
- **Done when:** Each action cites a product page or is marked as the company's own choice.

#### IMP-705. Draw two judges, one of them bribed

P3, effort S, visual

- **Problem:** The machine says it is healthy.
- **Change:** Put the host's claim beside the outside verdict.
- **Done when:** They disagree only on the tampered steps.

## DellSafeID

#### IMP-706. Sign in when the finger is cut

P2, effort M, not visual

- **Problem:** The finger always matches.
- **Change:** Add the fallback to a PIN and what it proves.
- **Done when:** No template leaves the chip.

#### IMP-707. Replace the main board

P2, effort M, not visual

- **Problem:** The template lives on the chip.
- **Change:** Add a board swap and the people who must enrol again.
- **Done when:** No old template exists after the swap.

#### IMP-708. Draw the same sign-in without the chip

P3, effort S, visual

- **Problem:** The reader sees the safe way only.
- **Change:** Show where a template would lie on an ordinary host.
- **Done when:** The comparison is labelled as a general case and not a product.

## DellSecureEnterpriseKeyManager

#### IMP-709. Change all keys once a year

P2, effort M, not visual

- **Problem:** Keys are fetched and never renewed.
- **Change:** Add a renewal and the drives that wait for it.
- **Done when:** No data is rewritten if the guide says so.

#### IMP-710. Put the two key servers in one rack

P2, effort M, not visual

- **Problem:** A spare answers in the last step.
- **Change:** Add a fault that takes both.
- **Done when:** Running servers go on and restarts fail.

#### IMP-711. Draw the drive's lock and the key's home

P3, effort S, visual

- **Problem:** The weak spot is a key that travels along.
- **Change:** Show the key's place in each design.
- **Done when:** In the garage step the key is not in the box.

## DellSecuredComponentVerification

#### IMP-712. Check a hundred servers and read the few that fail

P2, effort M, not visual

- **Problem:** One server is checked.
- **Change:** Add a pallet with a mismatch rate and the time for each check.
- **Done when:** With no mismatch the list is empty.

#### IMP-713. Record a lawful repair

P2, effort M, not visual

- **Problem:** Three repairs a year later look like tampering.
- **Change:** Add a repair log beside the check.
- **Done when:** Logged parts are explained and others are not.

#### IMP-714. Draw 33 parts with a tick each

P3, effort S, visual

- **Problem:** The list is long and the swap is one line.
- **Change:** Show a grid where one tile turns.
- **Done when:** The tile is the swapped module in text as well.

## DellSystemErase

#### IMP-715. Ask what proof the buyer of the server gets

P2, effort M, not visual

- **Problem:** Nine disks forget their keys.
- **Change:** Add the record that is kept and what it names.
- **Done when:** Each field comes from the guide.

#### IMP-716. Erase a disk that is already broken

P2, effort M, not visual

- **Problem:** Every disk answers in the story.
- **Change:** Add one that does not.
- **Done when:** The report never lists it as erased.

#### IMP-717. Draw the key turning to dust and the data staying

P3, effort S, visual

- **Problem:** The file from last week is unreadable and still there.
- **Change:** Show the locked data after the key is gone.
- **Done when:** The data block's size does not change.

## DellCloudIQ

#### IMP-718. Score two arrays and explain the gap

P2, effort M, not visual

- **Problem:** One score moves in the story.
- **Change:** Add a second array and the parts of each score.
- **Done when:** The parts add to the score by the served rule.

#### IMP-719. Close the loop after the advice

P2, effort M, not visual

- **Problem:** The assistant recommends and the trace ends with a notice.
- **Change:** Add the change being made and the next collection.
- **Done when:** The score rises only after new data arrives.

#### IMP-720. Draw the score as a ring with pieces missing

P3, effort S, visual

- **Problem:** The health score is one number.
- **Change:** Show a ring where each open issue takes out its own piece.
- **Done when:** The pieces taken and the score add to 100 by the served rule.

## DellIDRAC

#### IMP-721. Lose the management network for a day

P2, effort M, not visual

- **Problem:** The console is live at the end.
- **Change:** Add an outage and what the controller keeps for later.
- **Done when:** The host is unaffected.

#### IMP-722. Reset the controller while the server works

P2, effort M, not visual

- **Problem:** The host is off all through the story.
- **Change:** Add a running host and a controller restart.
- **Done when:** Host power does not change on any step.

#### IMP-723. Draw the small computer inside the big one to scale

P3, effort S, visual

- **Problem:** The controller is a whole computer.
- **Change:** Show its memory and storage beside the host's.
- **Done when:** Every figure has a source.

## DellIntegratedRackController

#### IMP-724. Let the rope lie in the wrong place

P2, effort M, not visual

- **Problem:** The drip is found at once.
- **Change:** Add a place for the leak and the delay until water reaches the rope.
- **Done when:** At the story's place the clock is the story's.

#### IMP-725. Tell drip from flood

P2, effort M, not visual

- **Problem:** Two leaks get two answers.
- **Change:** Add a slider for the rate and mark where the answer changes.
- **Done when:** The mark is the served rule.

#### IMP-726. Draw the countdown on the valve

P3, effort S, visual

- **Problem:** The valve closes after 90 or 120 seconds.
- **Change:** Put a ring that empties on it.
- **Done when:** The ring is empty when it closes.

## DellLifecycleController

#### IMP-727. Replace a card with a different model

P2, effort M, not visual

- **Problem:** The new card becomes the old one.
- **Change:** Add a different card and the settings that do not fit.
- **Done when:** Each setting is applied, skipped or refused by a cited rule.

#### IMP-728. Forget to take notes

P2, effort M, not visual

- **Problem:** The notes were taken the night before.
- **Change:** Add a change made after the last notes.
- **Done when:** The lost change is named.

#### IMP-729. Draw the notes as a card handed over

P3, effort S, visual

- **Problem:** Settings move without a person.
- **Change:** Show the card going from store to new part.
- **Done when:** The card's lines equal the restored values.

## DellOpenManageEnterprise

#### IMP-730. Exclude a server and remember why

P2, effort M, not visual

- **Problem:** Drift closes on servers in the window.
- **Change:** Add an exception with a reason and an end date.
- **Done when:** The report counts it apart from drift.

#### IMP-731. Roll one update back

P2, effort M, not visual

- **Problem:** The window ends well.
- **Change:** Add a failed server that returns to its old version.
- **Done when:** The console's count matches the truth after the next inventory.

#### IMP-732. Draw the window as a gate on a clock

P3, effort S, visual

- **Problem:** Updates wait until somebody's chosen hour.
- **Change:** Show the gate open only then.
- **Done when:** No reboot is drawn while it is shut.

## DellPowerManager

#### IMP-733. Give important servers a higher limit

P2, effort M, not visual

- **Problem:** All twenty share one limit.
- **Change:** Add two groups and see who slows first.
- **Done when:** The sum stays under the fuse.

#### IMP-734. React slowly

P2, effort M, not visual

- **Problem:** Limits act at once in the story.
- **Change:** Add the seconds until a limit works and the overshoot.
- **Done when:** The fuse's own time curve decides if it opens.

#### IMP-735. Draw one server's day under its limit

P3, effort S, visual

- **Problem:** The rack is shown and one server's experience is not.
- **Change:** Show wanted and given watts through the month's last day.
- **Done when:** Given never passes the limit.

## DellSecureConnectGateway

#### IMP-736. Let the customer say no

P2, effort M, not visual

- **Problem:** The policy approves the session.
- **Change:** Add a refusal and what support can still do.
- **Done when:** No tunnel is opened.

#### IMP-737. Run two gateways

P2, effort M, not visual

- **Problem:** One gateway restarts in a scenario.
- **Change:** Add a second and show what is not lost.
- **Done when:** An alert is delivered once.

#### IMP-738. Draw every arrow's tail on the customer's side

P3, effort S, visual

- **Problem:** All connections start inside.
- **Change:** Mark the tail of each arrow with a dot.
- **Done when:** No dot is ever on Dell's side.

## DellSmartFabricManager

#### IMP-739. Add a rack to a running fabric

P2, effort M, not visual

- **Problem:** The intent is set once.
- **Change:** Change one of the nine values and show the new lines only.
- **Done when:** Lines for old switches stay the same where the rule allows.

#### IMP-740. Lose the manager after the push

P2, effort M, not visual

- **Problem:** Switches carry their own configuration.
- **Change:** Add its loss and what still works.
- **Done when:** Traffic goes on.

#### IMP-741. Draw nine values becoming many lines

P3, effort S, visual

- **Problem:** The reader sees two counters.
- **Change:** Fan the nine out to the switches with counts.
- **Done when:** The counts equal `configLinesDerived`.

## DellDataLakehouse

#### IMP-742. Ask the same question twice

P2, effort M, not visual

- **Problem:** The query runs once.
- **Change:** Add a result cache or a stored view if the product has it.
- **Done when:** The second answer is equal and its freshness is stated.

#### IMP-743. Let one source be away

P2, effort M, not visual

- **Problem:** Three sources answer.
- **Change:** Add a source that fails.
- **Done when:** The query ends with an error and never with a wrong answer.

#### IMP-744. Draw 24 billion rows shrinking to 65

P3, effort S, visual

- **Problem:** The reduction is the story.
- **Change:** Use a log scale bar for rows left after each step.
- **Done when:** The last bar reads 65.

## DellDesksideAgenticAI

#### IMP-745. Let a document give orders

P2, effort M, not visual

- **Problem:** The policy refuses a tool call.
- **Change:** Add a file whose text tells the agent to send data away.
- **Done when:** The action is refused by policy and not by the model's good sense.

#### IMP-746. Keep a log that somebody can check

P2, effort M, not visual

- **Problem:** Each decision is shown once.
- **Change:** Add a record of requests, rules and results.
- **Done when:** Every executed action has one line.

#### IMP-747. Draw the line at the desk

P3, effort S, visual

- **Problem:** The price of staying local is a queue.
- **Change:** Show tasks waiting and the one in work.
- **Done when:** The line's length is the served queue.

## DellPrivateCloud

#### IMP-748. Move one workload back

P2, effort M, not visual

- **Problem:** Some move to a second hypervisor.
- **Change:** Add the return with its time.
- **Done when:** Downtime is counted in both ways by the same rule.

#### IMP-749. Fill compute and not storage

P2, effort M, not visual

- **Problem:** Storage doubles in the story.
- **Change:** Add the other case.
- **Done when:** No disk is added when only servers are needed.

#### IMP-750. Draw the hypervisor as a shelf that slides out

P3, effort S, visual

- **Problem:** The layer can be changed.
- **Change:** Show the shelf leaving and another coming in under the same workloads.
- **Done when:** The workloads' count does not change.

## DellVxRail

#### IMP-751. Lose a node in the first hour

P2, effort M, not visual

- **Problem:** The first run always completes.
- **Change:** Add a fault during the build.
- **Done when:** The cluster is either built or cleanly not built.

#### IMP-752. Stretch the cluster over two rooms

P2, effort M, not visual

- **Problem:** Two-node sites are covered.
- **Change:** Add a stretched layout with its witness.
- **Done when:** The loss of one room keeps the data if the rule says so.

#### IMP-753. Draw the first run as a relay

P3, effort S, visual

- **Problem:** One part hands over to the next.
- **Change:** Show who is working at each step and who waits.
- **Done when:** Exactly the served regions are working.

## DellCircularDesign

#### IMP-754. Ask what spare parts a longer life needs

P2, effort M, not visual

- **Problem:** A battery swap and a deferral appear and the store room does not.
- **Change:** Add the parts to keep for 5,000 devices and what is left over at the end.
- **Done when:** Parts made, used and left over balance.

#### IMP-755. Change the share that comes back

P2, effort M, not visual

- **Problem:** Take-back is one figure.
- **Change:** Add a slider for devices never returned.
- **Done when:** At the trace's share nothing changes and lost mass grows with the slider.

#### IMP-756. Draw one kilogram's journey

P3, effort S, visual

- **Problem:** The ledger is in tonnes for 5,000 devices.
- **Change:** Follow one kilogram through all steps.
- **Done when:** Its parts add to one.

## DellPeakShift

#### IMP-757. Shift a whole floor of laptops

P2, effort M, not visual

- **Problem:** One laptop saves little.
- **Change:** Add a count and the building's peak.
- **Done when:** With one laptop the saving is the trace's.

#### IMP-758. Ask what it costs the battery

P2, effort M, not visual

- **Problem:** The pack is used more each day.
- **Change:** Add the wear from `twinkit/battery_aging.py`.
- **Done when:** Wear is labelled an estimate beside the money saved.

#### IMP-759. Draw the day's price under the charge line

P3, effort S, visual

- **Problem:** Three times of day have three prices.
- **Change:** Put price and charge on one time axis.
- **Done when:** Charging is zero in the dear hours.

## NvidiaDLSS

#### IMP-760. Choose quality for the reader's own screen

P2, effort M, not visual

- **Problem:** The story is 4K at 240 Hz.
- **Change:** Add other screens with their rendered share.
- **Done when:** The 4K case is the trace.

#### IMP-761. Show when generated frames do not help

P2, effort M, not visual

- **Problem:** Input is read 59 times a second.
- **Change:** Add a slider for the base rate and mark where it falls too low.
- **Done when:** The mark cites NVIDIA's advice or is the reader's own.

#### IMP-762. Draw sixteen tiles with one real

P3, effort S, visual

- **Problem:** Fifteen sixteenths are inferred.
- **Change:** Show the tiles for four frames.
- **Done when:** One tile in sixteen is solid.

## NvidiaMIG

#### IMP-763. Give a tenant two slices

P2, effort M, not visual

- **Problem:** One tenant gets one instance.
- **Change:** Add a job that needs more and explain why it cannot span them.
- **Done when:** The answer cites NVIDIA's guide.

#### IMP-764. Bill by the slice

P2, effort M, not visual

- **Problem:** Idle capacity next door cannot be lent.
- **Change:** Add a price per slice-hour and who pays for idle time.
- **Done when:** The bill's units add to the whole GPU.

#### IMP-765. Draw the GPU as a cut cake with its leftover

P3, effort S, visual

- **Problem:** Three slices of two and one of one fill the compute and not always the memory.
- **Change:** Show both cuts with what is left.
- **Done when:** The leftover equals the served remainder.

## NvidiaGeForceNOW

#### IMP-766. Play from farther away

P2, effort M, not visual

- **Problem:** The round trip has one distance.
- **Change:** Add a distance slider.
- **Done when:** Only the network stages change.

#### IMP-767. Share the home line with a film

P2, effort M, not visual

- **Problem:** The path narrows in one scenario.
- **Change:** Add a second user who takes bandwidth.
- **Done when:** The stream's rate never passes what is left.

#### IMP-768. Draw the same click from three distances

P3, effort S, visual

- **Problem:** The network's share depends on where you sit.
- **Change:** Show three strips under each other.
- **Done when:** Only the network pieces differ in length.

## NvidiaNIM

#### IMP-769. Update the model without a gap

P2, effort M, not visual

- **Problem:** Two hosts start from nothing.
- **Change:** Add a second version beside the first.
- **Done when:** Requests are answered on every step.

#### IMP-770. Fill the cache before the night

P2, effort M, not visual

- **Problem:** The first start downloads 30 GB.
- **Change:** Add a step that fills it early.
- **Done when:** The later start moves no bytes.

#### IMP-771. Draw the empty image and the heavy weights apart

P3, effort S, visual

- **Problem:** The image holds no weights.
- **Change:** Show both with their sizes.
- **Done when:** The sizes are the served ones.

## NvidiaOmniverse

#### IMP-772. Let two people edit one layer

P2, effort M, not visual

- **Problem:** Each tool has its own layer.
- **Change:** Add two edits of one value in one file.
- **Done when:** The result states who loses and why layers avoid it.

#### IMP-773. Find who set this value

P2, effort M, not visual

- **Problem:** The stronger opinion wins.
- **Change:** Add a question box for a property that lists every opinion in order.
- **Done when:** The first in the list is the value shown.

#### IMP-774. Draw layers as sheets of glass

P3, effort S, visual

- **Problem:** A muted layer brings the old value back.
- **Change:** Stack the sheets and lift one out.
- **Done when:** The value read from above equals the composed one.

## NvidiaRunAI

#### IMP-775. Plan next quarter's quotas

P2, effort M, not visual

- **Problem:** Quotas are fixed for the day.
- **Change:** Let the reader change them and run the day again.
- **Done when:** The sum of quotas stays at the pool's 32.

#### IMP-776. Let a job ask for too much

P2, effort M, not visual

- **Problem:** Jobs ask for what they use.
- **Change:** Add one that holds idle GPUs.
- **Done when:** Idle and held time is shown by project.

#### IMP-777. Draw loans as a dotted border

P3, effort S, visual

- **Problem:** Ten GPUs are on loan.
- **Change:** Mark each with the owner's colour inside the borrower's.
- **Done when:** The marks equal `gpusBorrowed`.

## NvidiaTriton

#### IMP-778. Give two models one GPU

P2, effort M, not visual

- **Problem:** One model is served.
- **Change:** Add a second with its own queue.
- **Done when:** GPU time in use never passes the clock.

#### IMP-779. Answer the important request first

P2, effort M, not visual

- **Problem:** The queue is in order of arrival.
- **Change:** Add the documented priority levels.
- **Done when:** No request is dropped in the healthy case.

#### IMP-780. Draw a bus that waits two minutes

P3, effort S, visual

- **Problem:** The batch waits up to 2 ms.
- **Change:** Show seats filling and the door closing.
- **Done when:** Seats taken equal `batchOnGpu`.
