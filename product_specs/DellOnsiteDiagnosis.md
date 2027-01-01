# Dell Onsite Diagnosis: sends someone who looks before anybody knows what is broken, and so comes without the part

- **Twin:** [`DellOnsiteDiagnosis/`](../DellOnsiteDiagnosis/README.md) · **Family:** lifecycle · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** The spec for [`DellProSupportInfrastructure`](DellProSupportInfrastructure.md) is about the time spent talking, and that for [`DellTechDirect`](DellTechDirect.md) about ordering a part on one's own word. Here nobody on the spot has to say anything, and that has its own price.

## The idea

If a server fails, one normally rings up. A voice asks one to pull a cable, read out a light, swap two memory modules. After an hour or two it is clear what is broken, and the technician who comes next has the part in the bag. That works if there is somebody who can do it. In a branch with a shop assistant and a server under the stairs there isn't. For such places Dell sells this. One rings up, says that it doesn't work, and somebody comes and looks. The two hours are saved. But they weren't for nothing, for it was in them that the part was found. The one who comes now finds it on the spot, orders it, and comes again. So one swaps an hour of one's own time for a second visit. Whether that is a good bargain depends only on who would have held the telephone.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Troubleshooting, diagnosis and the change of parts are done on the spot, together with Dell's people on the telephone. Meant for those without staff or time, and for places far off | read from Dell, summarised ([data sheet](https://www.dell.com/content/dam/digitalassets/active/en/unauth/data-sheets/services/onsite_diagnosis_data_sheet.pdf)), in a copy from 2026-11-12 |
| If a part is needed, the technician orders it and a second visit follows, under the ordinary repair contract | read from Dell, summarised ([service description](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-prosupport-global-onsite-diagnostic-service-EN.pdf)), in a copy from 2026-11-20 |
| It is an addition to a ProSupport contract. Without a contract for repairs on the spot, parts aren't free | read in the same description |
| One chooses four hours on the same business day, or the next business day | read in the same description |
| Dell may refuse if somebody calls more often than such parts usually fail | read in the same description |
| Storage is covered up to 100 miles from a service location | read in the same description |
| What it costs | not known |
| Ten faults a year. Three of them need no part. By telephone it takes two hours of one's own time each, or four with somebody who doesn't know the machine | illustrative |

**Added up:** Ten faults by telephone are 20 hours of an expert's time or 40 of a shop assistant's. With the service it is a quarter of an hour each, two and a half in all. In exchange, seven faults out of ten now take two visits.

## The picture

No address of a picture was seen. Use a drawing with two doors and a van. Do not copy anything.

## The map

Two shops stand side by side, each with a server under the stairs. **In the left one a person kneels before the server with a telephone at their ear, and over them hangs a clock that runs.** Then a van comes with a small parcel. **In the right one nobody kneels. The van comes at once, and there is no parcel in it.** **It drives off and comes a second time, and now the parcel is there.** Below both shops runs a line for the day, on which the times of talking, driving and waiting are drawn in three colours. Beside the right shop hangs a small list of calls with a mark near the top. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `look`. **Ledger:** ten faults in a year: one visit or none was enough, two visits, not put right. The total is 10 on every step.

| Step | What happens | At most one / two / not put right | Hours of one's own people |
|---|---|---|---|
| 1 | Head office, with an expert on the telephone | 9 / 1 / 0 | 20 |
| 2 | Head office with Onsite Diagnosis | 3 / 7 / 0 | 2.5 |
| 3 | A branch, with a shop assistant on the telephone | 2 / 6 / 2 | 40 |
| 4 | The branch with Onsite Diagnosis | 3 / 7 / 0 | 2.5 |
| 5 | The branch calls for every trifle, and Dell refuses four times | 3 / 3 / 4 | 2.5 |

Step 4 makes the claim: everything is put right, and nobody had to kneel. Step 2 is the same service with the same figures, and there it is a step back, for the server is down longer. The figures don't say which it is. The place does.

## Components, builds and tour

- **Categories:** call, talking, first visit, part, second visit, repair contract, own staff, limit on calls, distance.
- **Builds:** A data centre with its own technicians. Forty shops with one server each. A place without a network, where nobody outside can look in.
- **Signature step:** `nobody-has-to-kneel`
- **Question:** With Onsite Diagnosis a power supply has failed. Why does the technician often come twice? A: the first visit was too short. B: on the first one it wasn't yet known which part was needed. C: the contract demands two visits. Answer: B.

## Tests that only this twin has

- The three figures add to 10 on every step.
- With the service, every fault that needs a part takes two visits in the model.
- One's own hours with the service don't depend on who is on the spot.
- Without a repair contract, the second visit isn't free.

## Open questions

- Does the technician bring common parts along on suspicion? If so, a good many of the seven become one visit, and the title is too hard.
- How is it when the server reports its fault by itself? Then the part is known before anyone rings, and the service is worth less.
- What does it cost a year for each server? Without that it can't be said when the two and a half hours are worth it.
