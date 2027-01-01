# PowerScale security scan: reads the label on the door and not the lock, so a hole that was mended long ago is reported every night

- **Twin:** `DellSecurityScanLabel` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** `DellDataProtectionAdvisor` lays two lists side by side and finds what is missing from one. The spec for `DellOneFSAntivirus` looks into files. `DellSupportAssistBusiness` weighs false alarms against missed ones. Here every alarm has the same cause, a number that was never changed, and a true one would look just the same.

## The idea

Many companies have a program that goes round the network at night and tries the doors. At a storage cluster it asks the sign-in service for its name, and the service answers with name and version. The program has a book in which the known holes of every version are listed. This version has twelve. In the morning there are twelve red lines on somebody's desk. But the holes have been mended. When a hole becomes known, Dell often takes the patch from the newer version and puts it into the older one, because a small patch upsets less than a new version. The lock is new. The label on it is the old one. So the report is wrong, and it will be wrong again tomorrow, for what it reads is the label. After a month nobody reads the twelve lines any more. And if a thirteenth came that was true, it would look like the others.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Scans of the sign-in service of a PowerScale can show an older version although the repairs are in it | read from Dell, summarised ([article 000500984](https://www.dell.com/support/kbdoc/en-us/000500984/onefs-security-scans-for-ssh-show-older-versions?lang=en)) |
| Scanners that go by the version "cannot account for backported fixes." | quoted from the same article |
| Dell calls a version reported by a scanner "never authoritative" on which repairs a system has | quoted from the same article |
| The way to find out is Dell's list of security notices, or a support case with the whole report | read in the same article |
| For its switches Dell names another reason: a scanner goes by the version alone and doesn't look whether the part with the hole is in use | read from Dell, summarised ([article 000217210](https://www.dell.com/support/kbdoc/en-qa/000217210/dell-networking-os6-os9-et-os10-faux-positif-cve-2023-38408?lang=en)) |
| For one release of the Data Domain Dell lists nine such reports, with a reason for each | read from Dell, summarised ([article 000200174](https://dell.com/support/kbdoc/en-us/000200174/dell-emc-datadomain-false-positive-security-vulnerabilities-for-ddos-7-9-0-0)) |
| A real hole stands on the report beside the false ones and looks the same | inferred. No page describes such a case |
| Twelve findings, one of them real | illustrative |

**Added up:** 12 findings are 11 that were mended and 1 that wasn't. After the repair they are 12 and 0, and the report still has 12 lines, because the label is the same.

## The picture

No address of a picture was seen. Use a drawing of a night watch with a lantern. Do not copy anything.

## The map

A street at night with twelve doors on one large house. **On each door hangs a brass plate with an old year on it, and below the plate sits the lock.** On eleven doors the lock is new and shines. On one it is as old as the plate. **A watchman goes from door to door, holds the lantern up to the plate and writes down the year. The lantern never comes down to the lock.** In the morning the list lies on a desk, twelve lines in red. Beside it lies a second book, thicker and without colors, in which the locksmith has entered each lock that was changed. **Only when somebody lays the two side by side does a line turn grey.** Behind the desk is a shelf with the lists of the last thirty nights. They are all the same, and the upper ones haven't been opened. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-lantern-never-comes-down`. **Ledger:** the 12 findings of the scan: a real hole, already mended, not looked up. The total is 12 on every step.

| Step | What happens | Real / mended / not looked up | Red lines on the next report |
|---|---|---|---|
| 1 | The scan reads the version and lists twelve known holes | 0 / 0 / 12 | 12 |
| 2 | Somebody looks up five in Dell's notices. All five were mended | 0 / 5 / 7 | 12 |
| 3 | After nine the matter seems clear, and the rest is to be waved through | 0 / 9 / 3 | 12 |
| 4 | They are looked up all the same, and one is real | 1 / 11 / 0 | 12 |
| 5 | The repair goes in, and the version keeps its number | 0 / 12 / 0 | 12 |

Step 4 makes the claim: eleven were false and one was true, and on the report nothing set it apart. Whoever had stopped at nine would have been right nine times. Step 5 is the odd part. The system is now sound, and the last column hasn't moved since step 1. It can't, because it counts labels. The cost is an hour of somebody's reading for each new list, and that will never be saved by a better scan of the same kind. It can be written down once which lines have been checked, as long as the note names each hole and not simply the version.

## Components, builds and tour

- **Categories:** door, brass plate, lock, watchman, lantern, red list, locksmith's book, shelf.
- **Builds:** All mended. One real among twelve. The whole version waved through. A part that isn't in use.
- **Signature step:** `twelve-again-tomorrow`
- **Question:** A scan reports an old version with twelve holes. Dell's notices say that all are mended. What will the scan say tomorrow? A: nothing. B: twelve again, because it reads the version. C: eleven. Answer: B.

## Tests that only this twin has

- The three figures add to 12 on every step.
- The number of red lines depends on the version and not on the repairs.
- A repair moves a finding from real to mended and never removes a line.
- No finding counts as mended before it has been looked up.

## Open questions

- Why doesn't Dell change the number when it puts a patch in? The article says that it sometimes isn't done and gives no reason.
- Some scanners can sign in and look more closely. Whether that works on a PowerScale wasn't checked, and it would make a fifth build.
- The same happens with the server's management chip. In a forum thread a customer was sent to a notice first and to support if the report stayed. Should the twin be about the storage alone?
- The wording must not read as a reason to ignore scans. Step 4 is there for that, and somebody who works in security should read it.
