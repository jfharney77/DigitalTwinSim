# iDRAC Automatic Certificate Enrollment: renews the identity papers of a thousand servers, until the office that issues them is closed

- **Twin:** [`DellIDRACCertificateEnrollment/`](../DellIDRACCertificateEnrollment/README.md) · **Family:** management · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellIDRAC` shows how the management chip starts. The spec for `DellSecureEnterpriseKeyManager` keeps the keys of drives in one place, and there a missing office stops the data. Here only trust runs out, and it does so on a date that was known from the first day.

## The idea

Each server has a small computer inside through which it is managed, and that one shows a certificate, so that one knows whom one is talking to. A certificate has an end date. To renew one by hand takes less than two minutes. That is nothing, and it is exactly the trouble, because for a thousand servers it is a working week, and it brings no visible gain. So it is put off. And while it is put off, the certificates are getting shorter. On the public internet they lasted for years once, and from 2029 on it will be 47 days. Whoever copies that rule inside the house has the week of work eight times a year. So the servers do it themselves. Each one looks at its own date, asks the issuing office in time, and puts in the new paper. Nobody notices anything any more. That is what was wanted, and it is the new danger. For if the office stops working one day, nobody notices that either, until some weeks later the first ones run out.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| By hand it took 1 minute and 48 seconds and 11 steps for one server | read in a test that Dell paid for, summarised ([Principled Technologies, February 2020](https://principledtechnologies.com/dell/iDRAC9-SSL-renewal-0220.pdf)) |
| For 1,000 servers and three years that is 90 hours if it is done once a year | read in the same test |
| Setting up the automatic way took about 15 minutes for the surroundings and 1 minute and 15 seconds for each server. After that no work is left | read in the same test |
| It came with iDRAC9 4.0 and needs the Datacenter licence | read in the same test |
| On the public web the longest life of a certificate goes from 398 days to 47, in steps from March 2026 to March 2029. The vote is about servers that are reached through the internet | read at the [CA/Browser Forum](https://cabforum.org/2025/04/11/ballot-sc081v3-introduce-schedule-of-reducing-validity-and-data-reuse-periods/), summarised |
| A chip with a certificate that has run out goes on working, but browsers warn and strict tools refuse to talk to it | from memory |
| 1,000 servers, certificates of 47 days, asked for anew when 14 days are left. The dates are spread evenly | illustrative |

**Added up:** 1,000 times 1 minute and 48 seconds are 30 hours for one round. With 47 days there are eight rounds a year, or 240 hours. If the office is closed for 20 days, 20 of 33 parts of the servers should have renewed, which is 606. Of these, 6 parts have run out, which is 182, and 424 are short before it.

## The picture

No address of a picture was seen. Use a drawing of a row of servers, each with a passport, and a counter with a shutter. Do not copy anything.

## The map

A thousand small squares stand in a field, one for each server, and each has a colour that says how long its paper is still good. **Every now and then one of them turns from pale to full green by itself.** At the edge is an issuing office with a counter. **From the squares thin lines run to the counter, one at a time, day and night.** Beside it sits a person who used to walk from square to square with a stamp, and now reads a newspaper. **If the visitor lets down the shutter, nothing happens at first. Then the squares grow pale one after the other, and later the first turn red.** The person goes on reading. **The only thing that would tell them is a small counter of failed requests, high up on the wall.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `papers`. **Ledger:** 1,000 servers: certificate good, less than 14 days left, run out. The total is 1,000 on every step.

| Step | What happens | Good / nearly out / run out | Hours of work a year |
|---|---|---|---|
| 1 | Once a year, by hand | 1000 / 0 / 0 | 30 |
| 2 | Every 47 days by hand, and one round is forgotten | 0 / 0 / 1000 | 240 |
| 3 | The servers do it themselves | 1000 / 0 / 0 | 0 |
| 4 | The issuing office has been closed for 20 days | 394 / 424 / 182 | 0 |
| 5 | It is open again, and all ask at once | 1000 / 0 / 0 | 0 |

Step 3 makes the claim: eight rounds a year, and nobody spends a minute on them. Step 4 is the cost. The work is gone, and with it the person who would have noticed.

## Components, builds and tour

- **Categories:** management chip, certificate, end date, issuing office, asking in time, licence, setting up, alarm.
- **Builds:** By hand once a year. Automatic, with an alarm for failed requests. Automatic without one, which is step 4.
- **Signature step:** `nobody-renews-anything`
- **Question:** The servers have renewed their own certificates for two years. What should one still look at? A: nothing. B: whether the issuing office answers. C: each server once a month. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- With the office open, no certificate ever has less than 14 days left.
- If the office is closed for less than 14 days, none ever runs out.
- The hours by hand grow in step with the number of rounds.

## Open questions

- When does an iDRAC really ask for a new one? The 14 days are assumed. This figure decides how long the office may be closed.
- Does it raise an alarm if a request fails? Dell's own page about the function couldn't be opened.
- Inside a company one can still choose certificates that last a year or more. Then there is much less to gain. The 47 days are taken as a case where it hurts.
