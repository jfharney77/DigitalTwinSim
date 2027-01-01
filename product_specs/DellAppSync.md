# Dell AppSync: asks the database to hold still once, and makes all further copies from the copy

- **Twin:** `DellAppSync` · **Family:** storage · **Status:** proposed
- **Nearest twin:** `DellPowerStore` can make a copy of a disk in a moment, and does not know what is on it. The spec for `DellPowerProtectDataManager` is about backups that should not make a machine stop. Here nobody wants a backup. Ten people want the database.

## The idea

Developers, testers and the people who write reports all want the real data, fresh each morning. Taking it is quick, since the array copies a disk in seconds. But a database is never quite finished with writing. To get a copy that opens cleanly, it has to be asked to hold still for a moment, and customers wait in that moment. Ten copies are ten moments. AppSync asks once. It speaks to the database, has it finish its writing, lets the array make the copy, and lets it go on. All the others are copies of that copy, and the database never hears of them. The catch comes with the family tree. What is wrong in the first is wrong in all ten.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A first copy includes finding the parts of the database, and "freeze or thaw" | read from Dell, summarised ([AppSync and SQL Server](https://www.dell.com/en-us/infohub/articles/dell-appsync-integration-with-microsoft-sql-server)) |
| "Second-generation copies are created using the first-generation copy as the source, without impacting the application", and there can be several | read from the same paper |
| Only a first copy can be put back in place of the original | read from the same paper |
| If somebody has opened the first copy with recovery while a second one is refreshed, the second may not be usable | read from the same paper |
| Own scripts can run before and after a copy, and Dell names hiding personal data as a use | read from the same paper |
| Windows allows a database to be held for 60 seconds at most, and the copy itself 10 | read from Microsoft, summarised ([Volume Shadow Copy Service](https://learn.microsoft.com/windows-server/storage/file-server/volume-shadow-copy-service)) |
| For Oracle a copy can be made with the database in hot backup mode, or without any holding still | read from Dell, summarised ([AppSync and Oracle](https://www.dell.com/en-us/infohub/articles/dell-appsync-integration-with-oracle-database-server)) |
| Ten teams, each with a copy every morning. Five seconds for each holding still | illustrative |

**Added up:** ten times 5 seconds are 50 a morning. Once is 5.

## The picture

This is a program, and its pictures are screens.

- **Choosing how a copy is opened:** [Dell's page](https://www.dell.com/en-us/infohub/articles/dell-appsync-integration-with-oracle-database-server), [the screen for reading only](https://i.dell.com/assetlink/img/global/2332-005-v1-dl12u6j8-original.png) and [the one for writing](https://i.dell.com/assetlink/img/global/2332-006-v1-dl12u6jg-original.png), named as recovery settings.

The addresses come from Dell's page; the screens were not looked at. Pair the name of the plan, the kind of copy and the server on which it is opened. Show them live from Dell (skill, step 8). Do not copy them.

## The map

A tree that grows to the right. At its root **the running database, with customers in front of it**. One branch leads to **the first copy**. From there nine thin ones lead to nine more, each with a team. Under the root **a small clock that runs while the database holds still**. Beside the first copy a pen, where names are made unreadable before the others are made. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `copies`. **Ledger:** the ten copies: taken from the running database, taken from a copy, not there or not usable. The total is 10 on every step. Beside it: seconds in which customers wait.

| Step | What happens | Running / from a copy / missing | Waiting (s) |
|---|---|---|---|
| 1 | Every team takes its own | 10 / 0 / 0 | 50 |
| 2 | AppSync takes the first one and hides the names in it | 1 / 0 / 9 | 5 |
| 3 | The nine others are made from it. The database does not notice | 1 / 9 / 0 | 5 |
| 4 | A morning without holding still at all. The copies are as after a power cut and repair themselves when they are opened | 1 / 9 / 0 | 0 |
| 5 | Somebody is still working in the first copy when the nine are refreshed | 1 / 0 / 9 | 5 |

Step 3 makes the claim and step 5 is the cost: ten teams now hang on one copy that belongs to nobody. Give it an owner, and let nobody open it.

## Components, builds and tour

- **Categories:** the program and its helpers on the servers, plans and their timetable, databases it knows, arrays it knows, three ways to make a copy, opening a copy, scripts, putting one back.
- **Builds:** A bank with a test team in another country, which must never see a real name. A small firm with one developer, who needs one copy a week and no program for it.
- **Signature step:** `hold-still-once`
- **Question:** The original is damaged. Which copy can be put back in its place? A: any of the ten. B: only the first. C: none. Answer: B.

## Tests that only this twin has

- The three figures add to 10 on every step.
- Waiting time depends only on the copies taken from the running database.
- An error put into the first copy is in all that were made after it.
- No copy of the second kind is ever offered for putting back.

## Open questions

- Whether Dell still develops it. The papers are on its site, and the newest version was not looked up. PowerStore and PowerMax can also be reached by newer tools.
- How long a real database holds still. Five seconds is a guess, and Dell's papers give no figure.
- Whether the second copies stay usable when the first one is deleted. That was not found and changes the drawing of the tree.
