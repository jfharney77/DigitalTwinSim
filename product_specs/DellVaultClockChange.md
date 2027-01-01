# PowerProtect Cyber Recovery schedule: counts 24 hours and not days, so after the clocks go back the vault opens before the backups are ready

- **Twin:** `DellVaultClockChange` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** `DellPowerProtect` shows the gap between the vault and the world that opens only for a moment. The spec for `DellOneFSClockSkew` is about a clock that runs a little wrong. This one is about two clocks that are both right.

## The idea

A company keeps a last copy of its backups in a vault, and the line to it is cut all day. Once a night it opens for a short time, takes in what is new, and closes again. When should it open? Just after the backups have finished. Somebody has set that up once: backups until five, vault at half past five. What was stored is "every 24 hours", and that seems to be the same thing. It is the same on 363 days. On one Sunday in autumn the night has 25 hours. The backup program goes by the clock on the wall and finishes at five, as always. The vault counts its 24 hours and opens at half past four. At that moment some of the backups aren't there yet, so it takes what it finds and shuts the door. It stays that way every night until somebody notices, and there is no error anywhere, for everything was copied that was there.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "Time changes or daylight savings changes in the spring and fall may cause schedules to run an hour late or early" | quoted from Dell ([article 000197427](https://www.dell.com/support/kbdoc/en-il/000197427/time-change-causes-schedule-issues)) |
| The reason is the setting to run every 24 hours | read in the same article, summarised |
| "The only fix is to manually update the schedules to run at the correct times" | quoted from the same article. It is done by the security officer of the vault |
| In NetWorker a backup that is set for the hour that is left out in spring doesn't run that night | read in Dell's forum, summarised ([thread](https://www.dell.com/community/NetWorker/Daylight-Savings-Time-tip/m-p/6781575)) |
| 24 hours after 5:30 on the Saturday is 4:30 on the Sunday when the clocks go back, and 6:30 when they go forward | arithmetic |
| That the backup program follows the clock on the wall | assumed for the trace. It depends on the program |
| 20 backup jobs, of which 7 finish between half past four and five | illustrative |

**Added up:** in autumn 13 jobs reach the vault and 7 are too late, every night. They come in on the following night, a day old. In spring all 20 get there, and the vault opens at half past six instead, an hour nearer to people coming to work.

## The picture

No address of a picture was seen. Use a drawing of a vault door with two clocks. Do not copy anything.

## The map

A street with a loading yard on the left and a vault on the right. **In the yard hangs a clock with hands, and when it shows five, the last of twenty boxes stands ready.** **Over the vault there is no clock, only an hourglass that runs for exactly 24 hours.** When it is empty, the door opens, a porter fetches what stands in the yard, and the door shuts. **One night somebody climbs a ladder and turns the hands back by an hour. Nobody touches the hourglass.** **The porter comes, finds thirteen boxes and seven empty squares on the ground, and takes the thirteen.** On the porter's list there is a tick beside each box taken, and no line for a box that wasn't there. A person with a key stands in front of the hourglass and is the only one who may turn it. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `twenty-four-hours`. **Ledger:** the 20 jobs of one night: in the vault by the morning, left in the yard until the next night. The total is 20 on every step.

| Step | What happens | In the vault / left outside | Vault opens at |
|---|---|---|---|
| 1 | Summer, and everything is in step | 20 / 0 | 5:30 |
| 2 | The night the clocks go back | 13 / 7 | 4:30 |
| 3 | A month later, and nobody has noticed | 13 / 7 | 4:30 |
| 4 | The security officer sets the schedule anew | 20 / 0 | 5:30 |
| 5 | The night the clocks go forward | 20 / 0 | 6:30 |

Step 2 makes the claim: both clocks run perfectly, and a third of the night's work stays outside. Step 3 is the cost. If the company is attacked in that month, seven systems in the vault are a day older than anybody believes. Step 5 is the harmless direction, and it is the reason why a check in spring finds nothing wrong. The cure is a line in the calendar for two Sundays a year.

## Components, builds and tour

- **Categories:** clock with hands, hourglass, yard, box, vault door, porter, list, key.
- **Builds:** A place where the clocks change. A place where they don't. A schedule with two hours to spare.
- **Signature step:** `the-hourglass-does-not-know-autumn`
- **Question:** A vault opens every 24 hours, half an hour after the backups end. The clocks go back by an hour. When does it open now, by the clock on the wall? A: at the same time. B: an hour earlier. C: an hour later. Answer: B.

## Tests that only this twin has

- The two figures add to 20 on every step.
- Exactly 24 hours lie between two openings, on every night, until somebody edits the schedule.
- In a place without a change of clocks, the ledger never moves.
- With two hours to spare, autumn leaves nothing outside.

## Open questions

- Does the schedule screen show "every 24 hours" or a time of day? It decides how easily somebody can see the mistake. Only the summary was read.
- Is it still so in the newest version? The article gives no version.
- Does the vault report how old each copy is? That would be the place where step 3 could be noticed.
- The seven late jobs are an example. A company whose backups end at two in the morning never sees any of it.
