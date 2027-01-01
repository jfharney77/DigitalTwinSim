# DellIDRACCertificateEnrollment

A twin of iDRAC Automatic Certificate Enrollment. Its one idea: **A thousand servers that renew their own certificates before they run out: nobody types one by hand any more, and if the office that issues them closes, nothing stops for two weeks, until the certificates run out one after the other.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellIDRACCertificateEnrollment.md`](../product_specs/DellIDRACCertificateEnrollment.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellIDRACCertificateEnrollment        # backend :8400, frontend :5573
```

Trace endpoint: `GET /api/papers` (8 steps, the last 6 of them the act, `papers`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nobody-renews-anything` (`#tour/nobody-renews-anything`); the beat before it, `by-themselves`, carries the question.

## The act

The 1,000 certificates, in servers. The rows add to the last column on every step.

| Step | Label | Good | Overdue, still valid | Run out | All servers |
|---|---|---|---|---|---|
| 2 | Once a year, by hand | 1,000 | 0 | 0 | 1,000 |
| 3 | Every 47 days, and one round is forgotten | 0 | 0 | 1,000 | 1,000 |
| 4 | The servers do it themselves | 1,000 | 0 | 0 | 1,000 |
| 5 | The office has been closed for 20 days | 394 | 424 | 182 | 1,000 |
| 6 | It is open again, and all ask at once | 1,000 | 0 | 0 | 1,000 |
| 7 | Somebody looks at the office | 909 | 91 | 0 | 1,000 |

Under the map the reader sets "The office is closed for" (7 choices) and "A certificate lasts" (4 choices) and "A server asks when" (3 choices). The page looks up one of 84 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The iDRAC, the small computer in a Dell server through which it is managed, can "enroll and monitor" its own certificate. It speaks SCEP, a language for asking an issuing office, for example Microsoft's NDES. [Dell, PowerEdge iDRAC Automatic Certificate Enrollment](https://www.dell.com/en-us/infohub/articles/dell-poweredge-idrac-automatic-certificate-enrollment), read 2027-01-01.
- "On expiry new certificate will be requested automatically." How many days before the end it asks isn't on the page. [Dell, methods to manage web server certificates on iDRAC](https://www.dell.com/en-us/infohub/articles/methods-to-manage-web-server-certificates-on-idrac), read 2027-01-01.
- The iDRAC shows a status: None, Enrolling, Enrolled or Error. One cause of an error is that the service of the issuing office can't be reached. [Dell, methods to manage web server certificates on iDRAC](https://www.dell.com/en-us/infohub/articles/methods-to-manage-web-server-certificates-on-idrac), read 2027-01-01.
- When a new certificate goes in, the iDRAC's web server restarts, and "all existing web sessions are logged out". The function needs the iDRAC Datacenter license. [Dell, methods to manage web server certificates on iDRAC](https://www.dell.com/en-us/infohub/articles/methods-to-manage-web-server-certificates-on-idrac), read 2027-01-01.

**Read elsewhere**

- By hand it took 1 minute and 48 seconds and 11 steps for one server. [Principled Technologies, iDRAC9 SSL renewal, February 2020, a test paid for by Dell](https://principledtechnologies.com/dell/iDRAC9-SSL-renewal-0220.pdf), read 2027-01-01.
- Preparing the automatic way took 14 minutes and 47 seconds once, and 1 minute and 15 seconds on each server. After that "0 steps and 0 time". It came with iDRAC9 version 4.00.00.00. [Principled Technologies, iDRAC9 SSL renewal, February 2020, a test paid for by Dell](https://principledtechnologies.com/dell/iDRAC9-SSL-renewal-0220.pdf), read 2027-01-01.
- On the public web the longest life of a certificate goes down from 398 days to 47, in steps from March 2026 to March 2029. An issuing office inside a company may still choose longer. [CA/Browser Forum, ballot SC081v3](https://cabforum.org/2025/04/11/ballot-sc081v3-introduce-schedule-of-reducing-validity-and-data-reuse-periods/), read 2027-01-01.
- Whoever opens a page with an expired certificate sees "Your connection is not private". [Sectigo, what happens when an SSL certificate has expired](https://sectigo.com/blog/ssl-certificate-expired), read 2027-01-01.

**Worked out from those**

- 1,000 times 1 minute and 48 seconds are 30 hours for one round. With 47 days there are eight rounds a year, or 240 hours. Switching the function on for 1,000 servers takes about 21 hours, once.
- A certificate is renewed 33 days after the last time, when 14 of its 47 days are left. If the office is closed for 20 days, 20 of every 33 servers should have renewed, which is 606 of 1,000. For 6 of every 33 the 14 days are over as well, which is 182. That leaves 424 that are overdue and still valid.

**Chosen for this example**

- 1,000 servers, 47 days inside a company, a new certificate when 14 days are left, dates spread evenly, an office closed for 20 days and in the other case for 3, and the two customers. That the servers ask again by themselves when the office is back is an assumption of the story.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The signature step is the one with the closed office and not the one before it. Its name fits there in both senses, and it is the answer to the spec's own question.
- When an iDRAC asks for a new certificate is still open. Dell's pages speak of a certificate that is about to expire, and of its expiry. The 14 days are an assumption and can be changed in the menu.
- An iDRAC shows the status Error if the office's service has a problem. Whether it also sends an alarm was not found, so the twin has a person who looks.
- Found on Dell's page and added: each renewal restarts the iDRAC's web server and logs everybody out of it.
- A last step was added in which somebody notices the closed office after three days.
- The spec says that strict programs refuse an expired certificate. No page read today says it about the iDRAC, so the twin speaks only of the warning in a browser.
- A newer way of asking, ACME, is on Dell's page as well. It is among the options.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the story is the one told
- every server is counted once
- an open office leaves none overdue
- nothing runs out before the reserve is over
- the work by hand grows with the rounds

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
