"""Catalog for the Secure Connect Gateway twin: backend data.

Nine categories: the decisions a customer makes when connecting Dell
infrastructure to Dell support. Each maps to regions of the map via
``region_ids``; use cases in ``usecases.py`` reference these ids (enforced
in tests/test_catalog.py). Product facts are from the sources in
``anatomy.py``; anything described as a claim is Dell's.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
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
                details=L(
                    standard=(
                        "The edition this twin draws. It monitors servers, "
                        "storage, networking, data-protection and "
                        "hyperconverged systems from one place, supports "
                        "remote support sessions and Policy Manager, and from "
                        "version 5.34 ships with Dell's connectivity test tool "
                        "installed. Dell recommends it for a mixed estate."
                    ),
                    novice=(
                        "This is the edition drawn in this twin. It comes as a "
                        "ready-made virtual machine that the customer runs on its own "
                        "servers. From one place it watches servers, storage, "
                        "networking equipment, backup systems and hyperconverged "
                        "systems, which combine servers and storage in one product. It "
                        "supports remote support sessions, in which a Dell engineer "
                        "works on a system from a distance. It also supports Policy "
                        "Manager, the separate software that lets the customer decide "
                        "whether each session is allowed. From version 5.34 it comes "
                        "with Dell's tool for testing the connection to Dell already "
                        "installed. Dell recommends this edition for a customer with a "
                        "mixture of products."
                    ),
                    expert=(
                        "The edition drawn: monitors servers, storage, networking, data "
                        "protection and HCI from one place, supports remote sessions "
                        "and Policy Manager, and from 5.34 ships the connectivity test "
                        "tool. Dell's recommendation for a mixed estate."
                    ),
                ),
            ),
            CatalogOption(
                id="container-edition",
                name="Container Edition",
                summary="The same gateway packaged for Docker, Podman, Kubernetes or OpenShift.",
                details=L(
                    standard=(
                        "Functionally the Virtual Edition without the "
                        "appliance: remote support and Policy Manager are "
                        "available. Dell notes two gaps at the time of its "
                        "March 2026 FAQ: the built-in connectivity test tool "
                        "is not included, and the Kubernetes package cannot "
                        "front the iDRAC's Dell Connectivity Client."
                    ),
                    novice=(
                        "This edition does the same job as the Virtual Edition, but it "
                        "is delivered as a container, a lighter kind of package that "
                        "runs on software the customer already has, and not as a whole "
                        "virtual machine. Remote support sessions and Policy Manager "
                        "are both available. Dell's list of questions and answers from "
                        "March 2026 notes two things that were missing at that time. "
                        "The built-in tool for testing the connection to Dell is not "
                        "included. And the version packaged for Kubernetes cannot pass "
                        "on the connection from the Dell Connectivity Client, the "
                        "software in newer servers' management controllers that can "
                        "contact Dell itself."
                    ),
                    expert=(
                        "Functionally the Virtual Edition without the appliance; remote "
                        "support and Policy Manager available. Gaps per Dell's March "
                        "2026 FAQ: no built-in connectivity test tool, and the "
                        "Kubernetes package cannot front the iDRAC's Dell Connectivity "
                        "Client."
                    ),
                ),
            ),
            CatalogOption(
                id="application-edition",
                name="Application Edition",
                summary="An application for a Windows or Linux management server; for smaller server estates.",
                details=L(
                    standard=(
                        "Alerting, automatic case creation and collection for "
                        "servers, with no hypervisor needed. It has no remote "
                        "support and cannot use Policy Manager (Dell). For "
                        "this twin that means the last five steps of the "
                        "trace do not exist: there is no session to approve. "
                        "The Windows version monitors Windows and Linux "
                        "devices; the Linux version monitors Linux devices."
                    ),
                    novice=(
                        "This edition is an ordinary program installed on a Windows or "
                        "Linux server, so it does not need a hypervisor, the software "
                        "that runs virtual machines. For servers it sends alerts to "
                        "Dell, opens support cases automatically and collects "
                        "information about the system. Dell says it has no remote "
                        "support sessions and cannot use Policy Manager. In this twin "
                        "that means the last five steps of the trace do not happen, "
                        "because there is never a session for anyone to approve. The "
                        "Windows version watches devices that run Windows or Linux. The "
                        "Linux version watches devices that run Linux."
                    ),
                    expert=(
                        "Alerting, automatic case creation and collection for servers, "
                        "no hypervisor. No remote support and no Policy Manager (Dell), "
                        "so the trace's last five steps do not exist. Windows version "
                        "monitors Windows and Linux devices; Linux version, Linux."
                    ),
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
                details=L(
                    standard=(
                        "The arrangement on this map. Dell's FAQ describes the "
                        "gateway as the only thing connecting outbound over "
                        "the internet, with the devices needing internal port "
                        "changes only. One firewall rule covers the estate, "
                        "and one audit log records what left."
                    ),
                    novice=(
                        "This is the arrangement shown on the map. Every device reports "
                        "to the gateway, and only the gateway talks to Dell. Dell's "
                        "list of questions and answers describes the gateway as the "
                        "only thing that makes a connection out across the internet. "
                        "The devices need changes only to their connections inside the "
                        "customer's own network. So a single rule in the firewall, the "
                        "barrier between the customer's network and the internet, "
                        "covers every device the customer has. And a single log records "
                        "everything that left."
                    ),
                    expert=(
                        "The arrangement on the map. Per Dell's FAQ the gateway is the "
                        "only thing connecting outbound over the internet; devices need "
                        "internal port changes only. One firewall rule covers the "
                        "estate, one audit log records what left."
                    ),
                ),
            ),
            CatalogOption(
                id="direct-connect",
                name="Direct connect",
                summary="The connectivity software built into a product's own operating environment.",
                details=L(
                    standard=(
                        "PowerStore, PowerScale, PowerProtect, VxRail and "
                        "others can connect to Dell themselves, with no "
                        "separate software to run. Each such device is then "
                        "its own outbound path through the firewall. Dell "
                        "positions it for smaller customers; a security team "
                        "that wants a single exit will prefer the gateway."
                    ),
                    novice=(
                        "Some Dell products can contact Dell by themselves, using "
                        "software built into them. PowerStore, PowerScale, "
                        "PowerProtect, VxRail and others work this way, and there is no "
                        "separate software to run. But each of those devices then has "
                        "its own connection out through the firewall, the barrier "
                        "between the customer's network and the internet. Dell presents "
                        "this as the choice for smaller customers. A security team that "
                        "wants everything to leave through one door will prefer the "
                        "gateway."
                    ),
                    expert=(
                        "PowerStore, PowerScale, PowerProtect, VxRail and others "
                        "connect to Dell themselves. Each is then its own outbound path "
                        "through the firewall. Positioned for smaller customers; a team "
                        "wanting a single exit prefers the gateway."
                    ),
                ),
            ),
            CatalogOption(
                id="ome-services-plugin",
                name="Services plugin for OpenManage Enterprise",
                summary="For a PowerEdge-only estate that already runs OpenManage Enterprise.",
                details=L(
                    standard=(
                        "The same alerting, automatic dispatch and collection, "
                        "delivered as a plugin inside the OpenManage "
                        "Enterprise appliance, with its own single connection "
                        "to Dell. Dell recommends it for compute-centric "
                        "environments and the gateway for mixed ones. The "
                        "DellOpenManageEnterprise twin in this repo covers the "
                        "console itself."
                    ),
                    novice=(
                        "OpenManage Enterprise is Dell's console for managing a large "
                        "number of PowerEdge servers. A plugin is an add-on installed "
                        "inside it. This plugin provides the same alerts, the same "
                        "automatic sending of replacement parts and the same collection "
                        "of system information as the gateway, and it has its own "
                        "single connection to Dell. Dell recommends it where a customer "
                        "has mostly servers, and recommends the gateway where there is "
                        "a mixture of products. The DellOpenManageEnterprise twin in "
                        "this collection covers the console itself."
                    ),
                    expert=(
                        "The same alerting, automatic dispatch and collection as a "
                        "plugin inside the OpenManage Enterprise appliance, with its "
                        "own single connection to Dell. Dell recommends it for "
                        "compute-centric estates and the gateway for mixed ones. See "
                        "the DellOpenManageEnterprise twin."
                    ),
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
                details=L(
                    standard=(
                        "To Dell's enterprise servers for connect-home "
                        "traffic, and to a Global Access Server as a mutually "
                        "authenticated WebSocket when a session is permitted. "
                        "Dell's FAQ gives TLS 1.3 for telemetry; its security "
                        "paper lists four TLS 1.2 cipher suites with AES-GCM."
                    ),
                    novice=(
                        "HTTPS is the encrypted connection that web browsers use, and "
                        "port 443 is the numbered door it normally goes through. The "
                        "gateway uses it in two ways. It sends alerts, collected system "
                        "information and regular 'still here' messages to Dell's main "
                        "servers. This is called connect-home traffic. And when a "
                        "remote session has been allowed, it opens a WebSocket, a "
                        "connection that stays open in both directions, to one of "
                        "Dell's Global Access Servers. On that connection each end "
                        "proves its identity to the other. TLS is the encryption "
                        "underneath HTTPS. Dell's list of questions and answers gives "
                        "TLS version 1.3 for the information the gateway sends. Dell's "
                        "security paper lists four combinations of encryption methods "
                        "for TLS 1.2, all using a method called AES-GCM."
                    ),
                    expert=(
                        "To Dell's enterprise servers for connect-home traffic, and to "
                        "a Global Access Server as a mutually authenticated WebSocket "
                        "when a session is permitted. FAQ: TLS 1.3 for telemetry; "
                        "security paper: four TLS 1.2 AES-GCM cipher suites."
                    ),
                ),
            ),
            CatalogOption(
                id="mqtt-8443",
                name="MQTT over TLS on port 8443",
                summary="The standing subscription that lets Dell leave the gateway a message.",
                details=L(
                    standard=(
                        "Dell's troubleshooting guide lists outbound 8443 as "
                        "MQTT over TLS for remote support, publish and "
                        "subscribe, and inventory synchronisation. It is why "
                        "the suggested 'one outbound port' is two. A Dell "
                        "knowledge-base article notes this port is what "
                        "distinguishes the gateway's requirements from the "
                        "older Secure Remote Services."
                    ),
                    novice=(
                        "MQTT is a way of passing messages in which a program connects "
                        "to a central message service and then waits for messages "
                        "addressed to it. The gateway keeps such a connection open to "
                        "Dell, encrypted with TLS, through the numbered door called "
                        "port 8443. This is how Dell can leave a message for the "
                        "gateway without ever opening a connection to it. Dell's "
                        "troubleshooting guide lists outbound port 8443 as MQTT over "
                        "TLS, used for remote support, for sending and receiving "
                        "messages, and for keeping the list of devices in step. It is "
                        "the reason the 'one outbound port' that people expect turns "
                        "out to be two. A Dell support article notes that this port is "
                        "what makes the gateway's requirements different from those of "
                        "the older product, Secure Remote Services."
                    ),
                    expert=(
                        "Outbound 8443 is MQTT over TLS for remote support, publish and "
                        "subscribe and inventory synchronisation (Dell's "
                        "troubleshooting guide). It makes 'one outbound port' two, and "
                        "per a Dell KB article distinguishes the gateway from Secure "
                        "Remote Services."
                    ),
                ),
            ),
            CatalogOption(
                id="proxy-no-inspection",
                name="Through a proxy, without TLS inspection",
                summary="A customer proxy is supported; decrypting the traffic is not.",
                details=L(
                    standard=(
                        "The gateway can reach Dell through the customer's "
                        "proxy server. Dell asks that its enterprise and "
                        "Global Access servers be excluded from TLS "
                        "decryption: an intercepting device changes the "
                        "certificate, mutual authentication fails, and Dell "
                        "says the gateway treats that like a man-in-the-middle "
                        "attack."
                    ),
                    novice=(
                        "Many companies send all their internet traffic through a proxy "
                        "server, a machine that passes the traffic on for them. The "
                        "gateway can reach Dell through one. Some proxies also open up "
                        "encrypted traffic to look inside it, which is called TLS "
                        "inspection or TLS decryption. Dell asks that traffic to its "
                        "main servers and its Global Access Servers is left out of "
                        "that. A device that opens the traffic has to replace the "
                        "certificate, the proof of identity that each end shows. The "
                        "two ends can then no longer prove who they are to each other. "
                        "Dell says the gateway treats this the same as an attack by "
                        "someone who has placed themselves in the middle of the "
                        "connection."
                    ),
                    expert=(
                        "A customer proxy is supported. Dell asks that its enterprise "
                        "and Global Access servers be excluded from TLS decryption: "
                        "interception changes the certificate, mutual authentication "
                        "fails, and the gateway treats it as a man-in-the-middle "
                        "attack."
                    ),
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
                details=L(
                    standard=(
                        "The rule this twin's trace uses. Policy Manager "
                        "emails a designated address for each request and the "
                        "approver accepts or denies it in the web interface "
                        "(Dell). The cost is the wait, which is the trace's "
                        "longest stage. Dell's FAQ says the Policy Manager "
                        "APIs let the decision be taken from the customer's "
                        "own tools."
                    ),
                    novice=(
                        "This is the rule used in this twin's trace. Each time a Dell "
                        "engineer asks for a remote session, Policy Manager sends an "
                        "email to an address the customer has chosen. The person who "
                        "approves requests then accepts or refuses it on Policy "
                        "Manager's web page, according to Dell. The price is the "
                        "waiting, and that wait is the longest stage in the trace. "
                        "Dell's list of questions and answers says that Policy Manager "
                        "can be driven by other programs, so the customer can make the "
                        "decision from tools it already uses."
                    ),
                    expert=(
                        "The trace's rule. Policy Manager emails a designated address "
                        "per request and the approver accepts or denies in the web "
                        "interface (Dell). The cost is the wait, the trace's longest "
                        "stage. Policy Manager APIs let the decision come from the "
                        "customer's own tools."
                    ),
                ),
            ),
            CatalogOption(
                id="always-allow",
                name="Policy Manager: always allow",
                summary="Requests are permitted without asking, and still recorded.",
                details=L(
                    standard=(
                        "No wait, no per-session decision. A Dell "
                        "knowledge-base article about changing a rule from "
                        "ask for approval to always allow confirms the "
                        "setting exists. Rules can be set by device type or "
                        "model, so a customer can allow sessions on a test "
                        "array and ask for them on production."
                    ),
                    novice=(
                        "With this rule nobody has to wait and nobody decides on each "
                        "session. Requests are allowed straight away, and they are "
                        "still recorded. Dell has a support article about changing a "
                        "rule from ask for approval to always allow, which confirms "
                        "that the setting exists. Rules can be set separately for each "
                        "type or model of device. So a customer can allow sessions on a "
                        "storage system used for testing, and still ask for approval on "
                        "the systems its business runs on."
                    ),
                    expert=(
                        "No wait, no per-session decision; a Dell KB article on "
                        "changing ask for approval to always allow confirms the "
                        "setting. Rules apply by device type or model, so test arrays "
                        "can allow and production can ask."
                    ),
                ),
            ),
            CatalogOption(
                id="deny",
                name="Policy Manager: deny",
                summary="Remote access, file transfer or remote actions are refused.",
                details=L(
                    standard=(
                        "Dell's FAQ describes Policy Manager as giving the "
                        "flexibility to block or allow all remote access "
                        "sessions. One caution from Dell's guide: denying "
                        "file transfers also stops the gateway receiving "
                        "alert files from devices, so a broad deny rule turns "
                        "off monitoring as well as access."
                    ),
                    novice=(
                        "Dell's list of questions and answers says Policy Manager lets "
                        "a customer block or allow all remote access sessions. This "
                        "rule blocks them. It can refuse remote access, the transfer of "
                        "files, or actions carried out from a distance. Dell's guide "
                        "gives one warning. The gateway receives alert files from "
                        "devices as file transfers. If file transfers are refused, "
                        "those stop arriving too. So a rule that refuses too much "
                        "switches off the monitoring as well as the access."
                    ),
                    expert=(
                        "Blocks remote access, file transfer or remote actions. Dell's "
                        "caution: denying file transfers also stops the gateway "
                        "receiving alert files from devices, so a broad deny turns off "
                        "monitoring as well as access."
                    ),
                ),
            ),
            CatalogOption(
                id="no-policy-manager",
                name="No Policy Manager",
                summary="The default: sessions work and are audited, and nobody is asked first.",
                details=L(
                    standard=(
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
                    novice=(
                        "This is what a customer has if it does nothing: remote "
                        "sessions work, they are recorded, and nobody at the customer "
                        "is asked first. Dell's security paper says plainly that "
                        "customers do not always turn Policy Manager on. Without it, "
                        "what applies is the gateway's own grouping of which devices "
                        "may be reached and the gateway's own log. Dell says remote "
                        "activity is recorded, and is approved inside Dell's systems by "
                        "a support agent. That is a step in Dell's process. It is not a "
                        "decision by the customer. In this setup, the second counter in "
                        "this twin would not be zero because of how the system is "
                        "built. It would simply have nothing to count."
                    ),
                    expert=(
                        "The default: Dell's security paper says customers do not "
                        "always enable Policy Manager. The gateway's device-control "
                        "groups and audit log apply, and Dell approves remote activity "
                        "in its backend. Dell's process, not the customer's decision; "
                        "the twin's second counter would not apply."
                    ),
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
                details=L(
                    standard=(
                        "The gateway is registered with an access key "
                        "generated from the customer's Dell support account. "
                        "Dell's private certificate authority then issues a "
                        "certificate that Dell says is installed only on that "
                        "gateway server and cannot be copied to another "
                        "machine. Both ends present certificates on every "
                        "connection."
                    ),
                    novice=(
                        "To register a gateway, the customer uses an access key that is "
                        "produced from its Dell support account. Dell's own certificate "
                        "authority, the service that issues digital proofs of identity, "
                        "then gives that gateway a certificate. Dell says the "
                        "certificate is installed only on that one gateway server and "
                        "cannot be copied to another machine. On every connection after "
                        "that, both ends show their certificates, so the gateway knows "
                        "it is talking to Dell and Dell knows which gateway it is "
                        "talking to. This two-way check is called mutual TLS."
                    ),
                    expert=(
                        "Registered with an access key from the customer's Dell support "
                        "account; Dell's private CA issues a certificate that Dell says "
                        "is installed only on that gateway and cannot be copied. Both "
                        "ends present certificates on every connection."
                    ),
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
                details=L(
                    standard=(
                        "The gateway signs in to devices to collect from "
                        "them. Credentials can be stored as accounts and "
                        "profiles in the gateway or fetched from CyberArk, "
                        "Microsoft Azure Key Vault or HashiCorp vaults "
                        "(Dell's list). They stay inside the site."
                    ),
                    novice=(
                        "To collect information from a device, the gateway has to sign "
                        "in to it, and for that it needs the device's user name and "
                        "password. These can be kept in the gateway itself, as accounts "
                        "and profiles. Or the gateway can fetch them when needed from a "
                        "vault, a separate product whose job is to keep passwords safe. "
                        "Dell lists CyberArk, Microsoft Azure Key Vault and HashiCorp. "
                        "Either way, the passwords stay inside the customer's site."
                    ),
                    expert=(
                        "The gateway signs in to devices to collect. Credentials are "
                        "stored as accounts and profiles in the gateway or fetched from "
                        "CyberArk, Azure Key Vault or HashiCorp vaults (Dell's list), "
                        "and stay inside the site."
                    ),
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
                details=L(
                    standard=(
                        "The device in this twin's trace. Remote support for "
                        "PowerEdge and PowerSwitch has to be enabled per "
                        "device in the gateway's interface (Dell). Recent "
                        "models ship with a Dell Connectivity Client in the "
                        "iDRAC that can connect to Dell directly; Dell says "
                        "it can be routed through a Virtual Edition gateway "
                        "from version 5.32, or disabled."
                    ),
                    novice=(
                        "This is the device in this twin's trace. A PowerEdge server is "
                        "reached through its iDRAC, the small management computer built "
                        "into the server. Dell says remote support for PowerEdge "
                        "servers and PowerSwitch network switches has to be switched on "
                        "for each device, in the gateway's own screens. Recent models "
                        "come with software in the iDRAC called the Dell Connectivity "
                        "Client, which can contact Dell directly. Dell says that from "
                        "version 5.32 of the gateway, the client's connection can be "
                        "sent through a Virtual Edition gateway instead, or the client "
                        "can be turned off."
                    ),
                    expert=(
                        "The trace's device. Remote support for PowerEdge and "
                        "PowerSwitch is enabled per device in the gateway (Dell). "
                        "Recent models carry a Dell Connectivity Client in the iDRAC "
                        "that connects directly; from 5.32 it can route through a "
                        "Virtual Edition gateway or be disabled."
                    ),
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
                details=L(
                    standard=(
                        "The gateway forwards alerts that match Dell's "
                        "published alert policy, and Dell's backend opens a "
                        "case for those it judges actionable. An event storm, "
                        ""
                        + term("event storm", "many alerts in quick succession from one device")
                        + ", "
                        "puts that device in maintenance mode and stops its "
                        "alerts being processed."
                    ),
                    novice=(
                        "Dell publishes a list of which alerts matter, called its alert "
                        "policy. The gateway passes on the alerts that match it. Dell's "
                        "systems then open a support case for the ones they judge need "
                        "action, and nobody has to phone. There is a safeguard against "
                        "floods. If one device sends many alerts in quick succession, "
                        "which is called an event storm, the gateway puts that device "
                        "into maintenance mode and stops handling its alerts."
                    ),
                    expert=(
                        "The gateway forwards alerts matching Dell's published alert "
                        "policy; the backend opens a case for those it judges "
                        "actionable. An event storm puts the device in maintenance mode "
                        "and stops its alerts being processed."
                    ),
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
                details=L(
                    standard=(
                        "Policy Manager records remote connections, script "
                        "executions, file transfers, policy changes, access "
                        "to Policy Manager itself, and every approval or "
                        "denial. Dell recommends it where auditors need the "
                        "record kept for an extended period. Streaming to "
                        "syslog is how it reaches a security monitoring "
                        "service, such as the one the DellMDR spec in this "
                        "repo describes."
                    ),
                    novice=(
                        "Policy Manager keeps a record of remote connections, of "
                        "scripts that were run, of files that were transferred, of "
                        "changes to the rules, of who used Policy Manager itself, and "
                        "of every approval and refusal. Dell says the record cannot be "
                        "edited. Dell recommends Policy Manager where auditors need the "
                        "record to be kept for a long time. The record can also be sent "
                        "on as it is written, using syslog, a standard way of "
                        "forwarding log entries. That is how it reaches a service that "
                        "watches for security problems, such as the one described in "
                        "the DellMDR spec in this collection."
                    ),
                    expert=(
                        "Records remote connections, script executions, file transfers, "
                        "policy changes, access to Policy Manager and every approval or "
                        "denial. Recommended for extended retention. Syslog streaming "
                        "feeds a security monitoring service, such as the one in the "
                        "DellMDR spec."
                    ),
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
                details=L(
                    standard=(
                        "An offline template that produces the port and "
                        "host list for a given estate, and a test tool that "
                        "checks from the gateway whether Dell's endpoints "
                        "are reachable and whether anything is intercepting "
                        "TLS. Dell's FAQ says site preparation takes the "
                        "most time on a first deployment: days to "
                        "potentially months."
                    ),
                    novice=(
                        "Dell provides two tools for the work that comes before "
                        "installing the gateway. The first is a template that is filled "
                        "in without any connection to Dell. It produces the list of "
                        "network ports and server names that the customer's firewall "
                        "must allow, for the particular products the customer has. The "
                        "second is a test that is run from the gateway. It checks "
                        "whether Dell's servers can be reached, and whether anything on "
                        "the way is opening up the encrypted traffic. Dell's list of "
                        "questions and answers says that preparing the site takes the "
                        "most time in a first installation: anything from days to, "
                        "possibly, months."
                    ),
                    expert=(
                        "An offline template that produces the port and host list for "
                        "an estate, and a test tool that checks from the gateway "
                        "whether Dell's endpoints are reachable and whether TLS is "
                        "intercepted. Site preparation is the slow part: days to "
                        "potentially months (Dell's FAQ)."
                    ),
                ),
            ),
        ],
    ),
]
