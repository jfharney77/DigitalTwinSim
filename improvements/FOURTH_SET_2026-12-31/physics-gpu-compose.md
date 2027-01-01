# Physics apps, GPU and compose: IMP-967 to IMP-1060

94 of the 1,000 items of the [fourth set](README.md), 2026-12-31. None is built.

## PhysicsAIFactory

#### IMP-967. Stop a GPU peak of 0 W from crashing the power cap

**Status (2027-01-01): built.** `gpu_peak_w` must be at least 1 W; 0 is refused with a 422.

P1, effort S, not visual

- **Problem:** A strict expected failure records a division by zero when `gpu_peak_w` is 0 and the facility is over budget.
- **Change:** Put a lower bound in the request model and answer 422.
- **Done when:** The saved regression case returns a clear error and the expected failure becomes a passing test.

#### IMP-968. Buy the next megawatt

P2, effort M, not visual

- **Problem:** The factory has one power limit.
- **Change:** Add a search that says which subsystem to grow with one more megawatt.
- **Done when:** The answer is the run with the most tokens among those tried.

#### IMP-969. Run a mixed week of training and answering

P2, effort M, not visual

- **Problem:** One kind of job runs at a time.
- **Change:** Add a schedule by hour.
- **Done when:** A single-job schedule equals the present trace.

#### IMP-970. Age the whole factory by three years

P2, effort M, not visual

- **Problem:** Failures arrive at a constant rate.
- **Change:** Add a slider for early and late failures with its source.
- **Done when:** A flat curve gives today's figures.

#### IMP-971. Show the day's tokens lost by cause

P3, effort S, visual

- **Problem:** Idle GPUs have several reasons.
- **Change:** Add one bar split into data, faults, checkpoints, heat and power.
- **Done when:** The parts and the tokens made add to the ideal.

## PhysicsCDU

#### IMP-972. Mix two sizes of pump

P2, effort M, not visual

- **Problem:** All pumps are equal.
- **Change:** Let one pump differ and find the shared point on both curves.
- **Done when:** Equal pumps give today's flow.

#### IMP-973. Add the control valve's own curve

P2, effort M, not visual

- **Problem:** The valve opens and the flow follows simply.
- **Change:** Use a cited equal-percentage curve.
- **Done when:** The steady state is unchanged and the approach differs.

#### IMP-974. Chase a wrong sensor

P2, effort M, not visual

- **Problem:** Every reading is true.
- **Change:** Add an offset on one temperature sensor and show what the controller does.
- **Done when:** The energy balance still closes on true values.

#### IMP-975. Balance racks of different heat

P2, effort M, not visual

- **Problem:** The manifold feeds plates in a row.
- **Change:** Add racks with different loads and the valves that even their temperature.
- **Done when:** Flow into the manifold equals flow out.

#### IMP-976. Show the three equal numbers as one line

P3, effort S, visual

- **Problem:** The unit makes three heat figures agree.
- **Change:** Draw them over time so that they meet.
- **Done when:** Their gap equals the storage term.

## PhysicsClient

#### IMP-977. Make the component watts add up on the tick it turns off

**Status (2027-01-01): built.** The base power counts on the tick on which the machine turns off, so the parts add up to the total.

P1, effort S, not visual

- **Problem:** A strict expected failure says base power reads 0 W while the total still includes it.
- **Change:** Report both from the same state.
- **Done when:** The sum holds on every tick and the expected failure is removed.

#### IMP-978. Refuse a laptop battery of 0 Wh

**Status (2027-01-01): built.** `battery_wh` must be at least 1 Wh; 0 is refused with a 422.

P1, effort S, not visual

- **Problem:** Another expected failure is a division by zero capacity.
- **Change:** Bound `battery_wh` for devices that have one.
- **Done when:** The saved case gives 422 and desktops still run without a battery.

#### IMP-979. Let Windows choose the power plan

P2, effort M, not visual

- **Problem:** Limits are set by the preset.
- **Change:** Add a plan control with the limits Dell or Intel publish.
- **Done when:** The default equals today's run.

#### IMP-980. Raise the back edge by a centimetre

P2, effort M, not visual

- **Problem:** The fan breathes freely or is blocked.
- **Change:** Add a stand as an inlet resistance.
- **Done when:** No stand gives today's temperatures.

#### IMP-981. Draw two laptops' runs as one race

P3, effort S, visual

- **Problem:** Comparing devices means two visits.
- **Change:** Overlay work done over time for two presets.
- **Done when:** Both lines come from full engine runs.

## PhysicsCompute

#### IMP-982. Give the coolant loop one consistent water density

**Status (2027-01-01): built.** The rack's water density follows its temperature (`twinkit/fluids.py`, NIST). Wear on the liquid rack is 8.6 instead of 8.5, and the warm-water lab's best supply is 42 °C instead of 43.

P1, effort S, not visual

- **Problem:** `test_units.py` has a strict expected failure because mass flow treats water as exactly one kilogram a litre.
- **Change:** Use `twinkit/fluids.py` as the other twins do.
- **Done when:** The expected failure is gone and the changed digits are accepted with a reason.

#### IMP-983. Put a job on two racks

P2, effort M, not visual

- **Problem:** One rack or server is modelled.
- **Change:** Add an exchange time across a network.
- **Done when:** One rack gives today's step time.

#### IMP-984. Lower the cap on the hottest GPU only

P2, effort M, not visual

- **Problem:** The slowest sets the step.
- **Change:** Add one cap per GPU and search for the best set.
- **Done when:** The best set is never slower than equal caps.

#### IMP-985. Model a dry cold plate

P2, effort M, not visual

- **Problem:** Liquid always covers the plate.
- **Change:** Add a partly blocked plate.
- **Done when:** A clear plate gives the same numbers.

#### IMP-986. Show the slowest GPU carrying a flag

P3, effort S, visual

- **Problem:** The pace strip has many lines.
- **Change:** Mark the one that the others wait for.
- **Done when:** The mark is the served slowest seat.

## PhysicsData

#### IMP-987. Carry the backlog in terabytes

**Status (2027-01-01): built.** The backlog is kept in TB and the rates in TB an hour; no served number moved.

P1, effort S, not visual

- **Problem:** A strict expected failure in `test_units.py` says the backlog is held in TB/h.
- **Change:** Multiply by the step length where it is stored.
- **Done when:** The unit check passes and the shown backlog is unchanged at one-hour steps or explained.

#### IMP-988. Lose a stage for an hour

P2, effort M, not visual

- **Problem:** The bottleneck moves with load only.
- **Change:** Add an outage and the time to catch up.
- **Done when:** Data in equals data out plus backlog.

#### IMP-989. Teach the detector a weekly rhythm

P2, effort M, not visual

- **Problem:** The baseline is flat noise.
- **Change:** Add a weekly cycle and a detector that knows it.
- **Done when:** False alarms fall on the weekly data.

#### IMP-990. Put a price on freshness

P2, effort M, not visual

- **Problem:** Lag is given in hours.
- **Change:** Add the value of fresher data as a field and the stage worth speeding.
- **Done when:** With a value of zero nothing is bought.

#### IMP-991. Draw a piece of data's journey through the stages

P3, effort S, visual

- **Problem:** Rates hide the age of one item.
- **Change:** Follow one hour's data to the GPU.
- **Done when:** Its arrival equals the served lag.

## PhysicsDataDomain

#### IMP-992. Order the sources before the store

P2, effort M, not visual

- **Problem:** Each source is judged alone.
- **Change:** Add two similar sources sharing a store.
- **Done when:** Together they never use more than apart.

#### IMP-993. Change the piece size

P2, effort M, not visual

- **Problem:** The cut size is fixed.
- **Change:** Add a control and show ratio against index size.
- **Done when:** The default gives today's ratio.

#### IMP-994. Copy to a second store over a thin line

P2, effort M, not visual

- **Problem:** One box is modelled.
- **Change:** Add replication that sends new pieces only.
- **Done when:** Bytes sent equal new physical bytes.

#### IMP-995. Predict the day it is full with a band

P2, effort M, not visual

- **Problem:** Growth is smooth.
- **Change:** Add variation and a range of dates.
- **Done when:** With no variation the range is one day.

#### IMP-996. Draw thirty days as thirty thin layers

P3, effort S, visual

- **Problem:** The ratio is one number.
- **Change:** Stack what each day added.
- **Done when:** The stack's height is the physical total.

## PhysicsDisplay

#### IMP-997. Ask how much the screen heats a small room

P2, effort M, not visual

- **Problem:** Heat is served and goes nowhere.
- **Change:** Pass it to `twinkit/roomthermal.py` with a room size.
- **Done when:** Energy into the room equals the screen's heat.

#### IMP-998. Add a second monitor to the desk

P2, effort M, not visual

- **Problem:** One screen is billed.
- **Change:** Add several with their own hours.
- **Done when:** One monitor gives today's energy.

#### IMP-999. Count the light that reaches the eye

P2, effort M, not visual

- **Problem:** Watts and nits are shown.
- **Change:** Add the eye's light with distance and size.
- **Done when:** The inverse square rule holds in a test.

#### IMP-1000. Turn the screen off sooner

P2, effort M, not visual

- **Problem:** Standby is part of the day.
- **Change:** Add a timeout and its yearly saving.
- **Done when:** The saving equals the watts times the hours.

#### IMP-1001. Draw a year of energy beside the making of it

P3, effort S, visual

- **Problem:** Embodied carbon is a surprise in one scenario.
- **Change:** Draw both on one scale for each year of use.
- **Done when:** The crossing year is the served one.

## PhysicsFabric

#### IMP-1002. Lay out a fabric and find its weakest cut

P2, effort M, not visual

- **Problem:** Links are judged one by one.
- **Change:** Compute the smallest cut between two halves.
- **Done when:** For the default fabric it equals the spine capacity.

#### IMP-1003. Upgrade half the spines

P2, effort M, not visual

- **Problem:** All links have one speed.
- **Change:** Add mixed speeds and weights for the routes.
- **Done when:** Equal speeds give today's loads.

#### IMP-1004. Add a storage job beside the training job

P2, effort M, not visual

- **Problem:** One traffic pattern runs.
- **Change:** Add a second with its class.
- **Done when:** Loads on a link add.

#### IMP-1005. Time a route's repair

P2, effort M, not visual

- **Problem:** An uplink loss is a fixed two seconds.
- **Change:** Add cited times for two routing methods.
- **Done when:** Lost bytes equal rate times time.

#### IMP-1006. Show sent and delivered as two rivers

P3, effort S, visual

- **Problem:** Lost traffic is a small number.
- **Change:** Draw both with the gap filled.
- **Done when:** The gap equals `lostGbps`.

## PhysicsFleet

#### IMP-1007. Keep availability above zero for a one-site fleet

**Status (2027-01-01): built.** An outage is charged at most 1,440 minutes a day, and the rest falls on the days after.

P1, effort S, not visual

- **Problem:** A strict expected failure gives -8.3% on day 0.
- **Change:** Charge the outage only for hours that have passed.
- **Done when:** The saved case stays between 0 and 100 and the larger fleets do not change.

#### IMP-1008. Count one truck roll for one fault

**Status (2027-01-01): built.** One fault sends one truck.

P1, effort S, not visual

- **Problem:** Another expected failure shows the same fault counted in two branches.
- **Change:** Count it once.
- **Done when:** Truck rolls never exceed faults in the property test.

#### IMP-1009. Share one technician between regions

P2, effort M, not visual

- **Problem:** Sites are equal in distance.
- **Change:** Add travel time by region.
- **Done when:** With no travel the hours are today's.

#### IMP-1010. Freeze changes in December

P2, effort M, not visual

- **Problem:** Waves may land on any day.
- **Change:** Add dates when no change is allowed.
- **Done when:** No wave starts in the closed dates.

#### IMP-1011. Draw the fleet as a field of squares

P3, effort S, visual

- **Problem:** Sites are counters.
- **Change:** Show one square per site with its state.
- **Done when:** The squares add to the served counts.

## PhysicsLifecycle

#### IMP-1012. Do not send more sites dark than are up

**Status (2027-01-01): built.** A heatwave takes 30% of the sites that are still up, so no site fails twice.

P1, effort M, not visual

- **Problem:** A strict expected failure shows overlapping heatwaves driving sites below zero.
- **Change:** Apply the 30% to sites still up.
- **Done when:** Sites up never go below zero and coverage stays within 0 to 100.

#### IMP-1013. Charge a heatwave's outage day by day

**Status (2027-01-01): built.** An outage that crosses midnight is counted on both days.

P1, effort M, not visual

- **Problem:** A second strict expected failure shows two heatwaves on day 0 giving availability of -90% because the whole outage is charged at once.
- **Change:** Spread the dark hours over the days they happen on.
- **Done when:** Availability stays between 0 and 100 on every tick and the total dark hours are unchanged.

#### IMP-1014. Ship by sea or by air

P2, effort M, not visual

- **Problem:** Transport is one constant.
- **Change:** Add the way and the distance with cited factors.
- **Done when:** The default equals today's ledger.

#### IMP-1015. Repair in the country of use

P2, effort M, not visual

- **Problem:** Returns go one way.
- **Change:** Add a local repair share.
- **Done when:** The carbon ledger still closes.

#### IMP-1016. Draw each year's carbon as a ring

P3, effort S, visual

- **Problem:** The ledger is a long line.
- **Change:** Show rings that grow by year.
- **Done when:** Ring areas add to the total.

## PhysicsME5

#### IMP-1017. Spread drives over two enclosures

P2, effort M, not visual

- **Problem:** One box is modelled.
- **Change:** Add a second and lose a whole one.
- **Done when:** The result follows the chosen layout.

#### IMP-1018. Mix fast and slow drives in tiers

P2, effort M, not visual

- **Problem:** One kind of drive is used.
- **Change:** Add Dell's tiering with the share of busy data.
- **Done when:** With no busy data the answer is the slow tier's.

#### IMP-1019. Replace the drive a day late

P2, effort M, not visual

- **Problem:** The spare is ready.
- **Change:** Add days without a spare and the chance of a second loss.
- **Done when:** A delay of zero gives today's window.

#### IMP-1020. Scrub and find a bad sector early

P2, effort M, not visual

- **Problem:** Hidden errors are not met in the rebuild.
- **Change:** Add unreadable sectors with a cited rate.
- **Done when:** RAID 6 corrects one and the page says when it cannot.

#### IMP-1021. Draw the danger as a shrinking hole

P3, effort S, visual

- **Problem:** The rebuild window is hours.
- **Change:** Show the unprotected part closing.
- **Done when:** It is closed when the rebuild ends.

## PhysicsMX7000

#### IMP-1022. Plan which slot gets the next sled

P2, effort M, not visual

- **Problem:** Heat is shared and the slot matters.
- **Change:** Rank empty slots by fan watts added.
- **Done when:** The best slot is the lowest engine run.

#### IMP-1023. Keep one sled quiet at night

P2, effort M, not visual

- **Problem:** All sleds run a pattern.
- **Change:** Add hours per sled.
- **Done when:** A flat pattern is today's run.

#### IMP-1024. Lose the management module

P2, effort M, not visual

- **Problem:** Supplies and fans fail in scenarios.
- **Change:** Add this loss and the fans' safe speed.
- **Done when:** The safe speed is cited or labelled.

#### IMP-1025. Size the pool for next year

P2, effort M, not visual

- **Problem:** Six supplies are fitted.
- **Change:** Return the fewest for a growth plan.
- **Done when:** The survivors carry the load in each case.

#### IMP-1026. Draw the pool and the sleds as one balance

P3, effort S, visual

- **Problem:** Shared power is a sum.
- **Change:** Put sleds on one side and supplies on the other.
- **Done when:** The sides are equal within the served loss.

## PhysicsRackPower

#### IMP-1027. Meter at the plug or at the strip

P2, effort M, not visual

- **Problem:** The meter reads true.
- **Change:** Add a tolerance from the PDU's sheet.
- **Done when:** The warning line moves by the tolerance.

#### IMP-1028. Replace one battery of four

P2, effort M, not visual

- **Problem:** The pack ages as one.
- **Change:** Add a mixed string and its runtime.
- **Done when:** Equal batteries give today's time.

#### IMP-1029. Start the generator late

P2, effort M, not visual

- **Problem:** The power returns after a set time.
- **Change:** Add a start delay and a failed first start.
- **Done when:** The load drops only when the pack is empty.

#### IMP-1030. Rent by the amp

P2, effort M, not visual

- **Problem:** The feeder is free.
- **Change:** Add a tariff by reserved and used power as fields.
- **Done when:** Fields are empty by default.

#### IMP-1031. Draw three phases as three buckets on one pole

P3, effort S, visual

- **Problem:** Balance is a percentage.
- **Change:** Hang them so that the pole tips.
- **Done when:** It is level when the phases are equal.

## PhysicsResilience

#### IMP-1032. Restore from more than one target

P2, effort M, not visual

- **Problem:** The README says only one at a time is modelled.
- **Change:** Add parallel restores with their shared line.
- **Done when:** One target gives today's time.

#### IMP-1033. Lose the people and not the data

P2, effort M, not visual

- **Problem:** Decisions take a fixed time.
- **Change:** Add who is away and who may decide.
- **Done when:** A full team gives today's clock.

#### IMP-1034. Practise twice a year

P2, effort M, not visual

- **Problem:** The plan is never tried.
- **Change:** Add the effect of rehearsal on decision time as an estimate.
- **Done when:** No rehearsal gives today's figures.

#### IMP-1035. Put a price on each hour

P2, effort M, not visual

- **Problem:** The result is in hours.
- **Change:** Add cost per hour and the protection worth buying.
- **Done when:** Nothing is worth buying at a cost of zero.

#### IMP-1036. Draw the two clocks of a disaster

P3, effort S, visual

- **Problem:** Lost data and lost time are mixed up.
- **Change:** Show one arrow back and one forward from the event.
- **Done when:** Their lengths are the served hours.

## PhysicsStorage

#### IMP-1037. Guarantee one tenant its share

P2, effort M, not visual

- **Problem:** All load is one stream.
- **Change:** Add two with limits.
- **Done when:** The sum never passes what the array serves.

#### IMP-1038. Write in bursts of a minute

P2, effort M, not visual

- **Problem:** Ticks are an hour.
- **Change:** Add a short window inside the busy hour.
- **Done when:** A flat minute gives the hour's latency.

#### IMP-1039. Move data to a second array in service

P2, effort M, not visual

- **Problem:** The array is never replaced.
- **Change:** Add a copy that takes part of the throughput.
- **Done when:** Host work and copy add to the total.

#### IMP-1040. Buy space in steps

P2, effort M, not visual

- **Problem:** Space is set once.
- **Change:** Add packs and the day each is needed.
- **Done when:** Used never passes usable.

#### IMP-1041. Draw the wait as a queue of boxes

P3, effort S, visual

- **Problem:** The knee is a curve.
- **Change:** Show boxes waiting at the served load.
- **Done when:** The number equals the queue length in the model.

## PhysicsXR

#### IMP-1042. Cool with the door open for an hour

P2, effort M, not visual

- **Problem:** The cabinet is closed.
- **Change:** Add a visit and the dust it lets in.
- **Done when:** No visit gives today's run.

#### IMP-1043. Run on sun and a battery

P2, effort M, not visual

- **Problem:** Supply is a feed.
- **Change:** Add a panel, a battery and the days of cloud.
- **Done when:** Energy in equals energy used plus stored.

#### IMP-1044. Shake it on a train

P2, effort M, not visual

- **Problem:** Heat and dust are covered.
- **Change:** Add the published shock limits as a check.
- **Done when:** No failure rate is invented.

#### IMP-1045. Choose the site from a map of climates

P2, effort M, not visual

- **Problem:** Presets name three places.
- **Change:** Use the climate files `PhysicsCDU` already has.
- **Done when:** The file's source is printed.

#### IMP-1046. Draw what ends the day

P3, effort S, visual

- **Problem:** Many limits are near.
- **Change:** Show each limit's distance as a bar.
- **Done when:** The shortest is the served limiter.

## GPU

#### IMP-1047. Run a convolution

P2, effort M, not visual

- **Problem:** The workloads are matmul, attention and a small network.
- **Change:** Add a small convolution with its real sharing of inputs.
- **Done when:** The result equals a plain reference in exact integers.

#### IMP-1048. Show a cache miss storm

P2, effort M, not visual

- **Problem:** Memory is a bandwidth.
- **Change:** Add a stride control and the lines fetched.
- **Done when:** Unit stride gives today's bytes.

#### IMP-1049. Let the reader write four lines

P2, effort M, not visual

- **Problem:** Programs are chosen from a list.
- **Change:** Accept a tiny expression language that maps to the engine's operations.
- **Done when:** Only listed operations run and nothing is evaluated as code.

#### IMP-1050. Compare two dies on one job

P2, effort M, not visual

- **Problem:** One die is on screen.
- **Change:** Put two profiles side by side with one clock.
- **Done when:** Each half equals its own run.

#### IMP-1051. Explain why the chip waits

P2, effort M, not visual

- **Problem:** Phases are named.
- **Change:** Add a count of lane-cycles lost for each reason.
- **Done when:** Busy and lost cycles add to the total.

#### IMP-1052. Train for two steps

P2, effort L, not visual

- **Problem:** Work ends after one pass.
- **Change:** Add the backward pass and the weight update for the small network.
- **Done when:** The gradient matches a finite-difference check.

#### IMP-1053. Fold the page into lessons

P3, effort S, visual

- **Problem:** The twin has the most panels in the repo.
- **Change:** Show one panel at a time by topic.
- **Done when:** Every panel is reachable within two clicks.

#### IMP-1054. Give GPU a use-case page

P3, effort S, not visual

- **Problem:** It has no such page while every narrative twin does.
- **Change:** Write three short ones from its workloads.
- **Done when:** The page follows the shared layout.

## compose

#### IMP-1055. Join a laptop's charger to its building's bill

P2, effort M, not visual

- **Problem:** The seams cover data centre twins.
- **Change:** Couple `DellPeakShift` and `PhysicsClient` with equal energy.
- **Done when:** The identity is asserted within the tolerance.

#### IMP-1056. Join the fabric to the training step

P2, effort M, not visual

- **Problem:** Stalls and step time live in two apps.
- **Change:** Couple `PhysicsFabric` and `PhysicsCompute` through exchange time.
- **Done when:** Bytes sent equal bytes received.

#### IMP-1057. Join a UPS to a storage array's cache

P2, effort M, not visual

- **Problem:** One app ends with the lights off and another begins there.
- **Change:** Couple `PhysicsRackPower` to `DellPERC13`.
- **Done when:** The time of the power loss is the same in both.

#### IMP-1058. Let a chain run backwards

P2, effort M, not visual

- **Problem:** Heat affects the load only in one direction.
- **Change:** Show one feedback chain with its rounds.
- **Done when:** It converges in the allowed rounds or says that it did not.

#### IMP-1059. Name the seam that carries the most doubt

P2, effort M, not visual

- **Problem:** Each seam lists its estimates.
- **Change:** Rank seams by how far the end moves.
- **Done when:** The rank comes from real runs with each constant moved.

#### IMP-1060. Draw the chain as a train

P3, effort S, visual

- **Problem:** Seams are cards.
- **Change:** Show twins as carriages with the value on the coupling.
- **Done when:** The values equal the seam's two sides.
