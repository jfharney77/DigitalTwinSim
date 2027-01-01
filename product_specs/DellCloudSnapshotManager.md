# PowerProtect Cloud Snapshot Manager: protects machines that did not exist when the rule was written, and passes over one with a spelling mistake

- **Twin:** [`DellCloudSnapshotManager/`](../DellCloudSnapshotManager/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerProtectOne` writes one rule, and storage is made for it. The spec for `DellPowerProtectDataManager` is about backing up virtual machines without stopping them. This one is about how a machine comes under a rule at all.

## The idea

In a cloud, machines come and go by the hour, and nobody tells the person in charge of backup. A list of machines to protect is out of date on the day it is finished. So this service lets you write the rule for a label instead. Everything that carries the label is saved tonight, whoever made it and whenever. A machine that is born on Tuesday with the right label is safe on Tuesday night, and nobody had to think of it. The label is a word that people type, though. A machine with the wrong word is not refused and does not raise an alarm. It is simply not meant.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A service on the web for Amazon, Microsoft and Google clouds, with nothing to install | read from Dell, summarised ([product page](https://www.dell.com/en-us/lp/dt/cyber-resilience-powerprotect-cloud-snapshop-manager)) |
| A plan names its machines one by one, or by the name and value of a tag | read in Dell's online help, summarised ([protection plan](https://storage.googleapis.com/csm-html-docs/OnlineHelp/GUID-704C2303-DCD3-431C-A443-A77BC6DBD702.html)) |
| A new machine with the right tag joins the plan by itself and is saved at the next scheduled time | read in the same help |
| It makes snapshots and deletes them when their time is up. Copies go to other regions, and with Amazon to other accounts | read in the same help |
| Snapshots can be moved to a Data Domain in the cloud, which stores equal parts once | read from Dell, summarised ([data sheet](https://cdn.blueally.com/sanstorageworks/datasheets/data-protection/dellemc_csm_ds_multicloud.pdf)) |
| Amazon treats "Backup" and "backup" as two different tags | from memory |
| 400 machines in the end, 20 with a wrong label | illustrative |

**Added up:** 300 + 100 = 400. 400 - 20 = 380.

## The picture

This is a service, and Dell's page shows a mood picture and no screen. The twin draws its own. Pair nothing with it. If a screen is found, show it live from Dell (skill, step 8). Do not copy it.

## The map

A field of 400 small squares, coming up and going out. **Each has a tag on a string, and on most of them stands the same word.** A comb passes over the field once a night. **It catches the strings with that word and leaves the others standing**, among them one whose word is off by a letter. Beside the field lies an old paper list with 300 names. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `label`. **Ledger:** machines: saved last night, running and not saved, not yet there. The total is 400 on every step.

| Step | What happens | Saved / not saved / to come |
|---|---|---|
| 1 | Somebody has picked all 300 machines by hand | 300 / 0 / 100 |
| 2 | Three months later 100 more are running. Nobody has touched the list | 300 / 100 / 0 |
| 3 | The plan is changed to a label. All have one, and on 20 it is misspelt | 380 / 20 / 0 |
| 4 | Somebody looks for machines without the right word and corrects them | 400 / 0 / 0 |
| 5 | A team tidies up its labels and renames them on 150 machines. The night passes without an error | 250 / 150 / 0 |

Step 3 makes the claim and shows its flaw at once. Step 5 is the cost: the safety of 150 machines hung on a word that others could change.

## Components, builds and tour

- **Categories:** clouds, kinds of things to protect, plans by name and by label, timetable, how long to keep, copies elsewhere, moving to cheaper storage, who may change what, reports, getting one file back.
- **Builds:** A firm whose programmers start and stop machines all day, and whose tools put the label on. A firm with twelve servers that never change, for which a list is safer.
- **Signature step:** `born-with-the-right-word`
- **Question:** The nightly report shows no errors. Is everything protected? A: yes. B: only what carries the label. C: only what is older than a day. Answer: B.

## Tests that only this twin has

- Machines add to 400 on every step.
- A machine without the exact label is never saved by a plan that goes by labels.
- The engine reports success on step 5, because every job that was started has ended well.
- A new machine is first saved at the next scheduled time and not earlier.

## Open questions

- Whether the service itself shows machines that no plan covers. If it does, step 4 has a button, and the page should name it.
- What becomes of the old snapshots of a machine that has fallen out of its plan. They may be deleted on time, or stay and cost money.
- What it costs. Dell's page has a trial of 90 days and no price.
