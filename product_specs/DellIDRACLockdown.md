# iDRAC System Lockdown Mode: tells even the administrator no, so the next security update has to wait for somebody with the key

- **Twin:** [`DellIDRACLockdown/`](../DellIDRACLockdown/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellIDRAC` names the lock among many other things. The spec [`DellServerConfigurationProfile`](DellServerConfigurationProfile.md) shows what a well-meant file can do to a server at work. This one is about a switch that stops both the good and the bad change.

## The idea

Most damage to servers is not done by burglars. It is done by someone with every right to be there, at two in the morning, on the wrong machine. No password helps against that, since they have it. System Lockdown Mode is a lock for exactly this case. If it is on, settings can't be changed and firmware can't be exchanged, not even by the highest administrator. They can look at everything, and they can switch the server on and off. Whoever really wants to change something must first take off the lock, and in that second one thinks again. But a lock doesn't know what is good. It also keeps out the update that closes a hole. On the day it appears all fifty servers are safe from change and open to attack. And on the evening of the update, fifty locks have to come off and go on again, and somebody has to count them.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It blocks changes of settings and firmware, by intention or by mistake. Such a try gives an error | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-us/000135182/idrac9-how-to-enable-and-disable-lockdown-mode)), in a copy from 2026-10-26 |
| Even users with full rights can only read, unless the lock is taken off first | read from Dell, summarised ([article on iDRAC9](https://www.dell.com/en-us/infohub/articles/idrac9-system-lockdown-preventing-unintended-server-changes)), in a copy from 2026-12-09 |
| Still allowed: on and off, power limit, blinking to be found, diagnosis, exchange of parts | read in the support article |
| Older firmware can't be put back, and users can't be added or removed | read in the article on iDRAC9 |
| Some network cards keep the lock too, so that no program in Windows or Linux changes their firmware | read in the same article |
| The lock goes on and off without a restart | read in the same article |
| Dell suggests taking it off at the start of maintenance and putting it on at the end | read in the same article |
| It needs an Enterprise licence or higher | read in both articles |
| 50 servers, 32 done in one evening | illustrative |

**Added up:** 50 servers with one update in each quarter are 200 times off and 200 times on again in a year. If one lock in a hundred is forgotten, that makes two a year. Of these 200 openings each is planned. What the lock prevents is not in any list, except as an error message.

## The picture

No address of a picture was seen. Use a drawing of a cabinet with a glass door. Do not copy anything.

## The map

Fifty servers stand in a grid, each behind a small glass door. **On each door hangs a padlock, and through the glass every dial can be seen but not turned.** Below the door, outside, is one button for on and off. In front stand two figures. **One brings a wrong part and the other a right one, and both stand before the same lock.** The second one has the key, and so does the first, if they have the password. On a board at the edge hang the numbers of the doors. **Two of them are open, and nobody is standing in front of them.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `lock`. **Ledger:** 50 servers: locked and up to date, locked and out of date, not locked. The total is 50 on every step.

| Step | What happens | Up to date / out of date / not locked | What a wrong command does |
|---|---|---|---|
| 1 | All are set up and not yet locked | 0 / 0 / 50 | it is carried out |
| 2 | The lock goes on everywhere | 50 / 0 / 0 | an error |
| 3 | At night a script with full rights tries to put old firmware on all of them | 50 / 0 / 0 | an error, fifty times |
| 4 | An update appears that closes a hole | 0 / 50 / 0 | an error, and the right one gets it too |
| 5 | The evening of maintenance. 32 are done, 16 have to wait, two were forgotten | 32 / 16 / 2 | an error on 48, carried out on two |

Step 3 makes the claim. The script had the right password and nothing happened. Step 4 is the cost, and the lock behaves in the same way as before. Step 5 shows where the work has gone. It is no longer in repairing but in unlocking and counting.

## Components, builds and tour

- **Categories:** iDRAC, lock, licence, BIOS, firmware, network cards, on and off, log, maintenance evening.
- **Builds:** A hall whose servers are changed once a quarter. A laboratory where something is changed every day, and the lock is only in the way. A branch without staff.
- **Signature step:** `the-lock-does-not-ask-why`
- **Question:** An administrator with full rights wants to load a security update onto a locked server. What happens? A: it is let through, since it is an update. B: an error, until they take off the lock. C: the server restarts. Answer: B.

## Tests that only this twin has

- The three figures add to 50 on every step.
- While a server is locked, no command changes its firmware, whether older or newer.
- Switching off and on works on every step.
- Taking off a lock is always a step of its own and stands in the log.

## Open questions

- A burglar with the administrator's password can also take off the lock. How much time or notice is won? The articles speak of messages in the log, and that should be shown.
- Do Dell's own update programs take the lock off and put it on again by themselves? If so, step 5 is easier than told here.
- How does it work in iDRAC10? The pages read are about iDRAC9.
