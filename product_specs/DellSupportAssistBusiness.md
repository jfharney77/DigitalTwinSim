# SupportAssist for Business PCs: sends for the repairer while the laptop still works, and is sometimes wrong

- **Twin:** [`DellSupportAssistBusiness/`](../DellSupportAssistBusiness/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellSecureConnectGateway` carries the news of a drive that has failed. The spec for `DellTechDirect` is about ordering a part when you know what is broken. Here nothing is broken yet, and that makes it a question of chance.

## The idea

A disk seldom dies without a sign. It reads a block twice, then ten times, and nobody looks. This program looks, on every laptop of a company, once a week, and sends the figures to Dell. There a rule decides whether the signs are bad enough, and then a part is sent before the user has noticed anything. An exchange on a day that suits you is a small thing. The same disk on the morning of a presentation is a large one. But a sign is not a certainty, and Dell says so itself. If the rule is strict, some disks die without a warning. If it is lenient, healthy ones are taken out. You can move the line, and you cannot get rid of it.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It warns of parts that are likely to fail. A warning means a risk and is no guarantee that the failure will come | read from Dell, summarised ([product page](https://www.dell.com/en-ie/lp/dt/supportassist-business-PC), stored copy of 2026-11-25) |
| No extra charge with Dell's ProSupport plans. The laptops are looked after in TechDirect | read from the same page |
| A scan runs once a week unless you change it | read in a test paid for by Dell, summarised ([Principled Technologies](https://delltechnologies.com/asset/ja-jp/services/support/industry-market/principled-technologies-comparison-report-of-prosupport-plus-vs-manual-approach.pdf)) |
| Up to 641 hours of work saved in a year with 1,000 devices. The figure is worked out from ten laptops and leaves repairs out | read in the same test |
| A hard drive is Dell's usual example. Which other parts are covered was not found | read in the press, summarised ([eWeek](https://www.eweek.com/de/pc-hardware/dell-brings-predictive-support-capabilities-to-business-pcs-tablets/)) |
| 1,000 laptops, 40 dying disks in a year, 28 of them seen in time, 6 false alarms | illustrative. Dell gives no figures for right and wrong warnings |

**Added up:** 954 + 28 + 12 + 6 = 1,000. Of 34 warnings 28 are right, which is 82%, and of 40 deaths 28 are seen, which is 70%.

## The picture

- **Screens in an office with the service open:** [Dell's page](https://www.dell.com/en-ie/lp/dt/supportassist-business-PC), [the picture](https://i.dell.com/is/image/DellContent/content/dam/images/lifestyle/with-product/places/offices/gettyimages-1143353555-dell-pro-max-mc14250t-notebook-p2725he-u3225qe-km7321w-sd25tb4-wb5023-techdirect.psd?fmt=jpg&wid=1600&hei=1200&fit=constrain%2C1&qlt=95).

The address comes from Dell's page; the picture was not looked at. Pair the list of laptops and the warnings. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A thousand small laptops as dots, spread along **a scale from healthy to dying**. Across it lies **a line that the reader can move. To its right a van sets out for every dot.** Dots that really will die have a dark core, which the program cannot see. **Dark ones left of the line and light ones right of it are its two kinds of mistake.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `before-it-breaks`. **Ledger:** 1,000 laptops in a year: left alone and well, exchanged in time, died without help, exchanged for nothing. The total is 1,000 on every step.

| Step | What happens | Well / in time / died / for nothing |
|---|---|---|
| 1 | Without the program | 960 / 0 / 40 / 0 |
| 2 | It is on 800 of the laptops. The rest belong to people who travel and were forgotten | 955 / 22 / 18 / 5 |
| 3 | It is on all | 954 / 28 / 12 / 6 |
| 4 | The help desk is annoyed by the six and acts only on the strongest warnings | 957 / 20 / 20 / 3 |
| 5 | The old line is back, but the warnings go to a mailbox that nobody reads in August | 954 / 14 / 26 / 6 |

Step 3 makes the claim. Step 4 is the cost, seen from its other side: three exchanges saved and eight disks more that died. Step 5 is a reminder that a warning repairs nothing.

## Components, builds and tour

- **Categories:** program on the laptop, scan, what is sent to Dell, rule, warning, part on its way, scripts that repair by themselves, updates, plans, who may see what.
- **Builds:** A consultancy with 1,000 people on the road. A school whose laptops are backed up every night and stand next to a shelf of spares.
- **Signature step:** `a-sign-is-not-a-certainty`
- **Question:** You want no healthy disk to be exchanged. What do you pay for that? A: nothing. B: more disks die without a warning. C: the scan takes longer. Answer: B.

## Tests that only this twin has

- The four figures add to 1,000 on every step.
- Moving the line one way never improves both mistakes at once.
- In time and died together are always 40, whatever the program does.
- A laptop without the program is never in the second or fourth column.

## Open questions

- Real figures for right and wrong warnings. Without them the page must say on every step that they are invented.
- Which parts besides disks are watched. Batteries and fans are likely, and nothing was read.
- What exactly is sent to Dell. A paper on security exists and was not opened.
