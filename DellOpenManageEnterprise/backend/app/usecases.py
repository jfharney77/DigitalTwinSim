"""Use-case build sheets for the OpenManage Enterprise twin — backend data.
Every ``category_id``/``option_id`` must resolve against catalog.py (enforced
in tests/test_catalog.py). The deployments are representative, not named
customers, and their sizes and timings are illustrative."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="quarterly-cycle",
        title="A quarterly firmware cycle for a few hundred servers",
        summary=(
            "A small infrastructure team that has been updating servers "
            "one iDRAC at a time, and never quite knows which ones are "
            "behind."
        ),
        narrative=[
            L(
                standard=(
                    "The team runs about three hundred PowerEdge servers in "
                    "role-based clusters. Firmware is updated when someone "
                    "remembers, on whichever servers that person happens to "
                    "look after. Nobody can answer, without a day's work, how "
                    "many servers run a BIOS older than a given security fix. "
                    "The cost is not the updating. It is not knowing."
                ),
                novice=(
                    "A small team looks after about three hundred Dell "
                    "servers, arranged in clusters by the job they do. "
                    "Firmware, the software built into a server's parts, gets "
                    "updated when someone remembers, on whichever servers that "
                    "person looks after. Suppose a security fix comes out for "
                    "the BIOS, the firmware that starts a server. Nobody can "
                    "say how many servers still run an older BIOS without a "
                    "day of checking. The updating is not the expensive part. "
                    "Not knowing is."
                ),
                expert=(
                    "About 300 PowerEdge servers in role-based clusters, "
                    "updated ad hoc per owner. No one can count the servers "
                    "below a given BIOS fix without a day's work. The cost is "
                    "not knowing."
                ),
            ),
            L(
                standard=(
                    "With OpenManage Enterprise the servers are discovered "
                    "once and grouped by role. Each quarter the team builds a "
                    "repository of the versions it has tested, points a "
                    "baseline at it, and reads one compliance report. Updates "
                    "are staged during the day, which costs nothing, and "
                    "applied at reboots taken in the monthly window, one "
                    "member of each cluster at a time. This is the trace on "
                    "this twin's first page, repeated across more groups."
                ),
                novice=(
                    "With OpenManage Enterprise the servers are found once and "
                    "sorted into groups by job. Every three months the team "
                    "gathers the versions it has tested into its own "
                    "collection, points a baseline at it, and reads a single "
                    "report of which servers differ. The updates are delivered "
                    "during the working day, which disturbs nothing, because "
                    "they do not take effect until a restart. The restarts "
                    "happen in the monthly maintenance window, one server of "
                    "each cluster at a time, so the cluster keeps working. "
                    "This is the trace on this twin's first page, repeated "
                    "over more groups."
                ),
                expert=(
                    "Discover once, group by role. Each quarter: rebuild the "
                    "tested repository, point a baseline at it, read one "
                    "compliance report. Stage in working hours; reboot in the "
                    "monthly window, one cluster member at a time. The "
                    "first-page trace, across more groups."
                ),
            ),
            L(
                standard=(
                    "What does not change is the downtime per server: every "
                    "drifted host still restarts once. The gain is that the "
                    "restart is planned, that servers already at the baseline "
                    "are left alone, and that the cycle ends with a fresh "
                    "inventory showing zero servers out of baseline, which "
                    "can be handed to an auditor."
                ),
                novice=(
                    "One thing stays the same. Every server that was behind "
                    "still has to restart once. What improves is everything "
                    "around the restart. It is planned. Servers that already "
                    "match the baseline are not touched. And the cycle "
                    "finishes with a fresh inventory that shows no server out "
                    "of line, which is a record the team can hand to an "
                    "auditor."
                ),
                expert=(
                    "Downtime per drifted host is unchanged: one restart. The "
                    "gain is a planned restart, compliant servers left alone, "
                    "and a post-window inventory showing zero out of baseline "
                    "as audit evidence."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="console", option_id="ome-appliance", qty=1,
                rationale="One appliance is documented for far more devices than this estate holds.",
            ),
            UseCaseItem(
                category_id="discovery", option_id="discovery-job", qty=1,
                rationale="A recurring job over the management subnets finds new servers without a ticket.",
            ),
            UseCaseItem(
                category_id="discovery", option_id="inventory-job", qty=1,
                rationale="Scheduled, and run again by hand after each window: the report is only as fresh as this.",
            ),
            UseCaseItem(
                category_id="groups", option_id="static-group", qty=12,
                rationale="One group per cluster, so a baseline and a rolling reboot both follow the cluster boundary.",
            ),
            UseCaseItem(
                category_id="catalogs", option_id="catalog-network", qty=1,
                rationale="The target versions change once a quarter, when the team rebuilds the repository.",
            ),
            UseCaseItem(
                category_id="baselines", option_id="firmware-baseline", qty=2,
                rationale="One per server generation in the estate.",
            ),
            UseCaseItem(
                category_id="compliance", option_id="check-compliance", qty=1,
                rationale="Run before staging and again after the post-window inventory.",
            ),
            UseCaseItem(
                category_id="updates", option_id="stage-next-reboot", qty=1,
                rationale="Delivery happens in working hours; the restart happens in the window.",
            ),
        ],
        outcomes=[
            Stat(label="Unplanned reboots", value="0 by design: nothing restarts until the window"),
            Stat(label="Servers touched", value="Only those the report lists as behind"),
            Stat(label="Downtime", value="One restart per drifted server, unchanged; illustrative 15 to 30 minutes each"),
            Stat(label="Evidence at the end", value="A compliance report computed on a post-window inventory"),
        ],
    ),
    UseCase(
        id="urgent-fix",
        title="An urgent security fix, without a fleet-wide surprise",
        summary=(
            "A BIOS update that has to go out this week, on servers that "
            "cannot all restart tonight."
        ),
        narrative=[
            L(
                standard=(
                    "A vulnerability is announced and the fix is a BIOS "
                    "update. The pressure is to push it everywhere at once. "
                    "The risk in doing so is exactly the one Dell's own "
                    "knowledge base records: in January 2026 an online "
                    "catalog carried a component that restarted servers "
                    "although it was marked as needing no reboot, and an "
                    "earlier console release applied components a filter was "
                    "supposed to exclude. Both were fixed. Both were found "
                    "by people who updated first."
                ),
                novice=(
                    "A security hole is announced, and the fix is a new BIOS, "
                    "the firmware that starts a server. Everyone wants it on "
                    "every server at once. Dell's own knowledge base records "
                    "why that is risky. In January 2026 one of Dell's online "
                    "lists of updates carried a component that restarted "
                    "servers although it was marked as needing no restart. An "
                    "earlier version of the console installed components that "
                    "a filter was supposed to leave out. Both problems were "
                    "fixed. Both were discovered by the people who updated "
                    "first."
                ),
                expert=(
                    "A BIOS fix for an announced vulnerability, and pressure "
                    "to push it everywhere. The recorded risks: a January 2026 "
                    "online catalog component that rebooted servers despite "
                    "being marked no-reboot, and a console release that "
                    "ignored a filter. Both fixed, both found by early "
                    "updaters."
                ),
            ),
            L(
                standard=(
                    "The team adds the fixed BIOS to its repository, "
                    "re-checks compliance against the existing baseline, and "
                    "sees every server that needs it. A small canary group "
                    "is updated first with an immediate reboot, inside a "
                    "short window, and an inventory confirms the new version "
                    "and that nothing else moved. Only then is the update "
                    "staged on the remaining groups and applied at rolling "
                    "reboots over the following nights."
                ),
                novice=(
                    "The team adds the fixed BIOS to its own collection of "
                    "updates and runs the check again against the baseline it "
                    "already has. The report lists every server that needs the "
                    "fix. A small group of servers that nobody will miss for "
                    "an hour, called a canary group, goes first, with an "
                    "immediate restart inside a short window. A fresh "
                    "inventory then confirms two things: the new version is "
                    "there, and nothing else changed. Only after that is the "
                    "update delivered to the other groups and installed at "
                    "restarts spread over the following nights."
                ),
                expert=(
                    "Add the BIOS to the repository, re-check the existing "
                    "baseline. Canary group first, immediate reboot in a short "
                    "window, then inventory to confirm the version and that "
                    "nothing else moved. Then stage the rest and roll the "
                    "reboots over following nights."
                ),
            ),
            L(
                standard=(
                    "The canary costs a day. It buys a chance to see the "
                    "update misbehave before the fleet is touched. That chance "
                    "is good for a fault every server shows at once and poor "
                    "for one that hits a few servers or takes weeks to show, "
                    "and the inventory confirms versions, not behaviour. The "
                    "console makes the pattern cheap, because the same "
                    "baseline and the same report serve the canary and the "
                    "fleet."
                ),
                novice=(
                    "Going through a canary group first costs about a day. In "
                    "return the team gets a chance to see the update go wrong "
                    "before the rest of the fleet is touched. The chance is "
                    "good when every server would show the problem straight "
                    "away. It is poor when only a few servers have the problem, "
                    "or when it takes weeks to appear. The inventory only "
                    "checks which versions are installed, not whether a server "
                    "still works. The console makes this cheap to do, because "
                    "the canary and the fleet use the same baseline and the "
                    "same report."
                ),
                expert=(
                    "A day's cost. It catches only what the canary holds and "
                    "shows within the soak; inventory verifies versions, not "
                    "behaviour. One baseline and one report serve both."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="catalogs", option_id="catalog-network", qty=1,
                rationale="One version added deliberately; nothing else in the target moves with it.",
            ),
            UseCaseItem(
                category_id="baselines", option_id="firmware-baseline", qty=1,
                rationale="The existing baseline, re-checked against the rebuilt catalog.",
            ),
            UseCaseItem(
                category_id="groups", option_id="static-group", qty=1,
                rationale="A canary group of servers whose loss for an hour hurts nobody.",
            ),
            UseCaseItem(
                category_id="updates", option_id="reboot-immediately", qty=1,
                rationale="For the canary only, inside its own short window.",
            ),
            UseCaseItem(
                category_id="discovery", option_id="inventory-job", qty=2,
                rationale="Once after the canary and once after the fleet: verify, do not assume.",
            ),
            UseCaseItem(
                category_id="compliance", option_id="reboot-required", qty=1,
                rationale="Read per component before choosing which servers can be done without a window.",
            ),
            UseCaseItem(
                category_id="updates", option_id="stage-next-reboot", qty=1,
                rationale="For everything after the canary.",
            ),
        ],
        outcomes=[
            Stat(label="First servers updated", value="A canary group, verified by inventory before the rest"),
            Stat(label="Fleet exposure to a bad package", value="Limited to the canary for faults the canary shows"),
            Stat(label="Extra time", value="About a day, illustrative"),
            Stat(label="Known issues this guards against", value="Dell KB 000412381 and KB 000270340, both since fixed"),
        ],
    ),
    UseCase(
        id="settings-and-firmware",
        title="Firmware and settings held to one standard on an isolated site",
        summary=(
            "A site with no route to dell.com, where servers must match "
            "an approved build in both firmware and BIOS settings."
        ),
        narrative=[
            L(
                standard=(
                    "The site is isolated from the internet by policy. "
                    "Servers are expected to match an approved build: "
                    "specific firmware versions and specific settings, such "
                    "as boot mode and which ports are enabled. Today the "
                    "build is a document, and conformance is checked by "
                    "hand before each audit."
                ),
                novice=(
                    "This site is kept off the internet as a matter of policy. "
                    "Every server is supposed to match an approved build. That "
                    "means particular firmware versions and particular "
                    "settings, such as how the server starts up and which of "
                    "its sockets are switched on. At present the approved "
                    "build is a written document, and people check servers "
                    "against it by hand before each audit."
                ),
                expert=(
                    "An internet-isolated site with an approved build: "
                    "firmware versions plus settings such as boot mode and "
                    "enabled ports. Today the build is a document, checked by "
                    "hand before audits."
                ),
            ),
            L(
                standard=(
                    "The firmware half is a custom repository. It is built "
                    "with Dell Repository Manager on a connected machine, "
                    "carried across, placed on an internal share and added "
                    "to the console as a Network Path catalog. The settings "
                    "half is a compliance template captured from a reference "
                    "server that has been set up correctly. Two baselines "
                    "result, one for firmware and one for configuration, "
                    "aimed at the same groups."
                ),
                novice=(
                    "The firmware half is the team's own collection of "
                    "updates. It is put together with Dell Repository Manager "
                    "on a machine that does have an internet connection, "
                    "carried across to the site, placed on a file server "
                    "inside it and added to the console as a catalog. The "
                    "settings half is a compliance template, a list of the "
                    "right settings copied from one server that has been set "
                    "up correctly. That gives two baselines, one for firmware "
                    "and one for settings, and both are aimed at the same "
                    "groups of servers."
                ),
                expert=(
                    "Firmware: a Repository Manager repository built on a "
                    "connected machine, carried in, added as a Network Path "
                    "catalog. Settings: a compliance template captured from a "
                    "reference server. Two baselines on the same groups."
                ),
            ),
            L(
                standard=(
                    "Both kinds of remediation can be staged to the next "
                    "reboot, so one maintenance window closes both kinds of "
                    "drift. Configuration compliance needs licences on the "
                    "servers, which firmware baselines on the pages this "
                    "twin used do not appear to. The trace on the first page "
                    "covers the firmware half only."
                ),
                novice=(
                    "Both kinds of fix can be held until the server's next "
                    "restart. One maintenance window then puts right both the "
                    "firmware and the settings. The settings check needs a "
                    "licence on each server. From the pages this twin used, "
                    "firmware baselines do not seem to. The trace on the first "
                    "page shows the firmware half only."
                ),
                expert=(
                    "Both remediations stage to the next reboot: one window "
                    "closes both drifts. Configuration compliance is licensed "
                    "per server; firmware baselines do not appear to be, on "
                    "the pages used. The trace covers firmware only."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="console", option_id="ome-appliance", qty=1,
                rationale="Runs entirely inside the site; it needs the management network, not the internet.",
            ),
            UseCaseItem(
                category_id="catalogs", option_id="catalog-network", qty=1,
                rationale="The only catalog source available without a route to Dell.",
            ),
            UseCaseItem(
                category_id="baselines", option_id="firmware-baseline", qty=1,
                rationale="The approved firmware build, as a declaration instead of a document.",
            ),
            UseCaseItem(
                category_id="config-compliance", option_id="compliance-template", qty=1,
                rationale="The approved settings, captured from a reference server.",
            ),
            UseCaseItem(
                category_id="config-compliance", option_id="config-remediation", qty=1,
                rationale="Staged to the next reboot so it shares the firmware window.",
            ),
            UseCaseItem(
                category_id="licensing-plugins", option_id="advanced-licence", qty=1,
                rationale="Configuration and drift detection are licensed features, per Dell's support article.",
            ),
            UseCaseItem(
                category_id="updates", option_id="stage-next-reboot", qty=1,
                rationale="One reboot per server applies firmware and settings together.",
            ),
            UseCaseItem(
                category_id="groups", option_id="query-group", qty=1,
                rationale="New servers of the approved model fall under both baselines without an edit.",
            ),
        ],
        outcomes=[
            Stat(label="Catalog source", value="Internal share; no connection to Dell"),
            Stat(label="Baselines per group", value="2: firmware and configuration"),
            Stat(label="Windows per cycle", value="1 for both kinds of drift"),
            Stat(label="Audit evidence", value="Two compliance reports on current inventory"),
        ],
    ),
]
