"""Use-case build sheets for the Secure Connect Gateway twin: backend data.
Every ``category_id``/``option_id`` must resolve against catalog.py
(enforced in tests/test_catalog.py). The three organisations are
representative, not named customers, and the counts and timings in the
outcomes are illustrative unless labelled as Dell's statement."""

from __future__ import annotations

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
            (
                "The bank runs servers, block storage and backup "
                "appliances from Dell, all under support contracts. Its "
                "change board will approve an outbound rule to named "
                "hosts and will not approve an inbound one. That is this "
                "twin's map exactly: one gateway, one outbound rule on "
                "ports 443 and 8443, and no entry in the inbound table. "
                "The request to the board is short because the rule is."
            ),
            (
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
            (
                "The first half of the trace is the reason the hospital "
                "connects at all. A drive fails at two in the morning; "
                "the alert, the collection, the case and the dispatch "
                "happen with nobody awake. By the time the day shift "
                "reads its email there is a case number and a courier "
                "tracking number."
            ),
            (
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
            (
                "Dell's own advice is direct: for a compute-centric "
                "estate use the Services plugin inside OpenManage "
                "Enterprise, and for a mix of products use the gateway. "
                "Either gives alerting, automatic case creation, "
                "automatic dispatch and collection for servers under "
                "contract, and either is a single outbound connection. "
                "This team already runs the console, so the plugin means "
                "no new appliance."
            ),
            (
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
]
