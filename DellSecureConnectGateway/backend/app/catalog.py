"""Catalog for the Secure Connect Gateway twin: backend data.

Nine categories: the decisions a customer makes when connecting Dell
infrastructure to Dell support. Each maps to regions of the map via
``region_ids``; use cases in ``usecases.py`` reference these ids (enforced
in tests/test_catalog.py). Product facts are from the sources in
``anatomy.py``; anything described as a claim is Dell's.
"""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="edition",
        name="Gateway edition",
        blurb=(
            "The first decision, because it settles whether remote support "
            "and Policy Manager are available at all."
        ),
        limits="Remote support and Policy Manager: Virtual and Container editions only (Dell)",
        region_ids=["gw-listener", "gw-collector", "gw-comms", "gw-remote"],
        options=[
            CatalogOption(
                id="virtual-edition",
                name="Virtual Edition",
                summary="A virtual appliance for VMware, Microsoft Hyper-V or Linux KVM.",
                details=(
                    "The edition this twin draws. It monitors servers, "
                    "storage, networking, data-protection and "
                    "hyperconverged systems from one place, supports "
                    "remote support sessions and Policy Manager, and from "
                    "version 5.34 ships with Dell's connectivity test tool "
                    "installed. Dell recommends it for a mixed estate."
                ),
            ),
            CatalogOption(
                id="container-edition",
                name="Container Edition",
                summary="The same gateway packaged for Docker, Podman, Kubernetes or OpenShift.",
                details=(
                    "Functionally the Virtual Edition without the "
                    "appliance: remote support and Policy Manager are "
                    "available. Dell notes two gaps at the time of its "
                    "March 2026 FAQ: the built-in connectivity test tool "
                    "is not included, and the Kubernetes package cannot "
                    "front the iDRAC's Dell Connectivity Client."
                ),
            ),
            CatalogOption(
                id="application-edition",
                name="Application Edition",
                summary="An application for a Windows or Linux management server; for smaller server estates.",
                details=(
                    "Alerting, automatic case creation and collection for "
                    "servers, with no hypervisor needed. It has no remote "
                    "support and cannot use Policy Manager (Dell). For "
                    "this twin that means the last five steps of the "
                    "trace do not exist: there is no session to approve. "
                    "The Windows version monitors Windows and Linux "
                    "devices; the Linux version monitors Linux devices."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="path",
        name="Connection path",
        blurb=(
            "Whether there is a gateway at all. Dell builds the same "
            "connectivity into some products and into OpenManage "
            "Enterprise."
        ),
        limits="One outbound path per device; Dell says an eligible device connects through a Virtual Edition gateway",
        region_ids=["gw-comms", "firewall", "enterprise"],
        options=[
            CatalogOption(
                id="via-gateway",
                name="Through a gateway",
                summary="Every device reports to the gateway; only the gateway talks to Dell.",
                details=(
                    "The arrangement on this map. Dell's FAQ describes the "
                    "gateway as the only thing connecting outbound over "
                    "the internet, with the devices needing internal port "
                    "changes only. One firewall rule covers the estate, "
                    "and one audit log records what left."
                ),
            ),
            CatalogOption(
                id="direct-connect",
                name="Direct connect",
                summary="The connectivity software built into a product's own operating environment.",
                details=(
                    "PowerStore, PowerScale, PowerProtect, VxRail and "
                    "others can connect to Dell themselves, with no "
                    "separate software to run. Each such device is then "
                    "its own outbound path through the firewall. Dell "
                    "positions it for smaller customers; a security team "
                    "that wants a single exit will prefer the gateway."
                ),
            ),
            CatalogOption(
                id="ome-services-plugin",
                name="Services plugin for OpenManage Enterprise",
                summary="For a PowerEdge-only estate that already runs OpenManage Enterprise.",
                details=(
                    "The same alerting, automatic dispatch and collection, "
                    "delivered as a plugin inside the OpenManage "
                    "Enterprise appliance, with its own single connection "
                    "to Dell. Dell recommends it for compute-centric "
                    "environments and the gateway for mixed ones. The "
                    "DellOpenManageEnterprise twin in this repo covers the "
                    "console itself."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="outbound",
        name="Outbound connections and the firewall rule",
        blurb=(
            "What the network team is asked to allow. This is the twin's "
            "one idea written as a change request."
        ),
        limits="Outbound from the gateway only; ports 443 and 8443; no TLS inspection (Dell)",
        region_ids=["firewall", "gw-comms", "enterprise", "broker", "gas"],
        options=[
            CatalogOption(
                id="https-443",
                name="HTTPS on port 443",
                summary="Alerts, collections, heartbeats, and the remote-session tunnel.",
                details=(
                    "To Dell's enterprise servers for connect-home "
                    "traffic, and to a Global Access Server as a mutually "
                    "authenticated WebSocket when a session is permitted. "
                    "Dell's FAQ gives TLS 1.3 for telemetry; its security "
                    "paper lists four TLS 1.2 cipher suites with AES-GCM."
                ),
            ),
            CatalogOption(
                id="mqtt-8443",
                name="MQTT over TLS on port 8443",
                summary="The standing subscription that lets Dell leave the gateway a message.",
                details=(
                    "Dell's troubleshooting guide lists outbound 8443 as "
                    "MQTT over TLS for remote support, publish and "
                    "subscribe, and inventory synchronisation. It is why "
                    "the suggested 'one outbound port' is two. A Dell "
                    "knowledge-base article notes this port is what "
                    "distinguishes the gateway's requirements from the "
                    "older Secure Remote Services."
                ),
            ),
            CatalogOption(
                id="proxy-no-inspection",
                name="Through a proxy, without TLS inspection",
                summary="A customer proxy is supported; decrypting the traffic is not.",
                details=(
                    "The gateway can reach Dell through the customer's "
                    "proxy server. Dell asks that its enterprise and "
                    "Global Access servers be excluded from TLS "
                    "decryption: an intercepting device changes the "
                    "certificate, mutual authentication fails, and Dell "
                    "says the gateway treats that like a man-in-the-middle "
                    "attack."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="policy",
        name="Remote access policy",
        blurb=(
            "Who decides whether a Dell engineer gets a session. This "
            "category is the second hero counter as a set of choices."
        ),
        limits="Policy Manager is optional, separate software; not available with the Application edition",
        region_ids=["policy-manager", "gw-policy", "admin"],
        options=[
            CatalogOption(
                id="ask-for-approval",
                name="Policy Manager: ask for approval",
                summary="A person at the customer accepts or denies each request.",
                details=(
                    "The rule this twin's trace uses. Policy Manager "
                    "emails a designated address for each request and the "
                    "approver accepts or denies it in the web interface "
                    "(Dell). The cost is the wait, which is the trace's "
                    "longest stage. Dell's FAQ says the Policy Manager "
                    "APIs let the decision be taken from the customer's "
                    "own tools."
                ),
            ),
            CatalogOption(
                id="always-allow",
                name="Policy Manager: always allow",
                summary="Requests are permitted without asking, and still recorded.",
                details=(
                    "No wait, no per-session decision. A Dell "
                    "knowledge-base article about changing a rule from "
                    "ask for approval to always allow confirms the "
                    "setting exists. Rules can be set by device type or "
                    "model, so a customer can allow sessions on a test "
                    "array and ask for them on production."
                ),
            ),
            CatalogOption(
                id="deny",
                name="Policy Manager: deny",
                summary="Remote access, file transfer or remote actions are refused.",
                details=(
                    "Dell's FAQ describes Policy Manager as giving the "
                    "flexibility to block or allow all remote access "
                    "sessions. One caution from Dell's guide: denying "
                    "file transfers also stops the gateway receiving "
                    "alert files from devices, so a broad deny rule turns "
                    "off monitoring as well as access."
                ),
            ),
            CatalogOption(
                id="no-policy-manager",
                name="No Policy Manager",
                summary="The default: sessions work and are audited, and nobody is asked first.",
                details=(
                    "Dell's security paper says plainly that customers do "
                    "not always enable Policy Manager. Without it the "
                    "gateway's device-control groups and its own audit "
                    "log apply, and Dell says remote activity is logged "
                    "and approved in Dell's backend by a support agent. "
                    "That is Dell's process, not the customer's decision. "
                    "In this configuration the twin's second counter "
                    "would not be zero by construction; it would simply "
                    "not apply."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="identity",
        name="Identity and trust",
        blurb="How each end of a connection knows who is at the other.",
        limits="Certificate issued at registration; engineers authenticate with more than one factor (Dell)",
        region_ids=["gw-comms", "portal", "engineer"],
        options=[
            CatalogOption(
                id="gateway-certificate",
                name="Gateway certificate and mutual TLS",
                summary="Dell's certificate authority issues a certificate to each registered gateway.",
                details=(
                    "The gateway is registered with an access key "
                    "generated from the customer's Dell support account. "
                    "Dell's private certificate authority then issues a "
                    "certificate that Dell says is installed only on that "
                    "gateway server and cannot be copied to another "
                    "machine. Both ends present certificates on every "
                    "connection."
                ),
            ),
            CatalogOption(
                id="engineer-mfa",
                name="Engineer multi-factor authentication",
                summary="Dell support engineers sign in to the portal with more than one factor.",
                details=(
                    "Dell states that engineers use multi-factor "
                    "authentication to reach the remote support portal, "
                    "undergo training, and need management sign-off for "
                    "access. This is Dell's control on Dell's side; the "
                    "customer's control is the policy and the audit log."
                ),
            ),
            CatalogOption(
                id="credential-vault",
                name="Device credentials and vault integration",
                summary="The gateway holds, or fetches, the credentials it collects with.",
                details=(
                    "The gateway signs in to devices to collect from "
                    "them. Credentials can be stored as accounts and "
                    "profiles in the gateway or fetched from CyberArk, "
                    "Microsoft Azure Key Vault or HashiCorp vaults "
                    "(Dell's list). They stay inside the site."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="devices",
        name="Monitored systems",
        blurb="What reports to the gateway, and which of it can be reached remotely.",
        limits="Needs a Dell support contract on the system; supported models are in Dell's support matrix",
        region_ids=["server", "idrac", "array"],
        options=[
            CatalogOption(
                id="poweredge-idrac",
                name="PowerEdge servers through iDRAC",
                summary="Alerts and collections through the server's management controller.",
                details=(
                    "The device in this twin's trace. Remote support for "
                    "PowerEdge and PowerSwitch has to be enabled per "
                    "device in the gateway's interface (Dell). Recent "
                    "models ship with a Dell Connectivity Client in the "
                    "iDRAC that can connect to Dell directly; Dell says "
                    "it can be routed through a Virtual Edition gateway "
                    "from version 5.32, or disabled."
                ),
            ),
            CatalogOption(
                id="storage-and-hci",
                name="Storage, data protection and hyperconverged systems",
                summary="PowerStore, PowerMax, PowerScale, Data Domain, VxRail and others.",
                details=(
                    "The products Dell says have remote access "
                    "capability by design, and the main reason to choose "
                    "a gateway over the OpenManage plugin. Most register "
                    "with the gateway and send alerts over HTTPS on port "
                    "9443, inside the site."
                ),
            ),
            CatalogOption(
                id="networking",
                name="Networking",
                summary="PowerSwitch and other supported network devices.",
                details=(
                    "Monitored for alerts and collections; remote "
                    "support is enabled per device as for servers."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="automation",
        name="Automated support",
        blurb="What Dell does with what the gateway sends.",
        limits="Depends on the support contract and on the type of issue (Dell)",
        region_ids=["analysis", "dispatch"],
        options=[
            CatalogOption(
                id="auto-case",
                name="Automatic case creation",
                summary="A validated alert opens a support case without a call.",
                details=(
                    "The gateway forwards alerts that match Dell's "
                    "published alert policy, and Dell's backend opens a "
                    "case for those it judges actionable. An event storm, "
                    "many alerts in quick succession from one device, "
                    "puts that device in maintenance mode and stops its "
                    "alerts being processed."
                ),
            ),
            CatalogOption(
                id="auto-dispatch",
                name="Automatic parts dispatch",
                summary="For some faults, the replacement part is shipped with the case.",
                details=(
                    "Dell says an alert may initiate an automatic parts "
                    "dispatch depending on the type of issue, using "
                    "contact details Dell already holds."
                ),
            ),
            CatalogOption(
                id="predictive",
                name="Predictive cases",
                summary="A case opened before the part fails.",
                details=(
                    "Dell's FAQ limits these to server hard drives, "
                    "backplanes and expanders on systems with ProSupport "
                    "Plus, and says they are based on the scheduled "
                    "collections the gateway submits."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="audit",
        name="Audit and evidence",
        blurb="How the customer proves afterwards what crossed and who allowed it.",
        limits="Gateway audit view for all editions; long retention and syslog through Policy Manager",
        region_ids=["gw-audit", "policy-manager"],
        options=[
            CatalogOption(
                id="gateway-audit",
                name="Gateway audit view",
                summary="Sessions, event transfers and telemetry transfers, in the gateway's interface.",
                details=(
                    "Dell's FAQ: all remote support sessions, event and "
                    "telemetry transfers are available to view, under "
                    "Audit. The interface is on port 5700 inside the "
                    "site."
                ),
            ),
            CatalogOption(
                id="policy-manager-audit",
                name="Policy Manager audit log",
                summary="A record Dell says cannot be edited, with optional syslog streaming.",
                details=(
                    "Policy Manager records remote connections, script "
                    "executions, file transfers, policy changes, access "
                    "to Policy Manager itself, and every approval or "
                    "denial. Dell recommends it where auditors need the "
                    "record kept for an extended period. Streaming to "
                    "syslog is how it reaches a security monitoring "
                    "service, such as the one the DellMDR spec in this "
                    "repo describes."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="availability",
        name="Availability and readiness",
        blurb="What keeps the outbound path up, and what it takes to get it approved.",
        limits="The gateway must reach Dell for anything on this map to work",
        region_ids=["gw-comms", "firewall"],
        options=[
            CatalogOption(
                id="multiple-gateways",
                name="Multiple gateways or a cluster",
                summary="Redundancy if one gateway is unavailable.",
                details=(
                    "Dell's FAQ suggests multiple gateways or a cluster "
                    "for high availability. The gateway also queues "
                    "connect-home events through a temporary network "
                    "failure (Dell's security paper)."
                ),
            ),
            CatalogOption(
                id="readiness-and-test",
                name="Readiness template and connectivity test",
                summary="Dell's tools for writing the firewall request and checking it was applied.",
                details=(
                    "An offline template that produces the port and "
                    "host list for a given estate, and a test tool that "
                    "checks from the gateway whether Dell's endpoints "
                    "are reachable and whether anything is intercepting "
                    "TLS. Dell's FAQ says site preparation takes the "
                    "most time on a first deployment: days to "
                    "potentially months."
                ),
            ),
        ],
    ),
]
