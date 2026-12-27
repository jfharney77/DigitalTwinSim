"""Component catalog: what you actually choose when adopting zero trust,
as backend data.

Written for a technically skilled reader new to the model: policy decision
point, policy enforcement point, microsegmentation, lateral movement, least
privilege, posture, SIEM/SOAR, and the DoD's Target and Advanced levels are
all spelled out on first use. Categories map to the pillars in
``anatomy.py`` via ``region_ids``, and ``tests/test_catalog.py`` enforces
that every id resolves.

The categories are the DoD's pillars rather than a product line, because
the model is an architecture and a gap in any pillar is a route around all
of them. That is also why there is no "perimeter" category: it is not that
Fort Zero has a better one, it is that the concept has been removed.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="policy",
        name="Policy decision and enforcement",
        blurb=(
            "The engine consulted on every request, and the points that "
            "carry out its rulings."
        ),
        limits="Per-request decisions with expiry; must answer in milliseconds",
        region_ids=["policy"],
        options=[
            CatalogOption(
                id="pdp",
                name="Policy decision point",
                summary=(
                    "One component combining all pillars into one ruling "
                    "for one request."
                ),
                details=(
                    L(
                        standard=(
                            "The policy decision point is "
                            + term("policy decision point", "where identity, device posture, network context, workload, data sensitivity, and analytics are combined into a verdict")
                            + ". Two properties define it: the decision is per request, "
                            "so nothing accumulates, and it carries a lifetime, so "
                            "trust is a lease. The engineering constraint is latency. "
                            "This thing answers constantly, and if it is slow the "
                            "organization will build exceptions around it — which is "
                            "the most common way a zero-trust programme quietly "
                            "reverts to a perimeter."
                        ),
                        novice=(
                            "This is the part that says yes or no. Each time someone asks "
                            "to reach something, it looks at everything known about the "
                            "request: who is asking, the condition of the machine they are "
                            "using (its \"posture\"), where they are connecting from, which "
                            "application they want, how sensitive the data is, and whether "
                            "their behaviour looks normal. It then gives one answer for "
                            "that one request. Two things make it different from a login "
                            "screen. The answer covers only this request, so permission "
                            "never piles up. And the answer has an expiry time, so trust is "
                            "rented for a short while and never owned. The hard part is "
                            "speed. This component is asked constantly, and if it answers "
                            "slowly people will ask for exceptions that skip it. Those "
                            "exceptions are the usual way a zero-trust project slides back "
                            "into the old walled model without anyone deciding that it "
                            "should."
                        ),
                        expert=(
                            "Combines identity, device posture, network context, workload, "
                            "data sensitivity and analytics into a per-request verdict with "
                            "a lifetime. Nothing accumulates; trust is a lease. The "
                            "constraint is latency: a slow PDP gets exceptions built around "
                            "it, and that is how programmes revert to a perimeter."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="pep",
                name="Policy enforcement points",
                summary=(
                    "Where the ruling is actually applied — gateways, "
                    "proxies, agents, service meshes."
                ),
                details=(
                    L(
                        standard=(
                            "A decision that nothing enforces is a log entry. "
                            "Enforcement points sit in front of applications, "
                            "inside service-to-service calls, and on endpoints. "
                            "The design question is coverage: any path to a "
                            "resource that does not pass an enforcement point is a "
                            "path where the old model still applies, and attackers "
                            "are extremely good at finding exactly those. "
                            "Inventorying them honestly is usually the hardest "
                            "part of an adoption."
                        ),
                        novice=(
                            "The decision point only gives a ruling. Something else has to "
                            "carry it out, and that is the job of an enforcement point: a "
                            "gateway, a proxy, a small agent on a laptop, or the plumbing "
                            "between two services. Without one, a \"no\" is just a line "
                            "written in a log. Enforcement points sit in front of "
                            "applications, inside the calls one service makes to another, "
                            "and on the devices people use. The question to ask is whether "
                            "every route is covered. Any way of reaching a resource that "
                            "does not pass through an enforcement point still works the old "
                            "way, where being able to connect is enough, and attackers are "
                            "very good at finding exactly those routes. Making an honest "
                            "list of every route is usually the hardest part of adopting "
                            "zero trust."
                        ),
                        expert=(
                            "A decision nothing enforces is a log entry. PEPs sit in front "
                            "of applications, inside service-to-service calls and on "
                            "endpoints. The design question is coverage: any path that "
                            "bypasses a PEP still runs the old model, and an honest "
                            "inventory of paths is usually the hardest part of an adoption."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="maturity",
                name="Maturity level — Target or Advanced",
                summary=(
                    "The DoD grades zero-trust implementations; Fort Zero "
                    "is validated at Target Level."
                ),
                details=(
                    L(
                        standard=(
                            "The Department of Defense's zero-trust strategy "
                            "defines two levels: Target, the required baseline "
                            "(91 of its 152 activities), and Advanced (all 152). "
                            "Dell's 2023 announcement aimed at Advanced; what Dell "
                            "reports completing, in April 2025, is Target Level as "
                            "a sovereign, on-premises private cloud, tested "
                            "against sophisticated attack. The value of an "
                            "external grading is that it is an assessment of the "
                            "architecture rather than of a feature list — which "
                            "matters in a model where a single gap makes the other "
                            "controls irrelevant."
                        ),
                        novice=(
                            "The US Department of Defense does not take a vendor's word "
                            "that a system is \"zero trust\". Its strategy lists 152 separate "
                            "activities and sets two grades. Target is the required "
                            "baseline and covers 91 of the 152. Advanced covers all of "
                            "them. When Dell announced Fort Zero in 2023 it aimed at "
                            "Advanced. What Dell reports completing, in April 2025, is "
                            "Target Level, for a private cloud that runs on the customer's "
                            "own premises under the customer's own control, and that was "
                            "tested against sophisticated attack. An outside grade is worth "
                            "having because it judges the whole design and not a list of "
                            "features. That matters more here than in most security work, "
                            "because in this model one gap makes the other controls "
                            "irrelevant."
                        ),
                        expert=(
                            "DoD strategy: Target (91 of 152 activities, the required "
                            "baseline) and Advanced (all 152). The 2023 announcement aimed "
                            "at Advanced; Dell reports Target Level completed in April 2025 "
                            "as a sovereign on-premises private cloud, tested against "
                            "sophisticated attack. The grade assesses the architecture, not "
                            "a feature list."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="identity",
        name="Identity",
        blurb=(
            "Who is asking — established strongly, and re-established "
            "continuously."
        ),
        limits="Multi-factor by default; authorization re-evaluated, not issued once",
        region_ids=["identity"],
        options=[
            CatalogOption(
                id="mfa",
                name="Strong authentication",
                summary=(
                    "Phishing-resistant multi-factor as the baseline, not "
                    "an option."
                ),
                details=(
                    L(
                        standard=(
                            "Multi-factor authentication is table stakes, and the "
                            "distinction that matters now is phishing resistance: "
                            "hardware-backed credentials that cannot be relayed to "
                            "an attacker's site, rather than codes a user can be "
                            "talked into reading aloud. In a zero-trust model the "
                            "credential is worth less than it is elsewhere — it "
                            "has to keep surviving examination — but making it "
                            "hard to steal is still the cheapest control available."
                        ),
                        novice=(
                            "Multi-factor authentication means proving who you are with "
                            "more than a password, for example a password plus a physical "
                            "security key. Everyone is expected to have it by now. What "
                            "matters today is whether the second proof can be tricked out "
                            "of you, which is called phishing. A code sent to your phone "
                            "can be read aloud to a convincing caller or typed into a fake "
                            "website. A credential held in hardware cannot be passed along "
                            "to an attacker's site that way. In a zero-trust system a "
                            "stolen login is worth less than it is elsewhere, because it "
                            "keeps being re-examined along with everything else about the "
                            "request. Making the login hard to steal is still the cheapest "
                            "protection there is."
                        ),
                        expert=(
                            "MFA is the baseline; the distinction now is phishing "
                            "resistance: hardware-backed credentials that cannot be "
                            "relayed, not codes a user can be talked into disclosing. The "
                            "credential is worth less under continuous evaluation, but "
                            "hardening it remains the cheapest control available."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="continuous-authz",
                name="Continuous authorization",
                summary=(
                    "Permission is re-evaluated during a session, not "
                    "granted at the start of one."
                ),
                details=(
                    L(
                        standard=(
                            "The difference between authentication and "
                            "authorization is where most of the value sits. "
                            "Authenticating well and then issuing an eight-hour "
                            "session token reproduces the perimeter in miniature: "
                            "one check at a gate, then trust. Continuous "
                            "authorization means the ruling is revisited while the "
                            "session runs, so a credential that becomes suspect "
                            "mid-session loses access without anyone filing a "
                            "ticket."
                        ),
                        novice=(
                            "Two words here sound alike and mean different things. "
                            "Authentication is proving who you are. Authorization is "
                            "deciding what you may do. Many systems check the first "
                            "carefully and then hand out a pass, called a session token, "
                            "that stays good for eight hours. That is the walled building "
                            "again in a smaller size: one check at the door, then trust. "
                            "Continuous authorization means the question \"may this person "
                            "do this?\" is asked again and again while the session is "
                            "running. If a login starts to look suspicious halfway through "
                            "the day, it loses its access right then. Nobody has to notice, "
                            "raise a ticket, and wait for someone to act on it."
                        ),
                        expert=(
                            "Authenticating well and then issuing an eight-hour session "
                            "token reproduces the perimeter in miniature. Continuous "
                            "authorization revisits the ruling during the session, so a "
                            "credential that becomes suspect loses access mid-session "
                            "without a ticket."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="device",
        name="Device",
        blurb=(
            "What the request comes from, and whether its state justifies "
            "trusting it today."
        ),
        limits="Posture evaluated per request; hardware root of trust",
        region_ids=["device"],
        options=[
            CatalogOption(
                id="posture",
                name="Device posture",
                summary=(
                    "Patch level, encryption, endpoint protection, "
                    "attestation — checked, not assumed."
                ),
                details=(
                    L(
                        standard=(
                            "Posture is "
                            + term("posture", "the current state of the machine rather than its enrolment status")
                            + ". A managed laptop is not trustworthy because it is "
                            "managed; it is trustworthy while it is patched, "
                            "encrypted, and reporting cleanly. When any of that "
                            "lapses, access narrows automatically. This is also where "
                            "much of the user-experience risk lives: posture rules "
                            "that are too brittle generate exactly the friction that "
                            "produces workarounds."
                        ),
                        novice=(
                            "Posture is the condition a machine is in right now: whether "
                            "its software updates are installed, whether its disk is "
                            "encrypted, whether its security software is running and "
                            "reporting in. It is different from whether the company owns "
                            "and manages the machine. A company laptop is not safe simply "
                            "because it is a company laptop. It is trusted while it is up "
                            "to date, encrypted and reporting cleanly, and when any of "
                            "those slips the things it can reach shrink automatically. This "
                            "is also where zero trust most often annoys people. If the "
                            "rules are too strict or too fragile, staff get locked out for "
                            "small reasons and start looking for ways around the system, "
                            "which defeats the purpose."
                        ),
                        expert=(
                            "Posture is current state, not enrolment status: trust holds "
                            "while the device is patched, encrypted and reporting cleanly, "
                            "and access narrows automatically when it lapses. Brittle "
                            "posture rules are a main source of the friction that produces "
                            "workarounds."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="root-of-trust",
                name="Hardware root of trust",
                summary=(
                    "Silicon-anchored attestation that the device is what "
                    "it claims to be."
                ),
                details=(
                    L(
                        standard=(
                            "Everything above depends on the machine reporting "
                            "honestly about itself, which is only meaningful if "
                            "the reporting is anchored in hardware that malware "
                            "cannot forge. Silicon Root of Trust and cryptographic "
                            "firmware signing give that anchor — this repo's iDRAC "
                            "twin covers the same machinery at the server level, "
                            "where a compromised management controller would "
                            "otherwise be able to lie about everything above it."
                        ),
                        novice=(
                            "Checking a machine's condition means asking the machine about "
                            "itself. That only works if the machine cannot lie. Malicious "
                            "software that has taken over a computer would happily report "
                            "that everything is fine. The answer is to anchor the report in "
                            "a chip that such software cannot imitate, and to check a "
                            "cryptographic signature on the low-level software (the "
                            "firmware) before it runs. Dell calls its version Silicon Root "
                            "of Trust. The iDRAC twin in this repo shows the same machinery "
                            "inside a server. There, a compromised management controller "
                            "would otherwise be able to lie about everything that runs "
                            "above it."
                        ),
                        expert=(
                            "Posture reporting is only meaningful when anchored in hardware "
                            "malware cannot forge. Silicon Root of Trust and cryptographic "
                            "firmware signing provide the anchor; this repo's iDRAC twin "
                            "covers the same machinery at the server level."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="network",
        name="Network",
        blurb=(
            "Location as evidence, and segmentation fine enough that a "
            "foothold has nowhere to go."
        ),
        limits="Microsegmentation; location never authorizes",
        region_ids=["network"],
        options=[
            CatalogOption(
                id="microsegmentation",
                name="Microsegmentation",
                summary=(
                    "Segments small enough that a compromised host has "
                    "almost nothing adjacent."
                ),
                details=(
                    L(
                        standard=(
                            "Lateral movement — "
                            + term("lateral movement", "an attacker with one foothold working sideways to reach something valuable")
                            + " — is the step that turns an incident into a disaster, "
                            "and it depends on there being neighbours to reach. "
                            "Microsegmentation shrinks the blast radius until sideways "
                            "is not a direction that goes anywhere. It is the network "
                            "pillar's real contribution, and it is quite separate from "
                            "the mistake of treating a segment as trusted."
                        ),
                        novice=(
                            "An attacker rarely lands on the machine they actually want. "
                            "They get into one machine and then work sideways from it, "
                            "neighbour to neighbour, until they reach something valuable. "
                            "This is called lateral movement, and it is the step that turns "
                            "a small incident into a disaster. It only works if the first "
                            "machine has neighbours it can reach. Microsegmentation cuts "
                            "the network into pieces so small that a compromised machine "
                            "has almost nothing next to it. The damage one break-in can do, "
                            "often called the blast radius, shrinks until sideways leads "
                            "nowhere. This is the real job of the network in zero trust. It "
                            "is a separate thing from the old mistake of treating one part "
                            "of the network as trusted."
                        ),
                        expert=(
                            "Lateral movement needs neighbours. Microsegmentation shrinks "
                            "the blast radius until a foothold has almost nothing adjacent. "
                            "This is the network pillar's real contribution, and it is "
                            "distinct from treating any segment as trusted."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="encrypted-transit",
                name="Encrypted transit everywhere",
                summary=(
                    "Including inside the datacenter, where it was "
                    "historically skipped."
                ),
                details=(
                    L(
                        standard=(
                            "Internal traffic went unencrypted for years on the "
                            "reasoning that the internal network was safe — the "
                            "perimeter assumption applied to the wire. Once there "
                            "is no inside, that reasoning evaporates and "
                            "service-to-service traffic is encrypted and "
                            "mutually authenticated like anything else. The cost "
                            "is real and mostly falls on legacy applications that "
                            "were never designed to identify themselves."
                        ),
                        novice=(
                            "For years, data moving between a company's own servers was "
                            "sent unscrambled. The reasoning was that the internal network "
                            "was safe, so there was nobody to hide the traffic from. That "
                            "is the walled-building idea applied to the cables. Once you "
                            "accept that there is no safe inside, the reasoning falls away. "
                            "Traffic between internal services is then encrypted, and each "
                            "side proves its identity to the other, exactly as it would "
                            "across the public internet. This has a real cost. Most of it "
                            "falls on older applications that were never built to identify "
                            "themselves to anything."
                        ),
                        expert=(
                            "Unencrypted east-west traffic was the perimeter assumption "
                            "applied to the wire. With no inside, service-to-service "
                            "traffic is encrypted and mutually authenticated. The cost "
                            "lands mostly on legacy applications that cannot identify "
                            "themselves."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="workload",
        name="Application and workload",
        blurb=(
            "Services that authenticate to each other rather than trusting "
            "whoever can reach them."
        ),
        limits="Per-call authorization between services",
        region_ids=["workload"],
        options=[
            CatalogOption(
                id="service-identity",
                name="Workload identity",
                summary=(
                    "Every service has a credential; internal calls are "
                    "authorized like external ones."
                ),
                details=(
                    L(
                        standard=(
                            "This is the pillar that rearranges the most existing "
                            "software, because an enormous amount of enterprise "
                            "code assumes that anything able to reach it is "
                            "entitled to talk to it. Giving workloads their own "
                            "identities and authorizing each call is "
                            "straightforward for new services and genuinely "
                            "difficult for an estate of twenty-year-old ones, "
                            "which is why adoption is usually staged rather than "
                            "flipped."
                        ),
                        novice=(
                            "People are not the only ones who make requests. Most traffic "
                            "in a data centre is one piece of software calling another. A "
                            "great deal of business software was written to assume that "
                            "anything able to connect to it is allowed to talk to it. Under "
                            "zero trust every service gets its own identity, like a login "
                            "for a program, and every call between services is checked the "
                            "way a person's request would be. This part of the model forces "
                            "the most change to existing software. It is straightforward "
                            "when a service is being written new. It is hard for a company "
                            "running software that is twenty years old, and that is why "
                            "most organizations roll it out in stages and not all at once."
                        ),
                        expert=(
                            "Workloads get their own identities and each call is "
                            "authorized. This pillar rearranges the most existing software, "
                            "because much enterprise code treats reachability as "
                            "entitlement. Straightforward for new services, hard for a "
                            "twenty-year-old estate, so adoption is staged."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="legacy-wrapping",
                name="Wrapping legacy applications",
                summary=(
                    "Enforcement in front of software that cannot be "
                    "changed."
                ),
                details=(
                    L(
                        standard=(
                            "The pragmatic answer for applications that cannot "
                            "learn to authenticate: put an enforcement point in "
                            "front of them and let it make the decisions the "
                            "application cannot. It is not as good as a "
                            "zero-trust-native service — the application still "
                            "trusts whatever reaches it — but it moves the "
                            "boundary from the network edge to the application's "
                            "front door, which is a very large improvement for a "
                            "modest amount of work."
                        ),
                        novice=(
                            "Some old applications cannot be changed. The people who wrote "
                            "them are gone, or the supplier no longer exists, and the "
                            "program will always trust anything that manages to connect to "
                            "it. The practical answer is to put an enforcement point "
                            "directly in front of the application and let it make the "
                            "decisions the application cannot make for itself. This is not "
                            "as good as software written for zero trust, because the "
                            "application still trusts whatever gets through to it. It does "
                            "move the checkpoint from the edge of the whole network to the "
                            "front door of that one application. That is a very large "
                            "improvement for a modest amount of work."
                        ),
                        expert=(
                            "For applications that cannot authenticate: a PEP in front "
                            "makes the decisions they cannot. The application still trusts "
                            "whatever reaches it, but the boundary moves from the network "
                            "edge to the application's front door, a large gain for modest "
                            "work."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="data",
        name="Data",
        blurb=(
            "Classification and protection that travel with the resource "
            "rather than with its location."
        ),
        limits="Sensitivity is a property of the data, not the folder",
        region_ids=["data"],
        options=[
            CatalogOption(
                id="classification",
                name="Classification and labelling",
                summary=(
                    "Knowing what is sensitive, so decisions can be "
                    "proportionate."
                ),
                details=(
                    L(
                        standard=(
                            "A policy engine cannot make a proportionate decision "
                            "about a resource whose sensitivity nobody has "
                            "recorded — everything ends up either over-restricted "
                            "or under-protected. Classification is unglamorous, "
                            "usually incomplete, and the thing most likely to be "
                            "deferred; deferring it caps how good the rest of the "
                            "architecture can be."
                        ),
                        novice=(
                            "The decision point is supposed to be stricter about a payroll "
                            "file than about the lunch menu. It can only do that if someone "
                            "has recorded which is which. When nobody has, every resource "
                            "looks the same, and the result is that everything is either "
                            "locked down too hard or protected too little. Classification "
                            "is the work of labelling data by how sensitive it is. It is "
                            "dull, it is rarely finished, and it is the task most likely to "
                            "be put off until later. Putting it off sets a ceiling on how "
                            "well the rest of the design can ever work."
                        ),
                        expert=(
                            "A policy engine cannot be proportionate about unrecorded "
                            "sensitivity; resources end up over-restricted or "
                            "under-protected. Classification is usually incomplete and "
                            "often deferred, and deferral caps the rest of the "
                            "architecture."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="data-protection",
                name="Protection at rest and in use",
                summary=(
                    "Encryption, immutability, and integrity verification "
                    "underneath access control."
                ),
                details=(
                    L(
                        standard=(
                            "Access control decides who may reach data; it does "
                            "not decide whether the data is intact or whether a "
                            "copy of it survives. Those are different questions "
                            "with different answers, both twinned separately in "
                            "this repo — the PowerProtect twin for isolation and "
                            "immutability, the Cyber Detect twin for verifying "
                            "that a copy is uncorrupted. A complete design needs "
                            "all three and they are frequently confused for one "
                            "another."
                        ),
                        novice=(
                            "Three questions about data are easy to mix up. Who is allowed "
                            "to reach it? If it is destroyed, does a copy survive? And is "
                            "that copy undamaged? Access control, the subject of this twin, "
                            "answers only the first. The other two have their own twins in "
                            "this repo. The PowerProtect twin shows a copy kept apart from "
                            "the network and made impossible to alter. The Cyber Detect "
                            "twin shows how a copy is checked to prove it has not been "
                            "corrupted. A complete design needs all three answers, and "
                            "people often assume that having one of them means they have "
                            "the others."
                        ),
                        expert=(
                            "Access control decides who may reach data, not whether it is "
                            "intact or whether a copy survives. Isolation and immutability "
                            "are the PowerProtect twin; integrity verification is the Cyber "
                            "Detect twin. A complete design needs all three, and they are "
                            "often conflated."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="visibility",
        name="Visibility and analytics",
        blurb=(
            "Far more telemetry than a perimeter needs, because decisions "
            "are made far more often."
        ),
        limits="Per-request evidence; behavioural baselines",
        region_ids=["visibility"],
        options=[
            CatalogOption(
                id="behaviour",
                name="Behavioural analytics",
                summary=(
                    "Comparing what an account is doing against what it "
                    "normally does."
                ),
                details=(
                    L(
                        standard=(
                            "If rulings are made per request, they need evidence "
                            "per request, and the most useful evidence is "
                            "behavioural: this account has never touched this "
                            "system, at this hour, at this rate. Feeding that into "
                            "the policy engine lets access narrow on suspicion "
                            "rather than on proof, which is the right threshold "
                            "when the alternative is waiting for certainty about "
                            "an intruder already inside."
                        ),
                        novice=(
                            "If a fresh decision is made for every request, each decision "
                            "needs fresh evidence. The most useful evidence is how an "
                            "account normally behaves. Suppose an account has never touched "
                            "a certain system, and now it is reading from it at three in "
                            "the morning, far faster than a person could. None of that "
                            "proves an attack. It is still a good reason to be careful. "
                            "Feeding this kind of signal into the decision point lets it "
                            "reduce what the account can reach on suspicion alone. That is "
                            "the right bar to set, because the alternative is to wait for "
                            "proof while an intruder is already at work inside."
                        ),
                        expert=(
                            "Per-request rulings need per-request evidence, and the most "
                            "useful is behavioural: an account on a system it has never "
                            "touched, at an odd hour, at an odd rate. Fed to the policy "
                            "engine, it lets access narrow on suspicion, not proof."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="siem",
                name="Aggregation and correlation",
                summary=(
                    "Security event management joining signals that are "
                    "innocuous alone."
                ),
                details=(
                    L(
                        standard=(
                            "Security information and event management collects "
                            "signals from every pillar so that patterns invisible "
                            "in any one of them become visible together — a "
                            "posture lapse, an unusual login hour, and a service "
                            "call that has never happened before, each "
                            "unremarkable and jointly not. The failure mode is "
                            "volume: a system generating more alerts than anyone "
                            "reviews has converted a security control into a "
                            "compliance artefact."
                        ),
                        novice=(
                            "Security information and event management, usually shortened "
                            "to SIEM, is a system that gathers signals from every part of "
                            "the design into one place. The point is that some patterns "
                            "only show up when the signals are seen together. A laptop that "
                            "missed an update, a login at an odd hour, and one program "
                            "calling another for the first time are each unremarkable. All "
                            "three at once, around the same account, are not. The way this "
                            "goes wrong is volume. If the system raises more alerts than "
                            "anyone has time to read, it has stopped protecting anything. "
                            "It exists only so the organization can say it has one."
                        ),
                        expert=(
                            "SIEM correlates signals across pillars that are unremarkable "
                            "alone: a posture lapse, an odd login hour, a first-ever "
                            "service call. The failure mode is volume: more alerts than "
                            "anyone reviews turns a control into a compliance artefact."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="automation",
        name="Automation and orchestration",
        blurb=(
            "Response measured in seconds, because that is the unit an "
            "attacker is working in."
        ),
        limits="Automated containment; human review after, not before",
        region_ids=["automation"],
        options=[
            CatalogOption(
                id="soar",
                name="Automated response",
                summary=(
                    "Narrowing access, forcing re-authentication, "
                    "isolating a host — without waiting for a person."
                ),
                details=(
                    L(
                        standard=(
                            "Security orchestration and automated response is the "
                            "pillar that decides whether the architecture is real "
                            "or aspirational. Continuous verification that "
                            "produces alerts for humans to triage in the morning "
                            "is a perimeter model with better logging. The "
                            "uncomfortable requirement is trusting automation to "
                            "act on incomplete evidence, which means accepting "
                            "some false positives — and designing the response so "
                            "a false positive is survivable rather than "
                            "catastrophic."
                        ),
                        novice=(
                            "Security orchestration and automated response, shortened to "
                            "SOAR, means the system acts on its own when something looks "
                            "wrong. It can cut back what an account may reach, make the "
                            "person sign in again, or cut a machine off from everything "
                            "else. This decides whether the whole design is real. If "
                            "constant checking only produces a list of alerts for staff to "
                            "read the next morning, the result is the old walled model with "
                            "better record-keeping. The uncomfortable part is letting "
                            "software act before anyone is sure. Sometimes it will be wrong "
                            "and lock out an innocent person. So the response has to be "
                            "designed so that a mistake is an inconvenience someone can "
                            "recover from, and not a catastrophe."
                        ),
                        expert=(
                            "SOAR decides whether the architecture is real or aspirational: "
                            "verification that only produces alerts for morning triage is a "
                            "perimeter with better logging. Automation must act on "
                            "incomplete evidence, so responses are designed for survivable "
                            "false positives."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="adoption",
                name="Staged adoption",
                summary=(
                    "Turnkey validated architecture versus building it "
                    "pillar by pillar."
                ),
                details=(
                    L(
                        standard=(
                            "Most organizations adopt zero trust incrementally and "
                            "spend years partially there, which is genuinely "
                            "better than not starting — but a partial "
                            "implementation has the property that its weakest "
                            "pillar sets its actual strength. A pre-integrated, "
                            "externally validated architecture like Fort Zero "
                            "trades flexibility for the assurance that no pillar "
                            "was quietly skipped, which is the specific "
                            "reassurance a graded assessment provides."
                        ),
                        novice=(
                            "Most organizations move to zero trust one piece at a time and "
                            "spend years partly there. That is far better than never "
                            "starting. The catch is that a partly built system is only as "
                            "strong as its weakest piece, because an attacker simply goes "
                            "through the piece that is missing. Fort Zero is the other "
                            "approach: the pieces arrive already fitted together, and an "
                            "outside body has checked the result. The buyer gives up some "
                            "freedom to choose and arrange parts. In return they get "
                            "assurance that no piece was quietly left out, which is exactly "
                            "what a graded assessment is for."
                        ),
                        expert=(
                            "Incremental adoption is normal, but the weakest pillar sets "
                            "the actual strength. A pre-integrated, externally validated "
                            "architecture like Fort Zero trades flexibility for assurance "
                            "that no pillar was skipped."
                        ),
                    )
                ),
            ),
        ],
    ),
]
