# Dell Telecom Infrastructure Automation Suite: puts every server back to the plan, the one included that somebody saved by hand last night

- **Twin:** [`DellTelecomAutomationSuite/`](../DellTelecomAutomationSuite/README.md) · **Family:** edge · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellOpenManageEnterprise` finds what differs and waits for a time that somebody has set. The spec for [`DellOpenManageAnsible`](DellOpenManageAnsible.md) runs when it is started. This one has a plan and keeps to it, and the subject is who tells the plan.

## The idea

A mobile network stands on servers at ten thousand masts. Nobody can look after each of them. So one writes down once how such a server has to be, and a program sees to it that all of them are so. If one differs, it is noticed and brought back. This is called a declared state, and for ten thousand masts it is the only thing that works. It has one peculiarity. The program doesn't ask why something differs. Last night a mast failed. Somebody got up, found a setting, changed it, and the mast worked again. In the morning the program finds a server that isn't as it is written, and puts it right. The mast fails again. Nobody has made a mistake. The one at night had only done half the work. They had mended the server, and not the plan.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The suite sets up servers, systems and cloud software from descriptions of what is wanted, written in the open format TOSCA | read from Dell, summarised ([solution brief](https://delltechnologies.com/asset/zh-hk/solutions/service-provider-solutions/briefs-summaries/dtias-solution-brief.pdf)) |
| It holds a golden configuration, notices what differs, and lets operators replace or rebuild servers | read from Dell, summarised ([blog](https://www.dell.com/en-us/blog/what-do-automation-and-martial-arts-have-in-common)), in a copy from 2026-11-17 |
| The older Bare Metal Orchestrator "detects and remediates" what differs, for up to 75,000 servers, also from HPE and Supermicro | read from Dell, summarised ([older brief](https://www.delltechnologies.com/asset/en-ie/solutions/service-provider-solutions/briefs-summaries/bare-metal-orchestrator-solution-brief.pdf)) |
| The suite is what became of the Orchestrator | inferred. No page that was read says so |
| Today's suite brings a differing server back by itself | not certain. The blog says that operators can do it |
| 10,000 servers, 40 of them changed by hand, one of these in the night for a good reason | illustrative |

**Added up:** 40 of 10,000 are 0.4 percent. To find them by hand, at five minutes a server, would take 833 hours. The program needs no hours of anybody for it. But one of the 40 was right, and the program can't tell which.

## The picture

No address of a picture was seen. Use a drawing of masts and one sheet of paper. Do not copy anything.

## The map

At the top hangs a single sheet of paper with a small drawing of a server on it. **From the sheet fine threads run down to a whole field of masts, and at the foot of each stands a server that looks like the drawing.** A few look a little different and glow orange. **A figure goes from one orange server to the next and turns it back to the drawing, without looking up at the mast.** **At one mast stands a person with a torch and a spanner. Theirs glows orange too, and its mast is the only one that had been dark before.** On the sheet itself, at the bottom, is an empty line with a pencil beside it. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `plan`. **Ledger:** 10,000 servers: as in the plan and well, different, as in the plan and down. The total is 10,000 on every step.

| Step | What happens | As planned / different / as planned and down | What the plan says |
|---|---|---|---|
| 1 | Over the months, 39 have been changed by hand | 9,961 / 39 / 0 | the old value |
| 2 | At night a mast fails because of a setting | 9,960 / 39 / 1 | the old value |
| 3 | Somebody changes it there, and the mast works | 9,960 / 40 / 0 | the old value |
| 4 | In the morning the program puts all 40 right | 9,999 / 0 / 1 | the old value |
| 5 | The value is changed in the plan, and all servers follow | 10,000 / 0 / 0 | the new value |

Step 5 makes the claim: one line on one sheet, and what helped one mast now helps all. Step 4 is the cost, and it is the same program doing the same thing.

## Components, builds and tour

- **Categories:** plan, servers, masts, comparing, putting back, night shift, change to the plan, other makers' servers, open formats.
- **Builds:** A network with ten thousand masts. One with thirty, where a list on the wall would do. A network in which the program only reports and a person decides.
- **Signature step:** `mend-the-plan`
- **Question:** At night you change a setting on one server, and it works again. A program keeps all servers to a plan. What do you have to do as well? A: restart the program. B: change the plan. C: nothing. Answer: B.

## Tests that only this twin has

- The three figures add to 10,000 on every step.
- After each round, no server differs from the plan.
- A change by hand never outlasts a round, whether it was good or bad.
- A change to the plan reaches all servers and not only the one that was ill.

## Open questions

- Does the suite act by itself, or does it only show what differs? If it only shows, step 4 needs a person who clicks without asking, which happens too.
- Can a single server be excepted for a while? That would be the right thing for the night shift.
- Is this still sold under this name? The pages for it now lead to general pages. The Dell Automation Platform may have taken its place.
