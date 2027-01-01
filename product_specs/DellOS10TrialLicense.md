# PowerSwitch OS10 licence: goes when a switch's system is installed anew, and nobody misses it for 120 days

- **Twin:** `DellOS10TrialLicense` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellOS10ZeroTouch` has a new switch fetch its settings. `DellPowerSwitchE3200` starts from the small program that installs the system. `DellEnterpriseSONiC` is about restarting parts of the system. This one is about a paper that lay in the same place as the system, and about a fault that comes four months after its cause.

## The idea

A switch plays up, and somebody does the thorough thing. They wipe it and install its system again from a file. An hour later it runs, and the settings come back from a copy. Everybody is pleased. But the switch came from the factory with a permission to run this system for good, and that permission was a small file beside the system, and it has been wiped along with it. The system doesn't say a word. It allows itself 120 days on trial, and in these it does everything. Four months later the time is up. What happens then depends on how old the system is. In one release the switch writes a line on its screen every hour, and goes on working. In older ones it starts anew every 72 hours, and then every cable in it is dead for a few minutes. Nobody thinks of the evening four months ago. They look for a fault in the power, in the memory, in the last update. All that is missing is a file of a few lines, which the owner has paid for long ago.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A system that was loaded in the factory has a permanent licence. One that is downloaded to try out has a licence for 120 days | quoted in part from Dell's guide for release 10.5.1 ([copy](https://www.manualowl.com/m/Dell/PowerSwitch-S4112F-ON/Manual/591936?page=31)) |
| If the factory's system is deleted in the installer, "you must re-install the license" | quoted from the same guide |
| In that guide the switch writes an error on its console every hour once the trial is over: "Evaluation license expired. Please install a valid perpetual license." | quoted from the same guide |
| The guides for 10.4.0 and 10.4.1 say that one should buy a licence "to avoid the OS10 device rebooting every 72 hours" | quoted from both ([10.4.0](https://www.manualowl.com/m/Dell/MX9116n/Manual/591712?page=26), [10.4.1](https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591960?page=27)) |
| The licence belongs to one switch. Its file carries the service tag as its name, and it can be copied to a USB stick and installed from there | read in the 10.4.0 guide and in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/networking-general/os10-license-backup-format-vs-installation-format/6622a9c46741034a99291e21)) |
| Whoever lost it gets it again through the account of the person who bought the switch, or from Dell's support. For a used switch this can be hard | read in the same thread |
| That a switch says nothing of its own accord during the trial | inferred. The command `show license status` shows the state |
| 180 days, and a licence that is put back on day 150 | illustrative |

**Added up:** 120 quiet days, then 30 until somebody finds the cause. In the release that writes, 30 times 24 is 720 lines. In the release that restarts, 30 days divided by 3 is 10 restarts.

## The picture

No address of a picture was seen. Use a drawing of a cabinet with a drawer and a calendar. Do not copy anything.

## The map

A workshop, and in it a cabinet that sorts parcels by itself. **On the floor beside it is a bin with the old insides, and among them lies a small certificate with a seal.** In the cabinet are new insides, clean and busy. **Inside the door hangs a tear-off calendar of 120 leaves that nobody looks at, because the door is shut.** On the wall is a long strip of paper with 180 squares. **The first 120 squares are all the same, and the change only begins after them.** From there on a second strip shows two ways: on one the cabinet calls something out every hour and goes on sorting, on the other it goes dark every third day and the parcels fall on the floor. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `four-months-of-silence`. **Ledger:** 180 days from the evening of the new installation: still to come, gone by quietly, gone by with the licence missing and the trial over. The total is 180 on every step.

| Step | What happens | Still to come / quiet / trial over | Restarts so far, in the older releases |
|---|---|---|---|
| 1 | The system is installed anew. The licence went with the old one | 180 / 0 / 0 | 0 |
| 2 | A month later everything works | 150 / 30 / 0 | 0 |
| 3 | The last day of the trial | 60 / 120 / 0 | 0 |
| 4 | A month of complaints, until somebody asks for the licence | 30 / 120 / 30 | 10 |
| 5 | The file is put back, and the last month is quiet | 0 / 150 / 30 | 10 |

Step 3 makes the claim: the cause is 120 days old, and nothing has shown it until today. Had somebody asked for the licence's state on the first evening, the whole middle of the table would be missing. The cost lies on that evening: one more thing to copy before the wiping, and one more thing to look at afterwards, at ten at night when everything seems to be running.

## Components, builds and tour

- **Categories:** cabinet, old insides, certificate, calendar, strip of days, hourly line, restart, USB stick.
- **Builds:** Licence copied before and put back. Licence forgotten, release 10.5.1. Licence forgotten, release 10.4. A used switch whose buyer can't be found.
- **Signature step:** `quiet-until-day-120`
- **Question:** A switch of an older release restarts every three days. Nothing was changed on it for four months. What is worth a look? A: what was done to it four months ago. B: whether the sun falls on it. C: how many cables are in it. Answer: A.

## Tests that only this twin has

- The three figures add to 180 on every step.
- During the trial no restart and no line is counted.
- A switch whose licence is put back before day 120 never shows a sign of it.
- The number of restarts is the days after the trial divided by three, and only in the older releases.

## Open questions

- From which release on does the switch write a line and no longer restart? The guides that were read are 10.4.1 and 10.5.1, and the change lies between them.
- What do the newest releases do? They weren't read, and this decides how the last two steps are drawn.
- Does a switch that has run out still do everything, apart from the line? The 10.5.1 guide names nothing that stops, and no list was found.
- Does the newer place for licences on Dell's site, which a moderator names, give them out in the same way?
