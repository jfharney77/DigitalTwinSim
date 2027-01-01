# PowerSwitch OS10 cluster certificate: ran out on a day in July, and a pair of switches stayed a pair until one of them was restarted

- **Twin:** `DellOS10ClusterCertificate` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellPowerSwitchS5448F` restarts one switch of a pair and nothing stops. Here the same restart parts them. The spec for `DellIDRACCertificateEnrollment` renews papers in time. The spec for `DellOS10TrialLicense` complains when its time is up, and this one says nothing.

## The idea

Two switches work as one, and the servers below see only one. So that no stranger can join them, each shows the other a paper when they meet. The paper was the same in every switch of that time, and it had an end date: the 27th of July 2021. On the 28th nothing happened. The two had shown each other their papers long ago, and nobody looks at a paper twice. So they went on as a pair, for a week, for a month, with papers that were no longer good. No line in the log, no lamp, no mail. Then somebody restarts one of them, for an update that is supposed to make it safer. It comes up, goes over to its partner, shows its paper, and the partner looks at the date. From this moment there are two switches that both believe that they are the one. The traffic gets lost here and there, and everybody looks at the update. It is innocent. The pair had been living on its old acquaintance for months, and every restart, every loose cable between the two would have done the same.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "This default certificate expires on July 27, 2021." It serves to join a VLT pair and a SmartFabric cluster | quoted in part from Dell ([article 000184027](https://dell.com/support/kbdoc/en-in/000184027/dell-networking-os10-certificate-expiration-and-solution)) |
| Affected were all OS10 models with releases from 10.4.1.4 to 10.4.3.6P5 and from 10.5.0.0 to 10.5.0.7P3, and a few models with older ones | read in the same article, summarised |
| After that date, traffic can suffer when a switch restarts, when a link goes down and up, or when settings change. There is no message in the log, no alert and nothing on the screen | read in the same article |
| A script puts a new certificate on each switch. It takes 3 to 5 minutes and disturbs nothing. The new one counts only after the two have met again, by a restart or by taking the link between them down and up | read in the same article |
| The trouble can come back if a switch is replaced by one with an old release, or is started from an old copy of the system | read in the same article |
| Newer releases bring a newer certificate, for example 10.4.3.7 and 10.5.0.9 | read in the same article |
| That two switches with good contact don't look at the paper again | inferred from the list of what sets it off |
| Twenty pairs, and when they are restarted | illustrative |

**Added up:** 20 pairs are 40 switches. At 5 minutes each the script takes at most 200 minutes, a little over three hours, and nobody notices. What needs a night is the second half, in which 20 pairs have to meet anew.

## The picture

No address of a picture was seen. Use a drawing of dancers in pairs in a hall with a door. Do not copy anything.

## The map

A dance hall with twenty pairs, all dancing. **Each dancer has a card in the breast pocket, and on every card stands the same date.** On the wall hangs a calendar that is a month further on. **The pairs hold each other by both hands and look at each other, and nobody looks at a card.** At the side is a door to the terrace. **One dancer has been outside for a moment, comes back and holds out a hand, and the partner looks at the card first and shakes their head.** Now two are dancing alone, each as if the other were there, and bump into people. On a table by the entrance lies a stack of new cards. In the cloakroom stands a dancer who was called in to replace somebody, and their card is an old one. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `nobody-looks-at-the-card-twice`. **Ledger:** 20 pairs of switches: together with good papers, together with papers that have run out, no longer together. The total is 20 on every step.

| Step | What happens | Good / run out / apart | Messages in the log |
|---|---|---|---|
| 1 | In June 2021 everything is in order | 20 / 0 / 0 | 0 |
| 2 | On the 28th of July nothing happens | 0 / 20 / 0 | 0 |
| 3 | By October three pairs have had a restart | 0 / 17 / 3 | 0 |
| 4 | One night all get new papers and meet again | 20 / 0 / 0 | 0 |
| 5 | A year later a switch is replaced from the store room | 19 / 0 / 1 | 0 |

Step 2 makes the claim: all twenty are living on borrowed time, and it can't be seen anywhere. The column on the right is the real fault. A paper has to run out, or it is worth nothing, and the two could have said a word when it did. The cost of step 4 is a night of work for something that is running. Few people like to ask for that, and the argument against it is always the same: but it works.

## Components, builds and tour

- **Categories:** hall, pair, card, calendar, terrace door, lone dancers, new cards, dancer from the cloakroom.
- **Builds:** An old release left alone. New papers in July. New papers after the first accident. A spare with an old release.
- **Signature step:** `together-with-nothing-to-show`
- **Question:** In August 2021 a pair of switches falls apart after an ordinary restart. What is the cause? A: the update was faulty. B: their certificate had run out, and it was looked at again only now. C: the restart took too long. Answer: B.

## Tests that only this twin has

- The three figures add to 20 on every step.
- The end date alone never parts a pair.
- A pair with papers that have run out never survives a new meeting.
- A new certificate counts only after the two have met again.

## Open questions

- Until when is the newer certificate good? The article doesn't say, and the same day may come a second time. That would make the twin worth more than a look back.
- Does today's OS10 say something when a certificate is about to run out? Nothing was read on it.
- What exactly is lost when the two are apart? The article speaks of trouble with reaching things, and the page should show one clear case.
- Is it right to build a twin about a date in 2021? The idea doesn't grow old, but the page must say at once that the releases named are old.
