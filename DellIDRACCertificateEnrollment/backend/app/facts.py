"""What the certificate enrollment twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Measured for Dell in February 2020: seconds of work for one server, and for the setup.
BY_HAND_SECONDS = 108
ENABLE_SECONDS = 75
SETUP_SECONDS = 887
#: The story: a thousand servers, certificates of 47 days, asked for anew when 14 are left. Illustrative, except the 47.
SERVERS = 1000
LIFE_DAYS = 47
OLD_LIFE_DAYS = 398
ASK_LEFT_DAYS = 14
CLOSED_DAYS = 20
NOTICED_DAYS = 3
#: Servers drawn as one cell.
PER_CELL = 5

_READ = "2027-01-01"
_TEST = ("Principled Technologies, iDRAC9 SSL renewal, February 2020, a test paid for by Dell", "https://principledtechnologies.com/dell/iDRAC9-SSL-renewal-0220.pdf")
_ENROLL = ("Dell, PowerEdge iDRAC Automatic Certificate Enrollment", "https://www.dell.com/en-us/infohub/articles/dell-poweredge-idrac-automatic-certificate-enrollment")
_METHODS = ("Dell, methods to manage web server certificates on iDRAC", "https://www.dell.com/en-us/infohub/articles/methods-to-manage-web-server-certificates-on-idrac")
_BALLOT = ("CA/Browser Forum, ballot SC081v3", "https://cabforum.org/2025/04/11/ballot-sc081v3-introduce-schedule-of-reducing-validity-and-data-reuse-periods/")
_EXPIRED = ("Sectigo, what happens when an SSL certificate has expired", "https://sectigo.com/blog/ssl-certificate-expired")

FACTS = [
    from_dell("The iDRAC, the small computer in a Dell server through which it is managed, can \"enroll and monitor\" its own certificate. It speaks SCEP, a language for asking an issuing office, for example Microsoft's NDES.", *_ENROLL, _READ),
    from_dell("\"On expiry new certificate will be requested automatically.\" How many days before the end it asks isn't on the page.", *_METHODS, _READ),
    from_dell("The iDRAC shows a status: None, Enrolling, Enrolled or Error. One cause of an error is that the service of the issuing office can't be reached.", *_METHODS, _READ),
    from_dell("When a new certificate goes in, the iDRAC's web server restarts, and \"all existing web sessions are logged out\". The function needs the iDRAC Datacenter license.", *_METHODS, _READ),
    from_other("By hand it took 1 minute and 48 seconds and 11 steps for one server.", *_TEST, _READ),
    from_other("Preparing the automatic way took 14 minutes and 47 seconds once, and 1 minute and 15 seconds on each server. After that \"0 steps and 0 time\". It came with iDRAC9 version 4.00.00.00.", *_TEST, _READ),
    from_other("On the public web the longest life of a certificate goes down from 398 days to 47, in steps from March 2026 to March 2029. An issuing office inside a company may still choose longer.", *_BALLOT, _READ),
    from_other("Whoever opens a page with an expired certificate sees \"Your connection is not private\".", *_EXPIRED, _READ),
    worked_out("1,000 times 1 minute and 48 seconds are 30 hours for one round. With 47 days there are eight rounds a year, or 240 hours. Switching the function on for 1,000 servers takes about 21 hours, once."),
    worked_out("A certificate is renewed 33 days after the last time, when 14 of its 47 days are left. If the office is closed for 20 days, 20 of every 33 servers should have renewed, which is 606 of 1,000. For 6 of every 33 the 14 days "
               "are over as well, which is 182. That leaves 424 that are overdue and still valid."),
    illustrative("1,000 servers, 47 days inside a company, a new certificate when 14 days are left, dates spread evenly, an office closed for 20 days and in the other case for 3, and the two customers. That the servers ask again by "
                 "themselves when the office is back is an assumption of the story."),
]

#: What was built differently from product_specs/DellIDRACCertificateEnrollment.md, and why.
CHANGES = [
    "The signature step is the one with the closed office and not the one before it. Its name fits there in both senses, and it is the answer to the spec's own question.",
    "When an iDRAC asks for a new certificate is still open. Dell's pages speak of a certificate that is about to expire, and of its expiry. The 14 days are an assumption and can be changed in the menu.",
    "An iDRAC shows the status Error if the office's service has a problem. Whether it also sends an alarm was not found, so the twin has a person who looks.",
    "Found on Dell's page and added: each renewal restarts the iDRAC's web server and logs everybody out of it.",
    "A last step was added in which somebody notices the closed office after three days.",
    "The spec says that strict programs refuse an expired certificate. No page read today says it about the iDRAC, so the twin speaks only of the warning in a browser.",
    "A newer way of asking, ACME, is on Dell's page as well. It is among the options.",
]
