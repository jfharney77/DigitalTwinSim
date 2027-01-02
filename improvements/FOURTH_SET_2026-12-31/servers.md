# Servers, racks and accelerators: IMP-301 to IMP-483

183 of the 1,000 items of the [fourth set](README.md), 2026-12-31. None is built.

## DellPowerEdgeC6600

#### IMP-301. A cable plan for four sleds in one chassis

P2, effort M, not visual

- **Problem:** The story counts shared supplies and fans but not what each sled still needs on its own: network, management and power cables.
- **Change:** Add a small table that counts cables for one C6600 and for four 1U servers, from Dell's manual.
- **Done when:** The table's totals are computed from the per-sled counts and a test checks both columns.

#### IMP-302. Start the four sleds in every order

P2, effort M, not visual

- **Problem:** The trace powers on sled 1 first and sled 4 last, one order of many.
- **Change:** Add a control that picks the start order and recomputes when each sled begins serving and the peak draw on the two supplies.
- **Done when:** All 24 orders end with four sleds serving, and the page names the order with the lowest peak.

#### IMP-303. Show how many seconds each sled has been in service

P3, effort S, visual

- **Problem:** Four boots run on four clocks, and a reader has to hold the offsets in mind.
- **Change:** Draw four short service bars under the chassis, one per sled, filled from the trace clock.
- **Done when:** On the step where sled 3 is replaced, its bar shows the gap and the other three do not.

## DellPowerEdgeHS5610

#### IMP-304. A day's work list for a whole aisle

P2, effort M, not visual

- **Problem:** The twin follows one DIMM swap, while the cold-aisle build is bought for fleets.
- **Change:** Add a planner that takes a number of servers and repairs a week and returns minutes spent in each aisle for both builds.
- **Done when:** At one server and one DIMM the planner returns exactly the trace's own minutes.

#### IMP-305. Draw the technician's heat exposure

P3, effort S, visual

- **Problem:** The trace serves cold-aisle and hot-aisle temperatures but the reader sees only minutes.
- **Change:** Add a two-tone bar that splits each repair's minutes by the temperature they are spent in.
- **Done when:** The bar's two parts add to the repair time served by the engine on every step.

#### IMP-306. Say when the blind-mate rail costs more than it saves

P3, effort M, not visual

- **Problem:** The twin explains the benefit and does not ask what the rail is worth.
- **Change:** Let the reader enter a rail price and an hourly rate and return the number of repairs needed to pay it back.
- **Done when:** The price field starts empty and the page gives no answer until the reader fills it in.

## DellPowerEdgeM9825

#### IMP-307. Lose a power shelf at full load

P2, effort L, not visual

- **Problem:** The trace ends with 36,864 cores online and never removes the shelves that pay for them.
- **Change:** Add a failure scenario that drops one shelf and works out how many sleds must be capped or stopped.
- **Done when:** Watts drawn never exceed the remaining shelf capacity on any step, and the healthy trace is unchanged.

#### IMP-308. Stop one coolant pump under the same load

P2, effort M, not visual

- **Problem:** The story says the coolant can pay for the cores, and the flow is never reduced.
- **Change:** Add a flow slider that returns the coolant rise and the largest number of cores it can carry.
- **Done when:** The result at design flow equals the trace's own coolant rise.

#### IMP-309. Draw one node's place among 72

P3, effort S, visual

- **Problem:** 36,864 cores is too large to picture.
- **Change:** Zoom from one core's socket to its node, sled and rack in four frames.
- **Done when:** The counts multiply to the served total.

## DellPowerEdgeMX7000

#### IMP-310. Replace a sled with a different model

P2, effort M, not visual

- **Problem:** The story swaps like for like, and profiles carry settings that a different processor may refuse.
- **Change:** Add a scenario where the new sled is another generation and list which profile settings still apply.
- **Done when:** Every setting is marked carried, adapted or refused, with the Dell page it was read from.

#### IMP-311. What happens to an address pool that runs dry

P2, effort M, not visual

- **Problem:** Identities come from a reserved pool and the trace never nears its end.
- **Change:** Add a small pool calculator for slots, network ports and growth, with the step at which the next profile cannot be made.
- **Done when:** A test reserves one address too many and the calculator refuses it by name.

#### IMP-312. Draw free slots as seats already booked

P3, effort S, visual

- **Problem:** A profile can belong to a slot with no sled in it.
- **Change:** Show booked empty slots apart from free ones.
- **Done when:** The booked ones equal `profilesAttached` with no sled present.

## DellPowerEdgeR260

#### IMP-313. Time the rebuild for the large disk that dies

P2, effort M, not visual

- **Problem:** The story ends when a large disk dies and does not say how long the server is exposed.
- **Change:** Use the shared drive model in `twinkit/hdd.py` to give a rebuild time range for the sizes this server takes.
- **Done when:** The range is labelled an estimate and matches `PhysicsME5` for the same drive within one percent.

#### IMP-314. A what-if for the depth of the reader's own cabinet

P2, effort M, not visual

- **Problem:** The twin compares two servers in one cabinet of fixed depth.
- **Change:** Add a depth choice in the what-if so the reader can enter a cabinet and see which builds close the door.
- **Done when:** The story's own cabinet appears as one of the cells and gives the same verdict.

#### IMP-315. Say what the shorter server gave up, in one line

P3, effort S, not visual

- **Problem:** The README notes that the loss of large sliding disks is the twin's own reading.
- **Change:** Put that label beside the sentence on the page, not only in the README.
- **Done when:** The step text carries the words "this twin's reading" at all reading levels.

## DellPowerEdgeR360

#### IMP-316. Let the closet warm up on a weekend

P2, effort M, not visual

- **Problem:** The air conditioner trips at noon on a working day when somebody may notice.
- **Change:** Add a start time and a response time, and show whether anyone arrives before the class limit is passed.
- **Done when:** At the default values the crossing time equals the trace's 1.83 hours.

#### IMP-317. A closet with two servers in it

P2, effort M, not visual

- **Problem:** The heat model carries one server's watts.
- **Change:** Add a count of equal servers and recompute the time to 35 °C.
- **Done when:** Doubling the heat shortens the time in the way the served equation predicts, checked in a test.

#### IMP-318. Draw the closet's temperature against all three class lines

P3, effort S, visual

- **Problem:** The ceilings for A2, A3 and A4 appear as numbers on separate steps.
- **Change:** Plot the room curve once with the three lines on it and a dot for the current step.
- **Done when:** The dot crosses each line on the same step where the trace reports it.

## DellPowerEdgeR470

#### IMP-319. Search the rules backwards from the processor

P2, effort M, not visual

- **Problem:** The reader tries one build at a time and is told yes or no.
- **Change:** Add a view that starts from a processor and lists every cage, fan and heat sink Dell's table allows for it.
- **Done when:** The list contains exactly the supported cells of the served tables, checked by a test.

#### IMP-320. Show which rule table each refusal came from

P2, effort M, not visual

- **Problem:** A refused build names the rule in words and the reader cannot reach the table cell.
- **Change:** Link each verdict to its row and column with the page it was read from.
- **Done when:** Every refusal in the trace opens a cell that says the same thing.

#### IMP-321. Draw all builds on one grid

P3, effort S, visual

- **Problem:** Eleven steps are eleven answers.
- **Change:** Put processors down, fronts across and the needed fan in the cell.
- **Done when:** The grid equals the served matrix and marks the present step.

## DellPowerEdgeR4715

#### IMP-322. Let the reader choose what the cores are for

P2, effort M, not visual

- **Problem:** The story rests on one database test and its data either fits in memory or does not.
- **Change:** Add a slider for the share of data held in memory, interpolating between the two measured cases, labelled as interpolation.
- **Done when:** Both ends of the slider return the published results exactly.

#### IMP-323. Work per euro or dollar for each core count

P2, effort M, not visual

- **Problem:** The last eight cores add little in one case, and the reader would next ask what they cost.
- **Change:** Add a price field per processor and return work per unit of money, with no default prices invented.
- **Done when:** With empty prices the table shows work only and says why.

#### IMP-324. Draw the cache beside the cores

P3, effort S, visual

- **Problem:** The README says that linking the jump at 24 cores to the doubled cache is the twin's reading.
- **Change:** Show a cache bar next to each processor and print that label under it.
- **Done when:** The bar lengths come from served data and the label appears wherever the link is made.

## DellPowerEdgeR570

#### IMP-325. Add the next workload by hand

P2, effort M, not visual

- **Problem:** The fleet is packed from a fixed list, so the reader cannot test their own next server.
- **Change:** Let the reader add one workload with cores and memory and see where it lands or that a new server opens.
- **Done when:** The addition uses the engine's own first-fit rule and leaves the default trace unchanged.

#### IMP-326. Show the fleet's headroom for a software update

P2, effort M, not visual

- **Problem:** The loss panel covers a failed server but not a planned restart of each one in turn.
- **Change:** Add a rolling-restart check that empties one server at a time and reports whether the rest can hold its work.
- **Done when:** The check fails for the four-server default if and only if the loss panel also reports a shortage.

#### IMP-327. Colour each server by what filled it first

P3, effort S, visual

- **Problem:** Servers open because memory or cores ran out, and that reason is in the text only.
- **Change:** Tint every server in the rack by its binding resource with a small key.
- **Done when:** The tint matches the reason the engine serves for each opened server.

## DellPowerEdgeR5715

#### IMP-328. Fit three jobs into one night

P2, effort M, not visual

- **Problem:** Ingest, restore and verify are timed one after the other on idle disks.
- **Change:** Add a night planner that overlaps jobs and shares the disks between them.
- **Done when:** With one job in the plan it returns that job's trace time.

#### IMP-329. What one dead drive does to the week-long verify

P2, effort M, not visual

- **Problem:** The verify runs for about a week, which is long enough to meet a drive failure.
- **Change:** Add a scenario where a drive is replaced during the verify and the rebuild competes for the disks.
- **Done when:** Bytes read by verify and rebuild add to no more than the modelled drive rate at any time.

#### IMP-330. Print the time in the reader's words

P3, effort S, visual

- **Problem:** 1.63 hours and 12.1 minutes sit beside each other and are slow to compare.
- **Change:** Add a plain phrase under each clock, such as "before lunch" or "until next week", chosen by rule.
- **Done when:** The rule is tested at its boundaries and never changes a number.

## DellPowerEdgeR640

#### IMP-331. Count network ports for twenty thin servers

P2, effort M, not visual

- **Problem:** Halving the height doubles the servers per rack and also doubles cables and switch ports.
- **Change:** Add a rack sum of ports, cables and power cords for 20 R640 against 10 R740 and 20 R740.
- **Done when:** The sums follow from per-server counts read in Dell's manuals and are tested.

#### IMP-332. Ask how hot the 1U version runs at the same work

P2, effort M, not visual

- **Problem:** The ledger shows lost card slots and not the fan power that smaller fans need.
- **Change:** Add a fan-power comparison using `twinkit/flow.py` with Dell's fan counts, labelled an estimate.
- **Done when:** The estimate names every input and the R740 figure equals that twin's own.

#### IMP-333. Draw the card slots that were given up

P3, effort S, visual

- **Problem:** The price of half the height is a hundred slots.
- **Change:** Show the lost slots as faint outlines beside the thin servers.
- **Done when:** The outlines equal the ledger's difference.

## DellPowerEdgeR650

#### IMP-334. Name the cards that now fit in the three slots

P2, effort S, not visual

- **Problem:** The story says all three slots stay free and does not say what a buyer would put there.
- **Change:** Add three example loads for the slots, each with a source for the card's size.
- **Done when:** Each example is accepted or refused by the slot rules served in the trace.

#### IMP-335. What the front controller costs in air

P2, effort M, not visual

- **Problem:** Moving the RAID controller to the front puts a warm part before the processors.
- **Change:** Add a small estimate of the preheat with its inputs shown.
- **Done when:** The page calls it an estimate and the input watts come from a cited page.

#### IMP-336. Show the same server with the controller in a slot

P3, effort S, visual

- **Problem:** The gain is a slot that is not used, which is hard to see in one drawing.
- **Change:** Add a toggle that draws the older layout with one slot taken.
- **Done when:** The toggle changes only the drawing and is labelled "for comparison".

## DellPowerEdgeR6525

#### IMP-337. Let a program span two neighbourhoods

P2, effort M, not visual

- **Problem:** The twin explains one, two or four memory areas and the tests keep work inside one.
- **Change:** Add a control for how many cores a program uses and report how much of its memory becomes remote.
- **Done when:** With one neighbourhood per socket the remote share is zero until the program exceeds the socket.

#### IMP-338. Suggest a setting for three common jobs

P2, effort M, not visual

- **Problem:** The reader learns what the setting does and not when to use it.
- **Change:** Add cards for virtual machines, a database and a simulation, each with the vendor guidance that was read.
- **Done when:** Every suggestion cites a page or is marked as the twin's reading.

#### IMP-339. Draw the distance each core reaches as an arc

P3, effort S, visual

- **Problem:** Near and far memory are text and colour today.
- **Change:** On hover of a core block, draw arcs to its own channels and count them.
- **Done when:** The arc count equals channels per neighbourhood at each setting and works from the keyboard.

## DellPowerEdgeR660

#### IMP-340. Cap the processors and watch the fans

P2, effort M, not visual

- **Problem:** The fans' own share grows fastest, which suggests that a small cap saves more than its watts.
- **Change:** Add a power cap slider and show processor and fan savings separately.
- **Done when:** The ledger of watts still closes at every slider position.

#### IMP-341. A warmer room for the same full load

P2, effort M, not visual

- **Problem:** The ledger is shown for one room temperature.
- **Change:** Add three room temperatures and recompute the fan share.
- **Done when:** At the story's temperature the ledger is identical to the trace.

#### IMP-342. Draw the ledger's growth as stacked areas

P3, effort S, visual

- **Problem:** The reader compares sixteen ledgers step by step.
- **Change:** Add one chart with each part's watts stacked over the trace.
- **Done when:** The stack's height equals the served total on every step.

## DellPowerEdgeR660xs

#### IMP-343. Take the room's altitude from a place name

P2, effort S, not visual

- **Problem:** The reader must know their altitude in metres to use the room page.
- **Change:** Add a short list of cities with cited altitudes beside the slider.
- **Done when:** Picking a city sets the slider and no network request is made.

#### IMP-344. Say what the lost degrees cost in cooling

P2, effort M, not visual

- **Problem:** The lesson ends with lost degrees and not with what a cooler room means.
- **Change:** Add the change in cooling power for one degree, from a cited rule of thumb with its range.
- **Done when:** The result shows a range, not one number.

#### IMP-345. Draw the same server by the sea and on a mountain

P3, effort S, visual

- **Problem:** The class is worth less as the air thins.
- **Change:** Show two rooms with the degrees that remain in each.
- **Done when:** The degrees are the engine's at those altitudes.

## DellPowerEdgeR6615

#### IMP-346. Price the empty-board upgrade

P2, effort M, not visual

- **Problem:** Growing a full board means removing every module, and the page counts modules, not money.
- **Change:** Add price fields per module size and a resale share, both left for the reader.
- **Done when:** With equal prices the cheapest path is the one that removes the fewest modules.

#### IMP-347. When does memory speed per core stop mattering

P2, effort M, not visual

- **Problem:** Per-core speed falls from 28.8 to 3.6 GB/s and the twin does not say who notices.
- **Change:** Add a slider for how much memory traffic a program makes per core and mark the core count where it saturates.
- **Done when:** The mark moves to 128 cores when the demand is 3.6 GB/s.

#### IMP-348. Show removed modules leaving the board

P3, effort S, visual

- **Problem:** The modules taken out are a counter in this story.
- **Change:** Draw them in a tray beside the server as the upgrade step plays.
- **Done when:** The tray holds exactly `modulesRemoved` items.

## DellPowerEdgeR670

#### IMP-349. Pin the program to the socket with the card

P2, effort M, not visual

- **Problem:** Half the bytes cross between processors when data is striped.
- **Change:** Add a control for where the reading program runs and count crossings for both the data and the program.
- **Done when:** Aligned data with a badly placed program shows crossings above zero.

#### IMP-350. Fill only some of the twenty-two bays

P2, effort M, not visual

- **Problem:** The lane map assumes a full front.
- **Change:** Let the reader fit fewer drives and see which slots regain lanes, if Dell's guide allows it.
- **Done when:** Lane demand never exceeds 88 per processor and every refused build names its rule.

#### IMP-351. A seat map of lanes for each processor

P3, effort S, visual

- **Problem:** 76 and 60 of 88 lanes are numbers in a table.
- **Change:** Draw 88 cells per processor, filled by device colour with the spare cells empty.
- **Done when:** The filled cells equal `lanesDemand` for each processor.

## DellPowerEdgeR6715

#### IMP-352. Ask what the slower bus costs a real program

P2, effort M, not visual

- **Problem:** The trade is stated as a bandwidth ceiling, which few programs reach.
- **Change:** Add a slider for the share of time spent waiting on memory and return the slowdown from 12 to 24 modules.
- **Done when:** A program that never waits shows no slowdown.

#### IMP-353. Warn about fills Dell does not list

P2, effort S, not visual

- **Problem:** The trace shows a thirteenth DIMM refused, and the reader can wonder about others.
- **Change:** Add a grid of 1 to 24 modules with each count marked listed or not listed.
- **Done when:** The grid matches Dell's two lists in the backend data.

#### IMP-354. Show capacity and speed as a path

P3, effort S, visual

- **Problem:** The reader sees two counters move in opposite directions.
- **Change:** Plot each fill as a point with capacity across and bandwidth up, joined in trace order.
- **Done when:** The turn at twelve modules is visible and labelled from served values.

## DellPowerEdgeR6725

#### IMP-355. Hold the room class and let the chassis move

P2, effort M, not visual

- **Problem:** The nearest-order panel changes one part. A buyer may have a fixed room and free choice of the rest.
- **Change:** Add a list of all orders legal in the reader's room, sorted by processor watts.
- **Done when:** Every listed order is legal in the served tables and none is missing.

#### IMP-356. What the building must supply for liquid

P2, effort M, not visual

- **Problem:** The liquid build moves the processors' heat into water and stops at the server's edge.
- **Change:** Add the flow a rack of these servers needs, using `twinkit/fluids.py`.
- **Done when:** The flow for one server closes the twin's own heat ledger.

#### IMP-357. Draw hoses only when the order needs them

P3, effort S, visual

- **Problem:** Liquid or air is decided by the processor picked.
- **Change:** Let the hoses appear as the 500 W part is chosen and go when a smaller one is.
- **Done when:** The hoses follow the served verdict in every order.

## DellPowerEdgeR740

#### IMP-358. Time the same repair with a spare server ready

P2, effort M, not visual

- **Problem:** The repair costs a shutdown and a second power-on, and many sites would move the work first.
- **Change:** Add a path where workloads move away before the shutdown and count the seconds users notice.
- **Done when:** The server's own off time is the same in both paths.

#### IMP-359. Say how often this repair is likely

P2, effort S, not visual

- **Problem:** The cost of one shutdown is clear and its chance is not.
- **Change:** Add an estimate of boot-drive failures per hundred servers a year, from a cited study.
- **Done when:** The figure carries its source and range and the trace does not use it.

#### IMP-360. Show a clock on the lid

P3, effort S, visual

- **Problem:** The open-lid time is the heart of the story and is a ledger row.
- **Change:** Draw the elapsed minutes on the lid while it is off.
- **Done when:** The clock starts and stops on the steps where the lid does.

## DellPowerEdgeR740xd

#### IMP-361. Fill the three drive places in a different order

P2, effort M, not visual

- **Problem:** The middle drives are the ones the fans answer for, and the trace fits them all.
- **Change:** Let the reader fit front, middle and rear separately and recompute the fan demand.
- **Done when:** With all three fitted the result equals the trace.

#### IMP-362. Ask what the middle drives cost per terabyte

P2, effort M, not visual

- **Problem:** Four drives over the processors add space and fan power.
- **Change:** Return fan watts per added terabyte for each place, labelled an estimate.
- **Done when:** The three shares add to the fan watts above the front-only build.

#### IMP-363. Draw air warming as it passes each row

P3, effort S, visual

- **Problem:** The reason the middle matters is the air it gets.
- **Change:** Tint the air path in three stages from front to back with degrees printed.
- **Done when:** The printed degrees come from the engine and rise in the air's direction.

## DellPowerEdgeR750

#### IMP-364. Pull the wrong boot drive

P2, effort M, not visual

- **Problem:** The story assumes the right card is pulled.
- **Change:** Add a failure path where the healthy drive is removed and the server loses its boot pair.
- **Done when:** The path names which light or message should have prevented it, with Dell's manual cited.

#### IMP-365. Count what else can be changed while it runs

P2, effort S, not visual

- **Problem:** The boot drive is one part of several that slide out.
- **Change:** Add a list of parts with "can be changed running" read from the manual.
- **Done when:** Every row has a manual page and a test checks no row lacks one.

#### IMP-366. Put the two generations' repair on one timeline

P3, effort S, visual

- **Problem:** This twin and the R740's tell two halves of one comparison.
- **Change:** Add a strip with both repairs drawn to the same minute scale.
- **Done when:** The R740 half reads that twin's numbers through a checked copy, so a change there fails a test.

## DellPowerEdgeR7515

#### IMP-367. Spend the 32 card lanes

P2, effort M, not visual

- **Problem:** The story leaves 32 lanes for cards and stops.
- **Change:** Let the reader fill them with network cards and compare their speed with the 24 drives.
- **Done when:** The lane sum never passes 128 and the slower side is named.

#### IMP-368. Compare with two processors and half the drives each

P2, effort M, not visual

- **Problem:** The advantage claimed is that no lane is stranded on a second socket.
- **Change:** Add a two-socket view that shows lanes that only the other processor can reach.
- **Done when:** The one-socket count of stranded lanes is zero in the engine.

#### IMP-369. Number the drives by the lanes they own

P3, effort S, visual

- **Problem:** 24 drives times four lanes is arithmetic the reader must do.
- **Change:** Print each drive's lane range on hover and in the keyboard description.
- **Done when:** The 24 ranges cover 96 lanes with no overlap.

## DellPowerEdgeR7525

#### IMP-370. Show when the lost link is missed

P2, effort M, not visual

- **Problem:** The story gives up one link of four to gain 32 lanes.
- **Change:** Add a slider for traffic between the processors and mark the point where three links fill.
- **Done when:** At zero traffic the three-link build is never the slower one.

#### IMP-371. Choose by drives needed, not by link count

P2, effort M, not visual

- **Problem:** The reader asks how many drives they can have.
- **Change:** Add a field for drives wanted that returns the smallest number of links to give up.
- **Done when:** The answer matches the lane sum for every drive count from 1 to 24.

#### IMP-372. Name the new owner of each lane

P3, effort S, visual

- **Problem:** 32 lanes move from a link to devices.
- **Change:** List them by number with owner before and after.
- **Done when:** Each lane has one owner in each column.

## DellPowerEdgeR760

#### IMP-373. Draw the power curve over the whole start

P2, effort M, not visual

- **Problem:** The story speaks of a jet-engine moment for the fans and gives watts per step.
- **Change:** Add one curve of watts and fan percent over time with the steps marked.
- **Done when:** The curve passes through every served step value.

#### IMP-374. Let a start stop at the first fault

P2, effort M, not visual

- **Problem:** Three healthy start modes exist and no start fails.
- **Change:** Add a scenario where one DIMM fails training and the server starts without it, as Dell's manual describes.
- **Done when:** Memory at the end equals the fitted total minus the failed module, and the normal trace is unchanged.

#### IMP-375. Light the part that the server is waiting for

P3, effort S, visual

- **Problem:** Several parts glow at once during a start.
- **Change:** Ring the one part whose work sets the length of the current step.
- **Done when:** Each step names one such part and the longest steps are memory training and the inventory.

## DellPowerEdgeR760Thermal

#### IMP-376. Show the last ten runs side by side

P2, effort M, not visual

- **Problem:** Each change replaces the previous run.
- **Change:** Keep a short history in the page with peak temperature, fan watts and energy for each run.
- **Done when:** Clicking a row restores that run's inputs exactly.

#### IMP-377. Fit the fan and heat constants from a reader's log

P2, effort L, not visual

- **Problem:** Constants are estimates and the twin cannot learn from a real server.
- **Change:** Accept a CSV of inlet, fan speed and power and fit two constants, showing the error.
- **Done when:** A synthetic log made by the engine returns the constants that made it within one percent.

#### IMP-378. Draw the loop as a diagram with live numbers

P3, effort M, visual

- **Problem:** Power, heat and fan speed chase each other and the reader sees separate charts.
- **Change:** Add a ring of four boxes with the present value on each arrow.
- **Done when:** The values equal the trace at the cursor and the ring fits on a phone.

## DellPowerEdgeR760xa

#### IMP-379. Share four GPUs among four people

P2, effort M, not visual

- **Problem:** The trace runs one job on all cards.
- **Change:** Add a case of four separate jobs and show that the crossing between sockets no longer matters.
- **Done when:** Exchange traffic is zero and GPU power is the same as in the trace.

#### IMP-380. Load weights from a drive on the wrong socket

P2, effort M, not visual

- **Problem:** The engine knows which riser belongs to which processor and the load step ignores the drive's place.
- **Change:** Add the drive's socket as an input to the weight-loading time.
- **Done when:** With the drive on the near socket the time is unchanged.

#### IMP-381. Show the air's temperature as it passes the cards

P3, effort S, visual

- **Problem:** The processors breathe what the cards have warmed, and the rise is one counter.
- **Change:** Print the air temperature at three points along the chassis.
- **Done when:** The last point equals room plus `processorInletAboveRoomC`.

## DellPowerEdgeR760xd2

#### IMP-382. Rank the changes that quiet the fans

P2, effort M, not visual

- **Problem:** A rear disk holds the fans up, and the twin does not list what would free them.
- **Change:** Add a list of single changes with the fan duty after each.
- **Done when:** Each row is a real engine run and the best row is at the top.

#### IMP-383. Fewer disks, same space

P2, effort M, not visual

- **Problem:** The reader can ask whether larger disks would let a row stay empty.
- **Change:** Add a drive size field and show fan duty for the same total space with fewer drives.
- **Done when:** Total space is held constant to within one drive.

#### IMP-384. Draw the disks' noise and the fans' noise apart

P3, effort S, visual

- **Problem:** This server has 24 to 28 spinning disks and loud fans.
- **Change:** Add a sound estimate for both with the shared acoustic code, if a source for disk noise is found.
- **Done when:** Without a source the panel is not built and the README says so.

## DellPowerEdgeR760xs

#### IMP-385. Put the table row's name beside the verdict

P2, effort S, not visual

- **Problem:** The lowest number in a row decides, and the reader sees only the result.
- **Change:** Print the row and column names used for each step.
- **Done when:** A reader can find every printed limit in the linked Dell table.

#### IMP-386. Plan for next year's order

P2, effort M, not visual

- **Problem:** A buyer may add a boot card or GPU later.
- **Change:** Add a second build to the page and give the room limit that holds for both.
- **Done when:** The joint limit equals the lower of the two single limits.

#### IMP-387. Draw the one change as a swap

P3, effort S, visual

- **Problem:** The best single change is named in words.
- **Change:** Show the part leaving and the new one arriving with degrees gained.
- **Done when:** The gain equals the served difference of the two limits.

## DellPowerEdgeR7615

#### IMP-388. Move the same DIMMs to the next generation

P2, effort M, not visual

- **Problem:** The 6400 label is wasted on this processor and would not be on the next.
- **Change:** Add a view of the same modules in the R7715 with the speed each processor gives.
- **Done when:** Both speeds come from the two twins' sourced tables.

#### IMP-389. Show GPU rules as one decision tree

P2, effort M, not visual

- **Problem:** Three GPU refusals are met on three separate steps.
- **Change:** Draw the rules as a short tree that ends in a build.
- **Done when:** Every path through the tree gives the same verdict as the engine.

#### IMP-390. Put both speeds on the module

P3, effort S, visual

- **Problem:** The label and the running speed are in separate counters.
- **Change:** Draw a label on the DIMM with the printed speed and a smaller one with the running speed.
- **Done when:** The running speed is the processor's for both DIMM choices.

## DellPowerEdgeR7625

#### IMP-391. What one processor is enough for

P2, effort M, not visual

- **Problem:** The twin lists what the empty socket costs and not when it is the right order.
- **Change:** Add a short check of slots, memory and cores needed that returns one or two processors.
- **Done when:** The answer agrees with the riser and slot tables for every combination tested.

#### IMP-392. Add the software licence to the second socket

P2, effort M, not visual

- **Problem:** A second processor may double a licence bill.
- **Change:** Add a per-core and per-socket licence field and show its yearly cost beside the parts gained.
- **Done when:** The fields are empty by default and no licence price is supplied.

#### IMP-393. Draw the order form in two columns

P3, effort S, visual

- **Problem:** The empty socket is a choice made on paper.
- **Change:** Show what is gained and given up line by line beside the server.
- **Done when:** Each line comes from the served tables.

## DellPowerEdgeR770

#### IMP-394. Fail the firmware check

P2, effort M, not visual

- **Problem:** The story verifies firmware before the host gets power and always passes.
- **Change:** Add a scenario where verification fails and the recovery image is used, as Dell describes.
- **Done when:** No host watts are drawn on any step before a verified image exists.

#### IMP-395. Compare module swaps with the older generation

P2, effort M, not visual

- **Problem:** Carried parts are listed for this server only.
- **Change:** Add a column for the R760 that shows what a board change there takes with it.
- **Done when:** Each cell cites a manual or is marked not found.

#### IMP-396. Show the two power domains as two switches

P3, effort S, visual

- **Problem:** Standby and main power reach different boards at different times.
- **Change:** Draw two switches beside the map that close on the steps where each domain wakes.
- **Done when:** The switches match `scmWatts` and `hostWatts` being above zero.

## DellPowerEdgeR770AP

#### IMP-397. Find the core count worth buying for a given job

P2, effort M, not visual

- **Problem:** Cores after about the 41st add nothing to the memory test.
- **Change:** Let the reader set a job's memory traffic per core and return the last useful core.
- **Done when:** At the triad's own traffic the answer is the trace's.

#### IMP-398. Ask what a lost DIMM does at one per channel

P2, effort M, not visual

- **Problem:** Every slot is a channel, so a failed module removes a channel.
- **Change:** Add a scenario with 23 modules and report capacity and bandwidth.
- **Done when:** Bandwidth on the affected socket is eleven twelfths of full if Dell allows the layout, and the page says if not.

#### IMP-399. Draw the board with no spare place

P3, effort S, visual

- **Problem:** One module per channel fills every slot.
- **Change:** Show this board beside the R770's at the same capacity.
- **Done when:** The empty places equal slots minus modules for both.

## DellPowerEdgeR7715

#### IMP-400. Add power price to the yearly cost

P2, effort M, not visual

- **Problem:** The model weighs licences against processor price.
- **Change:** Include electricity per year from the processor's watts with the price as an input.
- **Done when:** At zero price the winners are the same as in the trace.

#### IMP-401. Compare one big server with two small ones

P2, effort M, not visual

- **Problem:** A licence per core may favour a faster part in two boxes.
- **Change:** Let the reader split the work over two servers and add a second chassis price.
- **Done when:** One server is always cheaper when the chassis price is high enough, and a test finds the switch point.

#### IMP-402. Warn when two parts are within the error

P3, effort M, not visual

- **Problem:** The crossovers are exact numbers built on estimates.
- **Change:** Show a band around each crossover when clocks or prices move by five percent.
- **Done when:** The band contains the served crossover.

## DellPowerEdgeR7725

#### IMP-403. Decide how local the DIMM tier is on two sockets

**Status (2027-01-01): built.** The served 133 and 105 ns stay, and the twin says that they are the local case. The interleaved figures are in the README and under test. The owner can turn this round.

P1, effort M, not visual

- **Problem:** A strict expected failure in `test_numa_question.py` says the served latencies would be 162.5 and 139.1 ns, not 133 and 105, if accesses were split by socket.
- **Change:** Ask the owner, then model the split or record why not.
- **Done when:** The expected failure is gone and the README states which reading is served.

#### IMP-404. Let the reader guess the hot share

P2, effort M, not visual

- **Problem:** The kernel sorts pages well in this story because the hot set is known.
- **Change:** Add a control for the hot set's size and show what happens when it exceeds the DIMMs.
- **Done when:** Average latency rises without a jump and equals the trace at the default.

#### IMP-405. Show the third node without processors on the map

P3, effort S, visual

- **Problem:** The operating system sees three memory nodes and the map shows two sockets and two cards.
- **Change:** Draw a dashed outline round the CXL memory labelled "node 2, no cores".
- **Done when:** The outline appears on the step where the nodes are counted.

## DellPowerEdgeR7725xd

#### IMP-406. Use the spare drive speed for scrubbing

P2, effort M, not visual

- **Problem:** The idle drive bandwidth rebuilds a lost drive and could check data every night.
- **Change:** Add a scrub time for all drives at a chosen share of the spare bandwidth.
- **Done when:** Client traffic stays at the wire limit while the scrub runs.

#### IMP-407. Read smaller blocks

P2, effort M, not visual

- **Problem:** The story reads large files at full speed.
- **Change:** Add a block size control with the drives' published IOPS limit.
- **Done when:** At large blocks the result equals the trace and at small ones the limiting part changes name.

#### IMP-408. Draw the wire and the drives as two pipes in series

P3, effort S, visual

- **Problem:** Three to one is the message and it is a pair of numbers.
- **Change:** Draw the widths to scale on the map with the idle part hatched.
- **Done when:** The widths' ratio equals the served rates' ratio.

## DellPowerEdgeR860

#### IMP-409. Find the largest build for the reader's outlet

P2, effort M, not visual

- **Problem:** The twin judges two builds at two voltages.
- **Change:** Add a search that returns the biggest processor and memory build that keeps one supply enough.
- **Done when:** Each result passes the engine's own redundancy check.

#### IMP-410. What happens in the second after a supply is pulled

P2, effort M, not visual

- **Problem:** The other supply takes the whole load at once.
- **Change:** Add a short step on how the surviving supply reacts, if Dell's manual describes it.
- **Done when:** The step is sourced, or the README records that no page was found.

#### IMP-411. Show "redundant" as a word that switches off

P3, effort S, visual

- **Problem:** The light build is redundant and the full build is not at low voltage.
- **Change:** Put one badge above the supplies that reads redundant or not, with the reason.
- **Done when:** The badge follows the served headroom on every step.

## DellPowerEdgeR940

#### IMP-412. Take the upper floor out again

P2, effort M, not visual

- **Problem:** The server grows from two processors to four and the way back is not shown.
- **Change:** Add a scenario for removing the module and list which slots and memory vanish.
- **Done when:** The two-processor ledger after removal equals the one before the upgrade.

#### IMP-413. Show how far processors are from each other

P2, effort M, not visual

- **Problem:** Four sockets on two floors do not all sit at the same distance.
- **Change:** Add the link layout from Dell's or Intel's guide with hops between sockets.
- **Done when:** Every pair has one value and a source.

#### IMP-414. Slide the module in as the step plays

P3, effort S, visual

- **Problem:** The second floor appears between two steps.
- **Change:** Animate the module sliding onto the first floor and stop it under reduced motion.
- **Done when:** The end frame is the same as the static drawing.

## DellPowerEdgeR960

#### IMP-415. Move one partition to the wrong socket

P2, effort M, not visual

- **Problem:** The story is interleaved or well placed and nothing between.
- **Change:** Let the reader drag one of four partitions to another socket and see the local share.
- **Done when:** With none moved the share is the trace's nine in ten.

#### IMP-416. Lose a socket with mirrored data

P2, effort M, not visual

- **Problem:** The trace takes socket 4 offline and the database shrinks.
- **Change:** Combine the mirroring calculation with the lost socket to show what stays in memory.
- **Done when:** Memory online never exceeds fitted memory in any case.

#### IMP-417. Draw the database's four partitions in four patterns

P3, effort S, visual

- **Problem:** Placement is told by percentages.
- **Change:** Fill each memory bank with its partitions' patterns before and after the move.
- **Done when:** The interleaved step shows all four patterns in every bank.

## DellPowerEdgeR9810

#### IMP-418. Keep the announced facts in one place with dates

P2, effort M, not visual

- **Problem:** The server is announced for 2027 and several figures are unpublished.
- **Change:** List each announced figure, its page and the day it was read in one panel.
- **Done when:** `status_watch.json` has a row for each and the panel prints its recheck date.

#### IMP-419. Lose one module on the only socket

P2, effort M, not visual

- **Problem:** Everything hangs off one processor, so nothing else can lend memory.
- **Change:** Add a failed module with the memory and channels left, if the announced rules allow it.
- **Done when:** No number is served for a rule that Dell has not published.

#### IMP-420. Draw the crossings that did not happen

P3, effort S, visual

- **Problem:** No access crosses a socket, which looks like an empty diagram.
- **Change:** Add a counter that runs up for a two-socket yardstick while this server's stays at zero.
- **Done when:** The yardstick's count comes from the served yardstick route.

## DellPowerEdgeR9815

#### IMP-421. Show the order's lead into the next five years

P2, effort M, not visual

- **Problem:** The choice between big and fast modules is made once because no slot is spare.
- **Change:** Add growth per year and the year each choice runs out.
- **Done when:** The year changes only when capacity needed passes the fitted size.

#### IMP-422. State which speeds are ceilings

P2, effort S, not visual

- **Problem:** The README says that reached memory speed is still open.
- **Change:** Put "ceiling, not measured" beside each speed on the page.
- **Done when:** A test finds the words on every step that prints a speed.

#### IMP-423. Draw the two module sets side by side

P3, effort S, visual

- **Problem:** Big and fast modules are shown on different steps.
- **Change:** Put both sets beside the board with size and speed on each.
- **Done when:** The chosen set moves into the slots on its step.

## DellPowerEdgeR9825

#### IMP-424. Stop the move halfway and go back

P2, effort M, not visual

- **Problem:** The old row stays powered as the way back and the trace never uses it.
- **Change:** Add a scenario where the pilot fails and its workloads return.
- **Done when:** No workload is stranded and the old servers are still powered when needed.

#### IMP-425. Check the sum for licences as well as watts

P2, effort M, not visual

- **Problem:** Thirteen servers become one and per-socket or per-core licences change too.
- **Change:** Add licence units before and after, with the kind chosen by the reader.
- **Done when:** The engine counts sockets and cores from the same data the trace uses.

#### IMP-426. Draw the rack units given back

P3, effort S, visual

- **Problem:** Thirteen servers leave space behind.
- **Change:** Show freed units as an empty frame with a count.
- **Done when:** The count equals old height minus new height.

## DellPowerEdgeSmartFlow

#### IMP-427. Choose the front from the drives the reader needs

P2, effort M, not visual

- **Problem:** The twin says to decide at the order and the reader has two numbers to weigh.
- **Change:** Add a check with drives needed and processor watts that returns which front works.
- **Done when:** Every answer equals one of the twin's what-if cells.

#### IMP-428. How long a closed front survives a warm day

P2, effort M, not visual

- **Problem:** The room gets warmer in one step.
- **Change:** Add a slider for room temperature and mark where each front runs out.
- **Done when:** The story's temperature gives the story's result.

#### IMP-429. Show the covered bays as blanks, not as gaps

P3, effort S, visual

- **Problem:** A removed drive with a cover and one without look alike.
- **Change:** Draw a cover plate with a hatch and name it in the legend.
- **Done when:** The step with covers and the step with grilles can be told apart without colour.

## DellPowerEdgeT160

#### IMP-430. Choose where the one spare part money goes

P2, effort M, not visual

- **Problem:** The server has one supply and one processor, and the office may buy one spare.
- **Change:** Rank a spare supply, a spare drive and a service contract by hours saved with the odds panel's own rates.
- **Done when:** The ranking uses the same rates as the odds panel and says they are estimates.

#### IMP-431. Add the backup that makes the drive loss survivable

P2, effort S, not visual

- **Problem:** The ledger counts hours of downtime and not hours of lost work.
- **Change:** Add a field for how often backups run and print the work lost in the worst case.
- **Done when:** At a daily backup the worst case is 24 hours.

#### IMP-432. Give the year a calendar strip

P3, effort S, visual

- **Problem:** Fourteen steps cover a year and the gaps are invisible.
- **Change:** Draw twelve months with each fault and repair at its date.
- **Done when:** The downtime bars add to the trace's total.

## DellPowerEdgeT360

#### IMP-433. Let the reader name their office

P2, effort M, not visual

- **Problem:** Rooms are judged by Dell's sound category.
- **Change:** Add four room descriptions and mark each build as fitting or not, with Dell's category text.
- **Done when:** The verdict changes only when the category does.

#### IMP-434. Cap the card until the room is quiet enough

P2, effort M, not visual

- **Problem:** One capped case is shown.
- **Change:** Add a slider over the published cap points and refuse values between them.
- **Done when:** The page never interpolates a sound figure Dell did not print.

#### IMP-435. Draw the category as a ladder

P3, effort S, visual

- **Problem:** Seven categories are easier to place on a ladder than in text.
- **Change:** Draw all rungs with this build's rung lit and its margin to the next.
- **Done when:** The margin equals the served bels to the next line.

## DellPowerEdgeT560

#### IMP-436. Fill the same tower for a shop and for a clinic

P2, effort M, not visual

- **Problem:** One office day is told.
- **Change:** Add two more days with other hours and loads, each marked invented.
- **Done when:** Each day's energy equals the sum of its steps.

#### IMP-437. Ask if the wall socket has anything left

P2, effort M, not visual

- **Problem:** A heater or printer shares the same circuit in many offices.
- **Change:** Add a field for other loads and report the remaining amps.
- **Done when:** The warning appears at the circuit share the twin already cites.

#### IMP-438. Draw the sound fading with distance

P3, effort S, visual

- **Problem:** The listener panel gives one distance.
- **Change:** Draw rings round the tower with the level at each.
- **Done when:** The ring at the listener's distance has the panel's value.

## DellPowerEdgeXE7100

#### IMP-439. Ask what a smaller server would do to the rack

P2, effort M, not visual

- **Problem:** The eighth server must go next door because one limit is reached.
- **Change:** Let the reader change disks per server and see which of the two limits stops them.
- **Done when:** The story's build stops at seven.

#### IMP-440. Add the time to refill one server's disks

P2, effort M, not visual

- **Problem:** A hundred disks in one box is also one large thing to lose.
- **Change:** Add the time to copy a full server over the network at a chosen speed.
- **Done when:** The time equals bytes divided by rate and is shown in days.

#### IMP-441. Draw a hundred disks in their drawer

P3, effort S, visual

- **Problem:** The count is hard to picture from outside.
- **Change:** Show the drawer open from above with each disk.
- **Done when:** The drawn disks equal the served number.

## DellPowerEdgeXE7740

#### IMP-442. Mix two kinds of card

P2, effort M, not visual

- **Problem:** The box is filled with eight large cards or sixteen small ones.
- **Change:** Add mixed fills if Dell's guide lists them.
- **Done when:** Unlisted mixes are refused with the guide named.

#### IMP-443. Ride out a lost supply by capping the cards

P2, effort M, not visual

- **Problem:** The large build is left 2,360 W short.
- **Change:** Compute the cap per card that closes the gap and the work it costs.
- **Done when:** With the cap applied the remaining supplies carry the load.

#### IMP-444. Draw the two kinds of card at one scale

P3, effort S, visual

- **Problem:** Eight or sixteen cards fill the same cage.
- **Change:** Show one large card beside two small ones with slots covered.
- **Done when:** Slots covered agree with `slotsCovered`.

## DellPowerEdgeXE8545

#### IMP-445. Turn the card's power down to win degrees

P2, effort M, not visual

- **Problem:** The 80 GB build loses seven degrees of room at 500 W a card.
- **Change:** Check whether Dell lists a lower card limit and its room, and add it if so.
- **Done when:** The page adds a build only with a table cell to cite.

#### IMP-446. Pick by the model's size

P2, effort M, not visual

- **Problem:** The reader chooses between 160 and 320 GB without a model in mind.
- **Change:** Add a model size field and say which build holds it.
- **Done when:** The answer uses memory figures already served.

#### IMP-447. Draw the hall's temperature as a moving line across both builds

P3, effort S, visual

- **Problem:** Five hall steps move one number.
- **Change:** Draw both ceilings and slide the hall line between them.
- **Done when:** A build goes out of support when the line passes its ceiling.

## DellPowerEdgeXE8640

#### IMP-448. Let a pump slow down before it stops

P2, effort M, not visual

- **Problem:** The failure scenario removes a pump at once.
- **Change:** Add a slowing pump and show when the GPU temperature would first tell.
- **Done when:** The end state equals the pump-out scenario.

#### IMP-449. Compare the heat's route with two other servers

P2, effort M, not visual

- **Problem:** This box uses liquid inside and air outside.
- **Change:** Add a three-row table with the XE9680 and XE9685L showing liquid and air shares.
- **Done when:** Every share comes from its twin's trace through a checked copy.

#### IMP-450. Show where each watt changes from liquid to air

P3, effort S, visual

- **Problem:** The one idea is the exchange inside the chassis.
- **Change:** Mark the radiator with watts in and watts out.
- **Done when:** The two are equal on every loaded step.

## DellPowerEdgeXE8812

#### IMP-451. Run half the boards

P2, effort M, not visual

- **Problem:** The trace goes to full load.
- **Change:** Add a part-load control and show flow, coolant rise and the busbar's share.
- **Done when:** Every watt still leaves in liquid at every setting.

#### IMP-452. Ask what job size fits a four-GPU domain

P2, effort M, not visual

- **Problem:** The NVLink domain stops at four and the reader wants to know what that rules out.
- **Change:** Add a model memory field and report whether one domain holds it.
- **Done when:** The boundary is four GPUs' memory as served.

#### IMP-453. Draw the edge of one domain on hover

P3, effort S, visual

- **Problem:** 36 domains look alike.
- **Change:** Highlight the four GPUs that belong together from mouse or keyboard.
- **Done when:** Each GPU lights exactly its own four.

## DellPowerEdgeXE9680

#### IMP-454. Time a model's training step inside and outside the wall

P2, effort M, not visual

- **Problem:** The domain stops at eight and the cost outside is a collective time.
- **Change:** Put compute and exchange time into one step for 8, 16 and 32 GPUs.
- **Done when:** At eight GPUs no time is spent on the network.

#### IMP-455. Start the GPUs in two groups

P2, effort M, not visual

- **Problem:** All eight wake together and the fans roar.
- **Change:** Add a staggered start and show the peak on the supplies.
- **Done when:** The end state is the same and the peak is lower.

#### IMP-456. Mark what is still an ordinary server

P3, effort S, visual

- **Problem:** The story says a GPU server is still a server.
- **Change:** Outline the host half and the GPU half with their shares of the watts.
- **Done when:** The two shares add to `powerWatts`.

## DellPowerEdgeXE9685L

#### IMP-457. Say how much air the room still needs

P2, effort M, not visual

- **Problem:** The README says twelve servers leave about 47 kW in air.
- **Change:** Add the air volume for that heat at a chosen rise, from `twinkit/air.py`.
- **Done when:** The volume for one server matches the twin's own air watts.

#### IMP-458. Close the coolant valve halfway

P2, effort M, not visual

- **Problem:** The flow is at design in every scenario.
- **Change:** Add a flow slider with the GPU temperature it leads to, as an estimate.
- **Done when:** At design flow the coolant rise is the trace's.

#### IMP-459. Draw the 30% that is easy to forget

P3, effort S, visual

- **Problem:** The eye goes to the cold plates.
- **Change:** List the parts cooled by air beside the map with their watts.
- **Done when:** The list adds to `airWatts`.

## DellPowerEdgeXE9712

#### IMP-460. Move a job off a tray before it fails

P2, effort M, not visual

- **Problem:** The coolant fault stops a tray during power-on.
- **Change:** Add a fault during work and show what the job loses with and without a saved state.
- **Done when:** Lost work is never more than the time since the last save.

#### IMP-461. Ask what one rack does to the room floor

P2, effort M, not visual

- **Problem:** The rack is described by power and coolant.
- **Change:** Add weight and floor load if Dell's sheet gives them.
- **Done when:** The value carries its page or the README says it was not found.

#### IMP-462. Show the 72 GPUs as one number becoming true

P3, effort S, visual

- **Problem:** The domain jumps from separate GPUs to 72.
- **Change:** Count up reachable GPUs as each link tray finishes.
- **Done when:** The count ends at 72 and only on the step that says so.

## DellPowerEdgeXE9780

#### IMP-463. Replace the GPU tray and count what goes with it

P2, effort M, not visual

- **Problem:** The network ports sit on the GPU board, so a tray swap takes them too.
- **Change:** Add a list of what leaves with the tray and what stays, from the manual.
- **Done when:** The list covers every block on the map.

#### IMP-464. Spend the free PCIe slots

P2, effort M, not visual

- **Problem:** The point is that no slot is used for GPU networking.
- **Change:** Show what the saved slots can hold and the speed it gives the host.
- **Done when:** The slots used for GPU networking stay at zero.

#### IMP-465. Draw the fan groups apart

P3, effort S, visual

- **Problem:** Fifteen GPU fans prove airflow before the tray wakes.
- **Change:** Outline GPU fans and host fans as two groups with their own percent.
- **Done when:** Only the GPU group is lit on that step.

## DellPowerEdgeXE9785L

#### IMP-466. Lose one link of the 28

P2, effort M, not visual

- **Problem:** Every pair is one hop with no switch, so one broken link has no detour inside the box unless one is made.
- **Change:** Add a scenario with one link down and show the pair's route and speed.
- **Done when:** The other 27 pairs keep their served speed.

#### IMP-467. Place a job on five GPUs

P2, effort M, not visual

- **Problem:** The panels cover two groups of four and all eight.
- **Change:** Let the reader pick any set and count the links it can use.
- **Done when:** For n GPUs the count is n(n-1)/2.

#### IMP-468. Draw one GPU's seven links on hover

P3, effort S, visual

- **Problem:** 28 lines cross in the middle.
- **Change:** Dim all but the links of the chosen GPU.
- **Done when:** Seven links stay lit for every GPU and the view works from the keyboard.

## DDR5DIMM

#### IMP-469. Correct one wrong bit

P2, effort M, not visual

- **Problem:** The module carries extra bits and the story never uses them.
- **Change:** Add a step or scenario that flips a bit and follows the correction inside the chip and at the controller.
- **Done when:** Two wrong bits in one word are reported and not silently fixed.

#### IMP-470. Make rows wait their turn

P2, effort M, not visual

- **Problem:** Every read in the trace finds its row open.
- **Change:** Add a case where the next line is in another row and show the wait with published timings.
- **Done when:** The open-row case keeps today's burst times.

#### IMP-471. Draw a DDR4 module under the DDR5 one

P3, effort S, visual

- **Problem:** The DDR4 scenario replaces the picture.
- **Change:** Show both with their power parts and channels at the same scale.
- **Done when:** The shared peak for the same rate is printed once between them.

## NvidiaGraceCPU

#### IMP-472. Compare a year's electricity for both racks

P2, effort M, not visual

- **Problem:** The story ends with more nodes for the same watts.
- **Change:** Add hours and a price field and give energy per core for both designs.
- **Done when:** The price is empty by default and the watts are the trace's.

#### IMP-473. Count spares for memory that cannot be replaced

P2, effort M, not visual

- **Problem:** A memory fault costs the whole module.
- **Change:** Use a failure rate field to give the spare modules a fleet needs for a year.
- **Done when:** At a rate of zero no spare is asked for.

#### IMP-474. Draw the part that goes in the bin

P3, effort S, visual

- **Problem:** A memory fault costs the whole module in one design and one DIMM in the other.
- **Change:** Show both discarded parts side by side at the same scale.
- **Done when:** The parts match the two scenarios' repair steps.

## DellPowerRack

#### IMP-475. Order four racks when the hall is ready for three

P2, effort M, not visual

- **Problem:** The delivery always finds a ready site.
- **Change:** Add a scenario where power or water is late and show racks waiting.
- **Done when:** No connection inside a rack is made on site in any scenario.

#### IMP-476. List who must be in the room each day

P2, effort M, not visual

- **Problem:** The site work has power, water and network steps.
- **Change:** Add a small plan of trades per step.
- **Done when:** Every site step has at least one trade and factory steps have none of the site's.

#### IMP-477. Draw the rack's edge as a wall with three doors

P3, effort S, visual

- **Problem:** Only power, coolant and uplinks are joined on site.
- **Change:** Show three ports on the rack's outline that close as each is joined.
- **Done when:** The ports match the site connection counter.

## NvidiaA100

#### IMP-478. Make the error visible in a result someone cares about

P2, effort M, not visual

- **Problem:** The error grows about 140 times and the reader sees parts per million.
- **Change:** Add an example that sums many products and shows the digits that change.
- **Done when:** The digits come from the exact arithmetic already in the engine.

#### IMP-479. Add the 16-bit formats beside TF32

P2, effort M, not visual

- **Problem:** The story has FP32 and TF32.
- **Change:** Add FP16 and BF16 with their bits and published speeds.
- **Done when:** Each format's bit split adds to its width and the speeds are cited.

#### IMP-480. Show rounding on one number

P3, effort S, visual

- **Problem:** 24 bits become 11.
- **Change:** Let the reader type a number and see its bits before and after.
- **Done when:** The displayed value equals the engine's rounding for every input tested.

## NvidiaVeraRubinNVL72

#### IMP-481. Assemble the cabled tray with the same clock

P2, effort M, not visual

- **Problem:** The story counts cables saved and not time.
- **Change:** Add an estimated time per cable and per blind mate with sliders.
- **Done when:** At equal times per connection the saving follows the connection count.

#### IMP-482. Let one coupling leak on the first mate

P2, effort M, not visual

- **Problem:** Liquid also joins blind.
- **Change:** Add a scenario where the leak check fails for one module.
- **Done when:** The tray does not get power while a failed check stands.

#### IMP-483. Draw the order of mating along the midplane

P3, effort S, visual

- **Problem:** Six modules mate in turn.
- **Change:** Number the midplane's positions as they fill.
- **Done when:** The numbers equal the trace's seating order.
