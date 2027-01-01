# Dell Client Device Manager: lets a few PCs meet a new update first, so that a bad one breaks six and not a hundred and twenty

- **Twin:** [`DellClientDeviceManager/`](../DellClientDeviceManager/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec [`DellTrustedUpdateExperience`](DellTrustedUpdateExperience.md) is about the day of the month on which Dell brings its updates out. [`DellManagementPortal`](DellManagementPortal.md) is about passwords. This one is about who in the company gets an update first and who gets it later.

## The idea

Every update has been tested, and now and then one still breaks something, because no maker has every PC with every program on the table. If all PCs in the company take it on the same day, they all break on the same day. So one doesn't let them. A small group gets the update at once. For the others there is a rule: show me only what is older than fourteen days. If nothing happens in the small group, the update has been tried on real desks by then. If something happens, IT blocks it, and the large group never sees it. That is a very cheap insurance. But the fourteen days apply to every update, also to the one that closes a door through which burglars are already coming.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| One program with three parts: updates, security, and data that the customer agrees to share with Dell. It takes over the abilities of Dell Command Update and Dell Trusted Device | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-in/000256137/dell-client-device-manager)) |
| Updates can be given out in a fast and a slow ring | read in the same article and in Dell's [brochure](https://www.delltechnologies.com/asset/en-us/solutions/business-solutions/educational-training/dell-client-device-manager-brochure.pdf). Neither explains the rings |
| A rule for all PCs can hide updates that are younger than a set number of days, from 0 to 45. There is also a switch for rings | read from Dell, summarised ([list of rules](https://www.dell.com/support/kbdoc/en-bd/000302110/reference-for-dell-client-device-managers-group-policy-objects-and-admx-configurations)), in a copy from 2026-10-22 |
| Single updates can be blocked. They are then neither offered nor installed, and it is written down | read from Dell, summarised ([guide, blocking](https://www.dell.com/support/manuals/en-us/dell-client-device-manager/dell_client-device-manager-v1_0_ug/locally-blocking-specific-software-updates-in-dcdm?guid=guid-16644c1e-8c25-4ffb-9009-2297594374c8&lang=en-us)) |
| Updates wait while someone is in a video call | read in the brochure |
| PCs with Qualcomm chips are not supported yet | read in the support article |
| That a ring is made with the rule on days | inferred. It is the most likely way, and it has to be checked |
| 1,000 PCs, 50 in the first group, 14 days, and a fault that hits 12% | illustrative |

**Added up:** 12% of 1,000 PCs are 120, and 12% of 50 are 6. So the small group saves 114 PCs. The price is 950 PCs times 14 days, 13,300 days on which a PC lacks an update that is already there.

## The picture

A program has no front to photograph, and no address of a picture was seen. Dell's brochure is the place to look for its pages. Use a drawn office with fifty and nine hundred and fifty desks. Do not copy anything.

## The map

A large office is seen from above, with a thousand small desks. **Fifty of them, spread over all departments, have a yellow edge.** At the left is a door through which updates come in, each as a parcel with a date. **From the door a short path leads to the yellow desks, and a long one with a calendar on it to all the others.** In the middle of the long path is a barrier, and beside it stands someone from IT. **If one of the yellow desks turns red, the barrier comes down.** In a corner is a second parcel with a lock on it, a repair for a hole. It lies on the same long path. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `rings`. **Ledger:** 1,000 PCs: with the newest update and well, broken by it, without it. The total is 1,000 on every step.

| Step | What happens | Well / broken / without | Days since the update came out |
|---|---|---|---|
| 1 | The old way: everybody at once, and the update has a fault | 880 / 120 / 0 | 0 |
| 2 | With rings: only the first fifty get it | 44 / 6 / 950 | 0 |
| 3 | Six people call. IT blocks the update and brings the six back | 0 / 0 / 1,000 | 2 |
| 4 | Dell brings out a better one. The fifty get it first, and after two weeks the others do too | 1,000 / 0 / 0 | 14 |
| 5 | A repair for a hole that is already being used comes out. The same rule applies to it | 50 / 0 / 950 | 13 |

Step 2 makes the claim, and step 1 stands beside it: the same fault, six and not a hundred and twenty. Step 5 is the cost. On the thirteenth day 950 PCs are still open, and the repair has been lying there since the first. The rule that protects against the maker's mistakes gives the same time to everybody else.

## Components, builds and tour

- **Categories:** first group, large group, days of waiting, block list, going back, security part, shared data, video calls.
- **Builds:** A company with one kind of laptop, where a small group is enough. One with thirty kinds, where the first group must have some of each. A hospital that sets 45 days for all and 0 for security repairs, if the program allows it.
- **Signature step:** `six-and-not-a-hundred-and-twenty`
- **Question:** An update has a fault that hits 12% of all PCs. The first group has 50 PCs, and the rest wait for 14 days. How many PCs break if IT blocks the update on the second day? A: 6. B: 120. C: none. Answer: A.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- No PC of the large group gets an update that is younger than the set number of days.
- A blocked update reaches nobody any more, also when its days are over.
- With 0 days the twin gives the result of step 1.

## Open questions

- Can security repairs be let through without waiting? The list of rules has switches for the kinds of update, but it was not seen that the days can be set for each kind. This decides whether step 5 is a flaw of the product or only of a careless setting.
- What exactly is the difference between the fast and the slow ring at Dell? The figure of 14 days is ours.
- How does a PC get back to the old driver in step 3? The guide names a driver restore. For firmware it may not be possible.
