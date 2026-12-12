"""Use-case build sheets for the Secure Connect Gateway twin: backend data.
Every ``category_id``/``option_id`` must resolve against catalog.py
(enforced in tests/test_catalog.py). The three organisations are
representative, not named customers, and the counts and timings in the
outcomes are illustrative unless labelled as Dell's statement."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="bank-no-inbound-rule",
        title="A bank whose firewall has no inbound rule for any vendor",
        summary=(
            "The security team's position is that nothing outside may "
            "open a connection in. The bank still wants faults reported "
            "and fixed without a phone call, and a say over every remote "
            "session."
        ),
        narrative=[
            L(
                standard=(
                    "The bank runs servers, block storage and backup "
                    "appliances from Dell, all under support contracts. Its "
                    "change board will approve an outbound rule to named "
                    "hosts and will not approve an inbound one. That is this "
                    "twin's map exactly: one gateway, one outbound rule on "
                    "ports 443 and 8443, and no entry in the inbound table. "
                    "The request to the board is short because the rule is."
                ),
                novice=(
                    "The bank runs servers, storage systems and backup systems from "
                    "Dell, and all of them are covered by support contracts. A "
                    "firewall is the barrier between the bank's network and the "
                    "internet, and every change to it has to be agreed by a "
                    "committee called the change board. The board will agree to a "
                    "rule that lets a connection go out to named servers. It will "
                    "not agree to a rule that lets a connection come in. That is "
                    "exactly what this twin's map shows: one gateway, one rule for "
                    "outgoing connections on ports 443 and 8443, and nothing at all "
                    "in the list of incoming rules. The request to the board is "
                    "short, because the rule is short."
                ),
                expert=(
                    "Servers, block storage and backup appliances under contract. "
                    "The change board approves outbound rules to named hosts and no "
                    "inbound ones. That is the map: one gateway, one outbound rule "
                    "on 443 and 8443, an empty inbound table."
                ),
            ),
            L(
                standard=(
                    "Remote sessions are where the bank spends its caution. "
                    "Policy Manager is deployed with ask for approval on "
                    "production systems, and its audit log streams to the "
                    "bank's syslog collector, so the security operations "
                    "team sees each request, each decision and each session "
                    "as it happens. The cost is the trace's longest stage: a "
                    "Dell engineer waits for a named person. The bank "
                    "shortens it by having the on-call rota, not one "
                    "administrator, receive the email."
                ),
                novice=(
                    "The bank is most careful about remote sessions, in which a "
                    "Dell engineer works on a system from a distance. It installs "
                    "Policy Manager and sets the rule for its live business systems "
                    "to ask for approval. Policy Manager's record of events is sent "
                    "on, as it is written, to the bank's own log collector. So the "
                    "bank's security team sees every request, every decision and "
                    "every session as it happens. The price is the longest stage in "
                    "the trace: a Dell engineer waits for a particular person to "
                    "answer. The bank shortens the wait by sending the email to "
                    "whoever is on call, not to one administrator."
                ),
                expert=(
                    "Policy Manager with ask for approval on production, audit log "
                    "streamed to the bank's syslog collector so the SOC sees each "
                    "request, decision and session live. The cost is the trace's "
                    "longest stage; the on-call rota, not one administrator, "
                    "receives the email."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="edition", option_id="virtual-edition", qty=2,
                        rationale="Mixed estate, and remote support with Policy Manager needs this edition or the container one."),
            UseCaseItem(category_id="path", option_id="via-gateway", qty=1,
                        rationale="One exit through the firewall for every Dell system, and one log of what left."),
            UseCaseItem(category_id="outbound", option_id="https-443", qty=1,
                        rationale="Connect-home traffic and the session tunnel, to named Dell hosts."),
            UseCaseItem(category_id="outbound", option_id="mqtt-8443", qty=1,
                        rationale="The standing subscription; without it Dell cannot ask for a session at all."),
            UseCaseItem(category_id="outbound", option_id="proxy-no-inspection", qty=1,
                        rationale="The bank inspects outbound TLS by default, so Dell's hosts need an exemption."),
            UseCaseItem(category_id="policy", option_id="ask-for-approval", qty=1,
                        rationale="A person at the bank decides each session on production."),
            UseCaseItem(category_id="audit", option_id="policy-manager-audit", qty=1,
                        rationale="Kept for the auditors and streamed to the security operations team."),
            UseCaseItem(category_id="availability", option_id="multiple-gateways", qty=1,
                        rationale="Two gateways, so maintenance on one does not stop fault reporting."),
        ],
        outcomes=[
            Stat(label="Inbound firewall rules for Dell support", value="0"),
            Stat(label="Outbound rule", value="Gateway to Dell's named hosts on 443 and 8443"),
            Stat(label="Remote sessions without the bank's approval", value="0, with Policy Manager set to ask"),
            Stat(label="What it costs", value="A wait for a person on every session (18 minutes in the trace, illustrative)"),
        ],
    ),
    UseCase(
        id="regional-hospital-lights-out",
        title="A regional hospital with two administrators and no night shift",
        summary=(
            "A small team that cannot watch hardware overnight. They want "
            "the drive ordered before they arrive in the morning, and "
            "they do not want to be woken to approve a routine session."
        ),
        narrative=[
            L(
                standard=(
                    "The first half of the trace is the reason the hospital "
                    "connects at all. A drive fails at two in the morning; "
                    "the alert, the collection, the case and the dispatch "
                    "happen with nobody awake. By the time the day shift "
                    "reads its email there is a case number and a courier "
                    "tracking number."
                ),
                novice=(
                    "The first half of the trace is the reason the hospital "
                    "connects to Dell at all. A drive fails at two in the morning. "
                    "The alert is sent, information about the system is collected, "
                    "a support case is opened and a replacement part is sent out, "
                    "all while nobody at the hospital is awake. When the day staff "
                    "read their email, they find a case number and a tracking "
                    "number from the courier."
                ),
                expert=(
                    "The first half of the trace is why the hospital connects: a "
                    "drive fails at two in the morning and alert, collection, case "
                    "and dispatch happen unattended. The day shift finds a case "
                    "number and a courier tracking number."
                ),
            ),
            L(
                standard=(
                    "For the second half the hospital makes the opposite "
                    "choice to the bank's, and it is a defensible one. "
                    "Policy Manager is deployed with always allow on the "
                    "storage arrays, because a Dell engineer waiting until "
                    "morning for approval is a worse risk to the hospital "
                    "than a session nobody pre-approved. The decision was "
                    "still the hospital's, taken once in the rule rather "
                    "than each time, and every session is in the audit log. "
                    "The patient-records database server is on a stricter "
                    "rule."
                ),
                novice=(
                    "For the second half of the trace, the hospital makes the "
                    "opposite choice from the bank, and it can be defended. It "
                    "installs Policy Manager and sets the rule for its storage "
                    "systems to always allow. For the hospital, a Dell engineer "
                    "waiting until morning for someone to approve a session is a "
                    "bigger risk than a session that nobody approved beforehand. "
                    "The decision still belonged to the hospital. It was made once, "
                    "when the rule was written, and not each time a session was "
                    "requested. Every session is still in the record. The server "
                    "that holds the database of patient records has a stricter "
                    "rule."
                ),
                expert=(
                    "The opposite choice to the bank's: always allow on the storage "
                    "arrays, because an engineer waiting until morning is the worse "
                    "risk. The decision is still the hospital's, taken once in the "
                    "rule, and every session is audited. The patient-records "
                    "database server has a stricter rule."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="edition", option_id="virtual-edition", qty=1,
                        rationale="Runs on the hospital's existing hypervisor cluster."),
            UseCaseItem(category_id="path", option_id="via-gateway", qty=1,
                        rationale="Servers, storage and backup behind one connection."),
            UseCaseItem(category_id="devices", option_id="storage-and-hci", qty=6,
                        rationale="The systems where Dell can do most remotely."),
            UseCaseItem(category_id="devices", option_id="poweredge-idrac", qty=40,
                        rationale="Alerts and collections through each server's iDRAC."),
            UseCaseItem(category_id="automation", option_id="auto-case", qty=1,
                        rationale="A case opens overnight with no one on shift."),
            UseCaseItem(category_id="automation", option_id="auto-dispatch", qty=1,
                        rationale="The part is in transit by morning."),
            UseCaseItem(category_id="policy", option_id="always-allow", qty=1,
                        rationale="On storage: no night-time wait. The rule is the decision."),
            UseCaseItem(category_id="policy", option_id="ask-for-approval", qty=1,
                        rationale="On the records database server: a person decides."),
            UseCaseItem(category_id="audit", option_id="gateway-audit", qty=1,
                        rationale="Read each morning: what was sent, who connected."),
        ],
        outcomes=[
            Stat(label="People needed between fault and dispatch", value="0"),
            Stat(label="Approval wait on storage", value="0 minutes, by rule"),
            Stat(label="Inbound firewall rules for Dell support", value="0"),
            Stat(label="What it gives up", value="A per-session decision on the systems set to always allow"),
        ],
    ),
    UseCase(
        id="server-estate-choosing-a-path",
        title="A server-only estate deciding between the gateway and the plugin",
        summary=(
            "Three hundred PowerEdge servers already managed from "
            "OpenManage Enterprise. The question is which of Dell's "
            "connection paths to use, and what the choice costs."
        ),
        narrative=[
            L(
                standard=(
                    "Dell's own advice is direct: for a compute-centric "
                    "estate use the Services plugin inside OpenManage "
                    "Enterprise, and for a mix of products use the gateway. "
                    "Either gives alerting, automatic case creation, "
                    "automatic dispatch and collection for servers under "
                    "contract, and either is a single outbound connection. "
                    "This team already runs the console, so the plugin means "
                    "no new appliance."
                ),
                novice=(
                    "Dell's own advice is plain. A customer that has mostly servers "
                    "should use the Services plugin, an add-on inside the "
                    "OpenManage Enterprise management console. A customer with a "
                    "mixture of products should use the gateway. For servers "
                    "covered by a support contract, either choice sends alerts, "
                    "opens support cases automatically, sends replacement parts "
                    "automatically and collects system information. Either choice "
                    "is a single connection going out to Dell. This team already "
                    "runs the console, so choosing the plugin would mean it has no "
                    "new system to install."
                ),
                expert=(
                    "Dell's advice: the Services plugin in OpenManage Enterprise "
                    "for compute-centric estates, the gateway for mixed ones. "
                    "Either gives alerting, automatic cases, dispatch and "
                    "collection over a single outbound connection. The team already "
                    "runs the console, so the plugin means no new appliance."
                ),
            ),
            L(
                standard=(
                    "What tips it the other way is the half of this twin's "
                    "trace the plugin does not have. Dell's FAQ lists the "
                    "plugin's capabilities as alerting, dispatch and "
                    "collection. Remote support sessions governed by Policy "
                    "Manager belong to the Virtual and Container gateways. "
                    "The team expects to add storage next year and wants one "
                    "audit trail for all of it, so it deploys the gateway "
                    "now and disables the Dell Connectivity Client on its "
                    "newer servers, as Dell recommends for a customer that "
                    "wants a single connection."
                ),
                novice=(
                    "What decides it the other way is the half of this twin's trace "
                    "that the plugin does not have. Dell's list of questions and "
                    "answers gives the plugin's abilities as alerts, sending parts "
                    "and collecting information. Remote support sessions that are "
                    "controlled by Policy Manager belong only to the Virtual and "
                    "Container editions of the gateway. The team expects to add "
                    "storage systems next year, and it wants one record covering "
                    "everything. So it installs the gateway now. On its newer "
                    "servers it turns off the Dell Connectivity Client, the "
                    "built-in software that can contact Dell directly. That is what "
                    "Dell recommends for a customer that wants a single connection."
                ),
                expert=(
                    "The plugin lacks the session half of the trace: its FAQ "
                    "capabilities are alerting, dispatch and collection, and Policy "
                    "Manager-governed sessions belong to the Virtual and Container "
                    "gateways. Expecting storage next year and wanting one audit "
                    "trail, the team deploys the gateway and disables the Dell "
                    "Connectivity Client, as Dell recommends."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="edition", option_id="virtual-edition", qty=1,
                        rationale="Chosen over the plugin for remote support and for the storage arriving next year."),
            UseCaseItem(category_id="path", option_id="via-gateway", qty=1,
                        rationale="One connection; the direct iDRAC client is disabled."),
            UseCaseItem(category_id="path", option_id="ome-services-plugin", qty=1,
                        rationale="The alternative considered: right for a server-only estate that needs no remote sessions."),
            UseCaseItem(category_id="devices", option_id="poweredge-idrac", qty=300,
                        rationale="Remote support enabled per server in the gateway's interface."),
            UseCaseItem(category_id="identity", option_id="credential-vault", qty=1,
                        rationale="Three hundred iDRAC credentials come from the existing vault, not from a spreadsheet."),
            UseCaseItem(category_id="automation", option_id="predictive", qty=1,
                        rationale="ProSupport Plus on the database tier: drive cases before the drive fails."),
            UseCaseItem(category_id="policy", option_id="ask-for-approval", qty=1,
                        rationale="Sessions on servers are rare enough that asking costs little."),
            UseCaseItem(category_id="availability", option_id="readiness-and-test", qty=1,
                        rationale="The firewall request is written from Dell's template and checked with its test tool."),
        ],
        outcomes=[
            Stat(label="Outbound paths to Dell", value="1"),
            Stat(label="Servers reporting through it", value="300"),
            Stat(label="Where the time went", value="Agreeing the firewall change (Dell: days to potentially months)"),
        ],
    ),
    UseCase(
        id="who-can-approve",
        title="A customer deciding who is on the approval list",
        summary=(
            "The policy says ask a person. The open question is which people, "
            "and during which hours, because an engineer's request can arrive "
            "on a Friday evening."
        ),
        narrative=[
            L(
                standard=(
                    "The trace puts the request in working hours and the "
                    "approver answers in 18 minutes. Spread requests evenly "
                    "over the week and count only the hours when an approver "
                    "is working, and the picture changes. With approvers on "
                    "weekday office hours the mean wait is about 14 hours and "
                    "one request in ten waits more than 45 hours. Adding early "
                    "mornings, evenings and weekend days brings the mean to "
                    "about 3 hours, and a 24-hour rota to 18 minutes. A second "
                    "approver in the same office hours, halving the reply "
                    "time, takes about 15 minutes off the 14 hours. Every "
                    "figure here is an estimate built on the twin's "
                    "illustrative 18 minutes."
                ),
                novice=(
                    "In the story, the request comes during the working day and "
                    "the person who can say yes answers in eighteen minutes. "
                    "Now suppose a request can arrive at any time of the week, "
                    "and can only be answered while that person is at work. If "
                    "they work ordinary office hours, the average wait is about "
                    "14 hours, and one request in ten waits more than 45 hours. "
                    "If somebody also covers early mornings, evenings and part "
                    "of the weekend, the average is about 3 hours. If somebody "
                    "is on duty all day and all night, it is 18 minutes. Adding "
                    "a second person who works the same office hours, so that "
                    "answers come twice as fast, saves only about 15 minutes "
                    "out of the 14 hours. These are estimates, worked out from "
                    "the made-up 18 minutes used in this story."
                ),
                expert=(
                    "Uniform arrivals, exponential reply, clock runs only in "
                    "coverage (all estimates). Office hours: mean about 14 h, "
                    "p90 about 45 h. Extended: about 3 h. Rota: 18 min. Halving "
                    "the reply in office hours saves about 15 min."
                ),
            ),
            L(
                standard=(
                    "Waiting has a second price. A Policy Manager policy has a "
                    "pending timeout, and Dell's guide says an unanswered "
                    "request is then denied and logged; no default was found. "
                    "Set it to a day with office-hours approvers and about 23 "
                    "in 100 requests would be refused. Set it to an hour and "
                    "about 70 in 100 would be. If Dell's engineers in fact ask "
                    "mostly during the customer's working day, office hours "
                    "look far better, a mean of about an hour, so the customer "
                    "should check when its requests really come. The hours are "
                    "the customer's own arrangement among its people; nothing "
                    "found in the guide sets rotas in Policy Manager."
                ),
                novice=(
                    "Waiting can also mean losing the request. Policy Manager "
                    "lets a rule set a time limit, and Dell's guide says a "
                    "request nobody answers in time is refused and written "
                    "down. We found no standard length for the limit. With a "
                    "limit of one day and only office-hours approvers, about 23 "
                    "requests in 100 would be refused. With a limit of one hour, "
                    "about 70 in 100. If requests mostly arrive during the "
                    "company's own working day, the picture is much better, an "
                    "average wait of about an hour, so it is worth finding out "
                    "when they really come. Who works when is something the "
                    "company arranges itself; it is not a setting we found in "
                    "the software."
                ),
                expert=(
                    "Pending timeout auto-denies (Dell; no default found). "
                    "Office hours: about 23% refused at 24 h, 70% at 1 h. With "
                    "business-hours arrivals the office mean is about 1 h. "
                    "Rotas are organisational, not a documented setting."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="edition", option_id="virtual-edition", qty=1,
                        rationale="Policy Manager governs sessions on the Virtual and Container editions only."),
            UseCaseItem(category_id="policy", option_id="ask-for-approval", qty=1,
                        rationale="Keeps the decision with a person, so the hours that person keeps become the wait."),
            UseCaseItem(category_id="audit", option_id="policy-manager-audit", qty=1,
                        rationale="Read it to see when requests really arrive and how long each waited."),
        ],
        outcomes=[
            Stat(label="Mean wait, weekday office hours", value="About 14 hours (estimate)"),
            Stat(label="Mean wait, 24-hour rota", value="18 minutes (estimate)"),
            Stat(label="Inbound firewall rules for Dell support", value="0"),
            Stat(label="What it costs", value="People on duty outside office hours, or a long wait"),
        ],
    ),
]
