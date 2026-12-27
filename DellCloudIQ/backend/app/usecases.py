"""Worked use cases: what teams actually use CloudIQ / Dell AIOps for.

Each use case is a narrative plus a set of capabilities whose category/option
ids must resolve against catalog.py (enforced in tests/test_catalog.py).
Written for a technically skilled reader new to AIOps. Unlike the hardware
twins, the "config" is not a bill of materials but the set of platform
capabilities the scenario leans on — the point being that CloudIQ is enabled,
not assembled.
"""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="prevent-capacity-shortfall",
        title="Predict and prevent a capacity shortfall",
        summary=L(
            standard=(
                "Capacity forecasting warns, months ahead, that a storage pool "
                "will fill — and reclaimable-capacity analysis buys back space "
                "before anyone has to place an emergency purchase order."
            ),
            novice=(
                "A storage system that fills up completely stops accepting new "
                "data. CloudIQ warns months in advance that a pool of drives is "
                "heading that way. It also finds space that is taken up but not "
                "being used and can be freed, so the problem is often solved before "
                "anyone has to rush out an emergency order for more drives."
            ),
            expert=(
                "Capacity forecasting flags a pool's fill date months out; "
                "reclaimable-capacity analysis recovers space before an emergency "
                "purchase order."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "The situation: a storage team runs a fleet of Dell arrays for "
                    "dozens of application teams who provision freely and clean up "
                    "rarely. Capacity emergencies are a recurring fire drill — a "
                    "pool hits 100%, writes fail, and someone spends a weekend "
                    "migrating volumes while procurement scrambles for drives that "
                    "have a lead time. The team is tired of being surprised by a "
                    "number they should have seen coming."
                ),
                novice=(
                    "The situation: one team looks after the storage systems that "
                    "dozens of other teams keep their applications' data on. Those "
                    "teams ask for space freely and seldom give any back. Every so "
                    "often a pool of drives reaches 100% full. Applications can no "
                    "longer save anything, someone spends a weekend moving data "
                    "elsewhere, and the people who buy equipment discover that new "
                    "drives take time to arrive. How full a pool is has always been a "
                    "number anyone could have watched, and the team is tired of being "
                    "caught out by it."
                ),
                expert=(
                    "The situation: a storage team serves dozens of application teams "
                    "that provision freely and rarely clean up. Pools hit 100%, writes "
                    "fail, volumes get migrated over a weekend and drives are on lead "
                    "time."
                ),
            ),
            L(
                standard=(
                    "How CloudIQ changes it: because every array streams capacity "
                    "telemetry to the cloud, the machine-learning forecast projects "
                    "a 'full-in' date per pool with a confidence band, and rolls "
                    "those up to a fleet view of which systems need attention this "
                    "quarter. Weeks before a pool fills, it appears on the "
                    "dashboard and drops the system's Health Score. Reclaimable-"
                    "capacity analysis runs in parallel, flagging space already "
                    "trapped in idle volumes, stale snapshots, and orphaned data — "
                    "so the first response is often 'reclaim 40 TB you already "
                    "own', not 'buy more'."
                ),
                novice=(
                    "How CloudIQ changes it: every storage system sends a steady stream "
                    "of readings about how full it is. From those, CloudIQ works out "
                    "for each pool the date it will be full, with a range showing how "
                    "sure it is, and gathers the results into one view of which systems "
                    "need attention this quarter. Weeks before a pool fills, it shows "
                    "up on the screen and that system's health score drops. At the same "
                    "time CloudIQ looks for space that is taken but idle: volumes "
                    "nobody uses, old point-in-time copies, and leftover data that "
                    "belongs to nothing. So the first answer is often to free 40 TB you "
                    "already own, not to buy more."
                ),
                expert=(
                    "How CloudIQ changes it: the ML forecast gives a per-pool 'full-in' "
                    "date with a confidence band, rolled up per quarter; the pool "
                    "surfaces weeks ahead and drops the Health Score. "
                    "Reclaimable-capacity analysis flags idle volumes, stale snapshots "
                    "and orphans, so the first response is often 'reclaim 40 TB'."
                ),
            ),
            L(
                standard=(
                    "The workflow: the forecast opens a ServiceNow ticket "
                    "automatically through the ITSM integration, so the work lands "
                    "in the operations queue with weeks of runway. A scheduled "
                    "capacity report gives the manager the quarter's expansion "
                    "plan on one page. The emergency becomes a planned, boring, "
                    "budgeted event — which is the entire goal."
                ),
                novice=(
                    "The workflow: when the forecast raises its warning, CloudIQ opens "
                    "a ticket in ServiceNow, the system the team already uses to track "
                    "its work. The job arrives in their normal queue with weeks to "
                    "spare. A report produced on a schedule gives the manager the "
                    "quarter's plan for adding storage on a single page. Running out of "
                    "space stops being an emergency and becomes something planned, "
                    "budgeted and dull, which is exactly what the team wanted."
                ),
                expert=(
                    "The workflow: the forecast opens a ServiceNow ticket through the "
                    "ITSM integration with weeks of runway; a scheduled capacity report "
                    "carries the quarter's expansion plan. The emergency becomes a "
                    "budgeted event."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="monitored-systems",
                option_id="mon-storage",
                qty=1,
                rationale=(
                    "The forecast needs the storage arrays connected and "
                    "reporting capacity telemetry."
                ),
            ),
            UseCaseItem(
                category_id="connectivity",
                option_id="conn-scg",
                qty=1,
                rationale=(
                    "One Secure Connect Gateway carries the whole fleet's "
                    "telemetry out over a single outbound TLS connection."
                ),
            ),
            UseCaseItem(
                category_id="capacity",
                option_id="cap-forecast",
                qty=1,
                rationale=(
                    "The 'full-in' projection is the early warning the whole "
                    "scenario turns on."
                ),
            ),
            UseCaseItem(
                category_id="capacity",
                option_id="cap-reclaimable",
                qty=1,
                rationale=(
                    "Reclaiming trapped space is cheaper than buying, and often "
                    "resolves the forecast outright."
                ),
            ),
            UseCaseItem(
                category_id="health",
                option_id="health-score",
                qty=1,
                rationale=(
                    "The dropping Health Score is what makes an approaching "
                    "shortfall impossible to miss on the fleet view."
                ),
            ),
            UseCaseItem(
                category_id="integrations",
                option_id="int-itsm",
                qty=1,
                rationale=(
                    "Auto-opening a ServiceNow ticket puts the work in the "
                    "system of record with weeks of runway."
                ),
            ),
            UseCaseItem(
                category_id="access-licensing",
                option_id="access-reports",
                qty=1,
                rationale=(
                    "A scheduled capacity report turns continuous monitoring "
                    "into the quarter's expansion plan."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Warning lead time", value="Weeks to months ahead"),
            Stat(label="First response", value="Reclaim before buy"),
            Stat(label="Capacity emergency", value="Planned event, not a fire drill"),
            Stat(label="Extra cost", value="None (included with ProSupport)"),
        ],
    ),
    UseCase(
        id="find-noisy-neighbor",
        title="Find and fix a performance anomaly",
        summary=L(
            standard=(
                "Performance anomaly detection spots latency drifting off its "
                "learned baseline, impact analysis names the noisy-neighbor "
                "workload causing it, and the AIOps Assistant recommends the fix — "
                "before the help desk fills up."
            ),
            novice=(
                "CloudIQ learns how quickly a storage system normally answers and "
                "notices when it starts answering more slowly than usual. It then "
                "works out which job is hogging the system and slowing the others, "
                "and its assistant suggests what to do. All of this happens before "
                "users start calling the help desk."
            ),
            expert=(
                "Anomaly detection catches latency leaving its learned baseline, "
                "impact analysis names the noisy neighbour, and the Assistant "
                "recommends the fix."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "The situation: an application team reports that their database "
                    "'feels slow' in the afternoons, but the array's dashboards "
                    "look fine at a glance and no static threshold has tripped. "
                    "The storage team is stuck doing what static monitoring forces: "
                    "eyeballing graphs after the fact, trying to correlate a "
                    "complaint with a spike, usually inconclusively."
                ),
                novice=(
                    "The situation: a team says their database feels slow in the "
                    "afternoons. The storage system's own screens look normal at first "
                    "sight, and none of its alarms has gone off, because each alarm "
                    "only sounds when a reading passes a fixed limit. All the storage "
                    "team can do is study the charts afterwards and try to match the "
                    "complaint to a bump in a line. Usually they cannot be sure of "
                    "anything."
                ),
                expert=(
                    "The situation: a database 'feels slow' in the afternoons, the "
                    "dashboards look fine and no static threshold has tripped. The "
                    "storage team is left correlating graphs after the fact, "
                    "inconclusively."
                ),
            ),
            L(
                standard=(
                    "How CloudIQ changes it: the anomaly detector learned this "
                    "system's normal rhythm across the day and week, so it flags "
                    "the afternoon latency as a statistically real deviation rather "
                    "than waiting for a fixed alarm that was set too high to ever "
                    "fire. Performance impact analysis then does the hard part — "
                    "separating the workload causing the impact (a batch analytics "
                    "job that moved to afternoons and is now the 'noisy neighbor' "
                    "consuming shared resources) from the databases suffering it. "
                    "'The array is slow' becomes 'this job is the cause'."
                ),
                novice=(
                    "How CloudIQ changes it: CloudIQ has learned how this system "
                    "normally behaves at each hour of the day and each day of the week. "
                    "It can therefore say that the afternoon slowness is a real change "
                    "and not chance, without waiting for an alarm whose limit was set "
                    "too high ever to go off. Then comes the harder part. It separates "
                    "the job causing the slowdown from the jobs suffering from it. Here "
                    "the cause is a batch analytics job, a large piece of "
                    "number-crunching that was moved to the afternoon and now takes "
                    "more than its share of the system. The databases are the victims. "
                    "A vague complaint that the storage is slow becomes a statement "
                    "that this job is the cause."
                ),
                expert=(
                    "How CloudIQ changes it: the learned day-and-week baseline marks "
                    "the afternoon latency as a significant deviation where a fixed "
                    "alarm never fired. Impact analysis separates the cause (a batch "
                    "analytics job moved to afternoons) from the databases it impacts."
                ),
            ),
            L(
                standard=(
                    "The workflow: an engineer asks the AIOps Assistant why the "
                    "score dropped, and — with Infrastructure Context Awareness — "
                    "it answers using this system's actual analytics, naming the "
                    "contending workload and recommending a remediation (reschedule "
                    "the batch job or cap its QoS). A mobile notification had "
                    "already flagged it, so the fix happens before the afternoon's "
                    "complaints turn into a help-desk queue."
                ),
                novice=(
                    "The workflow: an engineer types a question to the assistant, "
                    "asking why the score dropped. Because the assistant can see this "
                    "system's own readings, its answer is about this system. It names "
                    "the job that is competing with the databases and suggests a fix: "
                    "run the batch job at a different time, or put a limit on how much "
                    "of the storage it may use. A notification on the engineer's phone "
                    "had already raised the problem, so it is fixed before the "
                    "afternoon's complaints pile up at the help desk."
                ),
                expert=(
                    "The workflow: asked why the score dropped, the Assistant (with "
                    "Infrastructure Context Awareness) names the contending workload "
                    "and recommends rescheduling the batch job or capping its QoS. A "
                    "mobile notification had already flagged it."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="monitored-systems",
                option_id="mon-storage",
                qty=1,
                rationale=(
                    "Per-volume performance telemetry from the array is the "
                    "raw material for anomaly and impact analysis."
                ),
            ),
            UseCaseItem(
                category_id="connectivity",
                option_id="conn-supportassist",
                qty=1,
                rationale=(
                    "Embedded SupportAssist on the array streams the "
                    "performance counters with no separate collector."
                ),
            ),
            UseCaseItem(
                category_id="performance",
                option_id="perf-anomaly",
                qty=1,
                rationale=(
                    "Learned baselines catch the slow afternoon drift a static "
                    "threshold never would."
                ),
            ),
            UseCaseItem(
                category_id="performance",
                option_id="perf-impact",
                qty=1,
                rationale=(
                    "Naming the noisy neighbor is what makes the anomaly "
                    "actionable instead of merely visible."
                ),
            ),
            UseCaseItem(
                category_id="assistant",
                option_id="assist-context",
                qty=1,
                rationale=(
                    "Context-aware answers turn the finding into a specific "
                    "recommended fix for this system."
                ),
            ),
            UseCaseItem(
                category_id="integrations",
                option_id="int-notify",
                qty=1,
                rationale=(
                    "A mobile alert gets the on-call engineer on it before the "
                    "complaints arrive."
                ),
            ),
            UseCaseItem(
                category_id="access-licensing",
                option_id="access-apps",
                qty=1,
                rationale=(
                    "Engineers investigate from the browser and mobile app, "
                    "wherever they are."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Detection", value="Learned baseline, not fixed alarm"),
            Stat(label="Root cause", value="Noisy neighbor named"),
            Stat(label="Time to answer", value="Assistant, not a support case"),
            Stat(label="Resolution", value="Up to 10× faster (Dell claim)"),
        ],
    ),
    UseCase(
        id="cybersecurity-posture",
        title="Watch cybersecurity posture across the fleet",
        summary=L(
            standard=(
                "Continuous evaluation against a security baseline catches a "
                "configuration drift and a ransomware risk indicator, the "
                "Assistant explains the exposure, and an ITSM ticket drives the "
                "fix — infrastructure security without a manual audit."
            ),
            novice=(
                "CloudIQ keeps checking every system's safety settings against a "
                "list of how they should be. In this example it catches a setting "
                "that was changed and never put back, along with a sign that could "
                "mean a ransomware attack. The assistant explains the danger in "
                "plain words and a ticket is opened to get it fixed. Nobody has to "
                "go round checking each system by hand."
            ),
            expert=(
                "Continuous baseline evaluation catches a configuration drift and a "
                "ransomware risk indicator; the Assistant explains the exposure and "
                "an ITSM ticket drives the fix."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "The situation: a security team is responsible for the "
                    "hardening posture of a large Dell estate, but their only tool "
                    "is a periodic manual audit — a spreadsheet exercise that is "
                    "stale the day it is finished. Between audits, a well-meaning "
                    "change (someone disables an encryption setting to "
                    "troubleshoot, and forgets to re-enable it) can sit unnoticed "
                    "for months."
                ),
                novice=(
                    "The situation: a security team has to make sure a large number of "
                    "Dell systems are all set up safely. Their only method is to go "
                    "through them by hand every so often and record the results in a "
                    "spreadsheet, which is out of date the day it is finished. Between "
                    "those checks, a harmless-looking change can go unseen for months. "
                    "Someone might switch off encryption while tracking down a fault, "
                    "for instance, and forget to switch it back on."
                ),
                expert=(
                    "The situation: hardening posture for a large Dell estate rests on "
                    "a periodic manual audit, stale on completion. Between audits a "
                    "change such as encryption disabled for troubleshooting can sit for "
                    "months."
                ),
            ),
            L(
                standard=(
                    "How CloudIQ changes it: the cybersecurity engine continuously "
                    "evaluates each system against a security baseline — "
                    "encryption, secure protocols, hardening settings — and raises "
                    "an alert the moment a system drifts out of compliance, not at "
                    "the next audit. Dell puts the scale of the win plainly: "
                    "automating these checks across roughly a thousand systems is "
                    "about a three-minute affair versus days by hand. Alongside the "
                    "static checks, behavioral risk indicators consistent with "
                    "ransomware are surfaced as high-priority findings, using the "
                    "same telemetry the platform already collects — including from "
                    "the data-protection systems that are a ransomware target."
                ),
                novice=(
                    "How CloudIQ changes it: CloudIQ checks each system against a list "
                    "of safe settings all the time: whether data is encrypted, whether "
                    "only secure kinds of connection are allowed, and other protective "
                    "settings. It raises an alert as soon as a system stops matching "
                    "the list, without waiting for the next manual check. Dell gives a "
                    "figure for the saving: checking about a thousand systems this way "
                    "takes roughly three minutes, against days by hand. Besides "
                    "checking settings, CloudIQ watches how systems behave for patterns "
                    "that fit a ransomware attack and reports them as top-priority "
                    "findings. It needs no new data for this. It uses the readings it "
                    "already collects, including those from the backup systems that "
                    "such attacks go after."
                ),
                expert=(
                    "How CloudIQ changes it: continuous evaluation against the baseline "
                    "(encryption, secure protocols, hardening) alerts at the moment of "
                    "drift. Dell's figure is about three minutes for roughly a thousand "
                    "systems versus days by hand. Behavioural indicators consistent "
                    "with ransomware surface from the same telemetry, data-protection "
                    "systems included."
                ),
            ),
            L(
                standard=(
                    "The workflow: the drift finding opens a ServiceNow incident "
                    "automatically, and an analyst asks the AIOps Assistant to "
                    "explain the exposure and the remediation in plain language "
                    "before assigning it. The manual audit becomes a continuous, "
                    "automated control — and the months-long window in which a "
                    "misconfiguration goes unnoticed closes to minutes."
                ),
                novice=(
                    "The workflow: when CloudIQ finds the changed setting, it opens an "
                    "incident in ServiceNow, the team's ticketing system, without "
                    "anyone asking. Before handing the job to someone, an analyst asks "
                    "the assistant to explain in plain words what is at risk and how to "
                    "put it right. The check that used to be done by hand now and then "
                    "runs all the time on its own. A wrong setting that could have gone "
                    "unnoticed for months is now caught within minutes."
                ),
                expert=(
                    "The workflow: the drift finding opens a ServiceNow incident; an "
                    "analyst has the Assistant explain exposure and remediation before "
                    "assignment. The audit becomes a continuous control and the "
                    "unnoticed window closes from months to minutes."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="monitored-systems",
                option_id="mon-storage",
                qty=1,
                rationale=(
                    "Storage configuration is the primary surface the security "
                    "baseline is evaluated against."
                ),
            ),
            UseCaseItem(
                category_id="monitored-systems",
                option_id="mon-dataprot",
                qty=1,
                rationale=(
                    "Data-protection systems are both a ransomware target and "
                    "a source of protection-status signal."
                ),
            ),
            UseCaseItem(
                category_id="connectivity",
                option_id="conn-scg",
                qty=1,
                rationale=(
                    "Fleet-wide security monitoring needs the whole estate "
                    "connected through the gateway."
                ),
            ),
            UseCaseItem(
                category_id="cybersecurity",
                option_id="cyber-misconfig",
                qty=1,
                rationale=(
                    "Continuous baseline evaluation is what replaces the "
                    "periodic manual audit."
                ),
            ),
            UseCaseItem(
                category_id="cybersecurity",
                option_id="cyber-ransomware",
                qty=1,
                rationale=(
                    "Behavioral risk indicators add a threat-detection line "
                    "inside the infrastructure layer."
                ),
            ),
            UseCaseItem(
                category_id="assistant",
                option_id="assist-genai",
                qty=1,
                rationale=(
                    "Plain-language explanation of the exposure and fix speeds "
                    "triage before assignment."
                ),
            ),
            UseCaseItem(
                category_id="integrations",
                option_id="int-itsm",
                qty=1,
                rationale=(
                    "Auto-created ServiceNow incidents route the fix into the "
                    "security operations workflow."
                ),
            ),
            UseCaseItem(
                category_id="access-licensing",
                option_id="access-included",
                qty=1,
                rationale=(
                    "The whole capability is already paid for under the "
                    "existing ProSupport agreement."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Audit model", value="Continuous, not periodic"),
            Stat(label="Drift window", value="Months → minutes"),
            Stat(label="1,000-system check", value="~3 minutes (Dell claim)"),
            Stat(label="Threat coverage", value="Misconfig + ransomware indicators"),
        ],
    ),
]
