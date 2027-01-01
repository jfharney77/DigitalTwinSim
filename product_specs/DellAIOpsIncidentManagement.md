# Dell AIOps Incident Management: folds 1,700 messages into 3 tickets, and with a careless rule folds two troubles into one

- **Twin:** [`DellAIOpsIncidentManagement/`](../DellAIOpsIncidentManagement/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellCloudIQ` follows one batch of telemetry until it is an insight. `DellSecureConnectGateway` sends a fault to Dell. Here everything is already known, a thousand times over, and the work is to say it fewer times.

## The idea

When something important breaks, everything that depends on it complains, and goes on complaining. A person on duty sees 1,700 messages and one trouble. This service, which Dell bought under the name Moogsoft, folds them twice. First, messages that say the same thing about the same part become one alert with a counter. Then alerts that look alike and come close together become one incident. In its makers' example three are left. The folding follows rules that somebody writes, about what counts as alike and how close is close. A rule that is too strict splits one trouble into several tickets. One that is too loose is worse. It puts two troubles into one, and when the first is mended the ticket is closed.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| About 1,700 events from three sources became 29 alerts and then 3 incidents | read in the product's documentation, summarised ([deduplicate events](https://docs.moogsoft.com/moogsoft-cloud/en/deduplicate-events-to-reduce-noise--.html)). It is a demonstration and not a customer |
| Two events are the same when source, class and check match completely | read from the same page |
| Alerts are put together when every chosen field is alike enough. In the example the region needs 75%, so "us-east2" goes with "us-east-2", and the service needs 100% | read in the documentation, summarised ([correlation example](https://docs.moogsoft.com/moogsoft-cloud/en/alert-correlation-example.html)) |
| The time in which alerts can join is 65 minutes in that example, called the default. One that comes later opens a new incident | read from the same page |
| An alert in the second half of that time makes it longer, up to 24 hours | read in the documentation, summarised ([time window](https://docs.moogsoft.com/en/correlation-time-window.html)) |
| The name is "Dell APEX AIOps Incident Management" on Dell's page of terms, brought up to date in October 2026 | read from Dell, summarised ([terms](https://www.dell.com/en-us/lp/legal/apex-ai-ops-incident-management)). Dell's shop page for AIOps does not name it |
| Dell bought Moogsoft in 2023 | from memory. The documentation still stands under the old name |
| What happens in steps 4 and 5 | illustrative, worked out from the rules above |

**Added up:** 1,700 to 29 is 98% less, and 29 to 3 another 90%.

## The picture

This is a service in a browser, and its pictures are screens. No address of one was seen. Take the list of incidents and the list of alerts from the documentation and pair the counters, the time of the first event and the button that opens an incident. Show it live (skill, step 8). Do not copy it.

## The map

A funnel lying on its side. On the left the sources, with **messages as small dots**. After the first gate **29 alerts, each with a counter**. After the second **3 tickets**, and one person. Over the second gate hangs **the rule**, with two sliders: how alike, and how long. A dot can be followed to its ticket. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `fold`. **Ledger:** of the messages of one night: things the person on duty has to open, messages folded away inside them. The total is 1,700 on every step.

| Step | What happens | To open / folded away |
|---|---|---|
| 1 | Nothing is folded | 1,700 / 0 |
| 2 | The same message about the same part counts once | 29 / 1,671 |
| 3 | Alerts that are alike and close in time are put together. Three troubles, three tickets | 3 / 1,697 |
| 4 | A stricter rule. One team writes the region without its hyphen, and its alerts get a ticket of their own | 4 / 1,696 |
| 5 | A looser rule. Two troubles in one region share a ticket. The first is mended, the ticket is closed, and the second goes on unseen | 2 / 1,698 |

Step 3 makes the claim. Step 5 is the cost, and the ledger alone hides it: two looks better than three. So the page shows the number of real troubles beside it, which is three in every row.

## Components, builds and tour

- **Categories:** sources, events and alerts, the key for sameness, fields and likeness, the time window, alerts kept out, who gets the ticket, similar incidents from earlier, measuring whether the rules are good.
- **Builds:** A university with six monitoring tools and one person at night. A hospital that would rather open ten tickets too many than miss one, and sets its rule strictly.
- **Signature step:** `fewer-is-not-better`
- **Question:** After a change of the rule there are 2 tickets a night and not 3. Is that good? A: yes. B: no. C: only if there were two troubles. Answer: C.

## Tests that only this twin has

- The two figures add to 1,700 on every step.
- No message disappears. Every one can be found in exactly one alert.
- A looser rule never makes more tickets, and a stricter one never makes fewer.
- The number of real troubles is part of the scenario, and the rule cannot read it.

## Open questions

- Whether Dell still sells it to new customers, and under which name. The page of terms is current and the shop page is silent. Without an answer this spec should wait.
- Whether an alert can be in two incidents. The pages read do not say, and the ledger assumes that it cannot.
- What the three incidents of the example were. If the video tells, the trace should use them.
