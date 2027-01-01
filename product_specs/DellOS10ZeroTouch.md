# SmartFabric OS10 Zero-Touch Deployment: lets forty switches set themselves up by doing what the first answer on the network tells them

- **Twin:** [`DellOS10ZeroTouch/`](../DellOS10ZeroTouch/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerSwitchE3200` shows how a bare switch gets its operating system. The spec [`DellSmartFabricServices`](DellSmartFabricServices.md) is about a network that makes its settings up by itself. Here the settings are written by a person beforehand, and the question is how they get into the switch, and from whom.

## The idea

Forty new switches lie in their boxes. In the usual way someone goes from one to the next with a laptop and a cable and types. With Zero-Touch Deployment one plugs them in and leaves. When a switch starts for the first time, it calls into the network: who am I, and what shall I do? A server answers with an address and the name of a script. The switch fetches it, installs what it says, restarts once and is ready. Nobody has touched it. But look at the call once more. The switch does not know whom it is asking. It has no key and no password, for it is new. It takes the answer that comes. In one's own room, on the first day, that is a good way to work. In a network that is in use, whoever answers first is in charge.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It is on by itself when a switch with OS10 from the factory starts for the first time | read from a copy of Dell's guide, summarised ([guide 10.5.0, page 107](https://www.manualowl.com/m/Dell/MX9116n/Manual/591713?page=107)) |
| The switch asks on all its ports. The DHCP server gives an address and, as option 240, the place of a script | read on the same page |
| The script names up to three files: an operating system, a list of settings, and a program to run at the end. At least one is needed | read on the same page |
| If no such answer comes within five minutes, the switch gives up and waits for a person | read on the same page |
| While it runs, nobody can change settings at the switch. It restarts once at most | read on the same page |
| It works only with IPv4 | read on the same page |
| It can be started again later by an order, which deletes the old settings | read from the same guide, summarised ([page 108](https://www.manualowl.com/m/Dell/MX9116n/Manual/591713?page=108)) |
| A security rule for American government networks says that it must be off once a switch is in use, because the file on its way can be caught and changed | read in a copy of the rule, summarised ([V-269885](https://www.stigviewer.com/stigs/dell_os10_switch_router/2024-12-11/finding/V-269885)) |
| Whether OS10 can check a signature on the script | not known |
| 40 switches and 15 minutes for each by hand | illustrative |

**Added up:** 40 switches at 15 minutes are ten hours with cable and laptop. By itself it is one restart, for all at the same time. A wrong line typed by hand is in one switch. In the file it is in all 40.

## The picture

No address of a picture was seen. Use Dell's picture of the `DellPowerSwitchS5448F` twin for a switch, if it is suitable, and a drawing of the call. Do not copy anything.

## The map

On the left stand forty identical switches, still with a tag on the handle. **From each comes the same speech bubble with a question mark.** In the middle is the network, drawn as a hallway. **At its end sits a server with a sheet of paper, and it hands the same sheet to everybody.** On the switches that have their sheet a green light goes on. By the wall is an hourglass for five minutes. **In the hallway, a little nearer to the switches than the server, stands a second figure with a sheet of its own.** At the first start the place is empty and only its outline is drawn. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `ask`. **Ledger:** 40 switches: set up rightly, asking, not right. The total is 40 on every step.

| Step | What happens | Right / asking / not right | Minutes at a switch with a cable |
|---|---|---|---|
| 1 | All are plugged in and ask | 0 / 40 / 0 | 0 |
| 2 | The server gives addresses but names no script. After five minutes they give up | 0 / 0 / 40 | 0 |
| 3 | Option 240 is added, and the switches are started once more | 40 / 0 / 0 | 0 |
| 4 | Months later the file is changed, with one wrong digit, and all are told to begin again | 0 / 0 / 40 | 0 |
| 5 | The digit is right again. But one switch gets its answer from a laptop that somebody has plugged in | 39 / 0 / 1 | 0 |

Step 3 makes the claim, and the last column is its proof on every step: no one was there. Steps 4 and 5 are the cost of exactly that. No one was there who could have noticed. A person with a cable makes a mistake once, and knows at whose switch they are standing.

## Components, builds and tour

- **Categories:** first start, DHCP server, script, operating system file, list of settings, last program, time limit, switching off.
- **Builds:** Forty switches in a new hall with a network of their own. Two switches in an office, where a cable is quicker. A network in use, where the feature is off as the rule demands.
- **Signature step:** `nobody-was-there`
- **Question:** A new switch asks the network what to do. How does it know that the right server is answering? A: by a password. B: it does not, it takes the answer that comes. C: by the length of the cable. Answer: B.

## Tests that only this twin has

- The three figures add to 40 on every step.
- Without option 240 no switch is ever set up by itself.
- All switches that got the same file have the same settings, right or wrong.
- With the feature switched off, no answer from the network changes a switch.

## Open questions

- Which wins if two servers answer? For DHCP it is usually the first that arrives, but how OS10 chooses was not read.
- Does the feature stay on after a successful run? The rule treats it as something to be switched off by hand. The guide only says how to do that.
- The guide read is for version 10.5.0 and was a copy on another site. The newest one should be opened before a build.
