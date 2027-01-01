# Dell Incident Recovery Retainer: hires the fire brigade before the fire, and after a quiet year the hours are gone

- **Twin:** [`DellIncidentRecoveryRetainer/`](../DellIncidentRecoveryRetainer/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerProtect` keeps a copy of the data where no attacker can get at it, and `DellCyberDetect` finds the last clean one. The spec for `DellProSupportInfrastructure` asks when a clock starts. This one is about people, bought by the hour and in advance.

## The idea

On a Monday morning every file in a company has a strange ending. Now it needs people who have seen this before, and it needs them today. But first someone has to find such people, get a price, have a contract read and signed, and explain the whole network to strangers. That takes days, and in those days nothing gets better. With the retainer all of that has been done in peace, months before. There are 60, 120 or 240 hours in an account. After the call there is a meeting within about two hours, and six hours later someone is at work. The catch is on the other side of the calendar. The hours last a year. Whoever has had luck owns something that is running out, and has to think of it in time and use the hours to repair weak places. Nobody gets money back because it didn't burn.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 60, 120 or 240 hours, for a year | read from Dell, summarised ([page](https://www.dell.com/en-us/lp/incident-recovery-retainer-service)), in a copy from 2026-12-16 |
| About two hours from the call to a first meeting, six more until someone works from afar, 24 until someone is on the spot | read from Dell, summarised ([service description, April 2025](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/incident-recovery-retainer-service-sd-en.pdf)). On the spot costs extra and needs Dell's consent |
| It begins with a week in which Dell looks at plans, backups and the network. These hours are counted apart from the others and can't be moved | read in both |
| Hours that are not needed for an attack may be used for advice and for closing gaps | read in both |
| What isn't used within twelve months is neither paid back nor carried over | read in the service description |
| Work from afar is counted in blocks of four hours, on the spot in blocks of forty | read in the service description |
| No promise that attacks are prevented, no penalties | read in the service description |
| Without a contract the first days go by with looking for help | from memory of how such cases are told. No figure was read |
| The two incidents and their hours | illustrative |

**Added up:** Two and six are eight hours from the call to the first helper. In the example, 48 hours go on the first attack and eight on a second, 40 on advice, and 24 are left at the end. That makes 120.

## The picture

Dell's page has a picture at `https://i.dell.com/is/image/DellContent/content/dam/ss2/page-specific/dell-com-landing-page/incident-recovery-retainer-service/fast-response-685x800.png?fmt=jpg&wid=685&hei=800`. The address comes from Dell's page; the picture was not looked at. A service has no housing, so the twin draws an account and a calendar. Show it live from Dell (skill, step 8). Do not copy it.

## The map

**On the left stands a glass with 120 tokens, one for each hour. From it three pipes lead out: one to a burning house, one to a workbench and one to a drain.** Over the drain hangs a calendar with twelve leaves, and **the drain opens only when the last leaf falls**. On the right a second company is drawn, smaller and pale, without a glass, and in front of it a desk with an unsigned contract. **A clock over each of the two shows how long it has been since the call.** In the front lies a folder with the plan from the first week. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `retain`. **Ledger:** the 120 hours: spent on attacks, spent on advice, still there, lapsed. The total is 120 on every step.

| Step | What happens | Attacks / advice / there / lapsed | Month |
|---|---|---|---|
| 1 | The contract begins. In the first week the plan is made | 0 / 0 / 120 / 0 | 1 |
| 2 | An attack. Eight hours after the call the first helper is at work | 48 / 0 / 72 / 0 | 5 |
| 3 | A smaller alarm, over in two blocks of four hours | 56 / 0 / 64 / 0 | 8 |
| 4 | Somebody remembers the calendar and has the backups tested | 56 / 40 / 24 / 0 | 11 |
| 5 | The year is over | 56 / 40 / 0 / 24 | 13 |

Step 2 makes the claim: on the worst day nobody had to look for anybody. Step 5 is the cost. And the luckier the year was, the higher the cost would have been, if step 4 had been forgotten: with no attack and no reminder, all 120 lapse.

## Components, builds and tour

- **Categories:** hours, contract, plan, hotline, helpers from afar, helpers on the spot, project manager, backups, calendar.
- **Builds:** 60 hours for a small firm. 240 for one with many sites. The company without a contract, with its own clock.
- **Signature step:** `nobody-had-to-be-found`
- **Question:** The year is over, and 24 hours were not used. What happens to them? A: they are paid back. B: they are added to the next year. C: they are gone. Answer: C.

## Tests that only this twin has

- The four figures add to 120 on every step.
- Hours for work from afar are always a multiple of four.
- Nothing lapses before month 13, and nothing is left after it.
- The week of planning never touches the 120.

## Open questions

- Can the hours be used for several incidents? The page speaks of hours a year, and the service description also of one continuous piece of work. Step 3 depends on it.
- What happens in an attack that takes more hours than are left? They can surely be bought, and no price was read.
- How long does it really take without a contract? The pale company needs a figure with a source, or it has to be marked as invented.
