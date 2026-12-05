"""Zero-trust map data: the seven DoD pillars around a policy engine.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized — favor a correct mental model over product accuracy (project
scope guardrail).

The organizing choice is a negative one. Every other map in this repo has a
boundary somewhere and puts its lesson in it: a PCIe strip, an air gap, a
band of nodes with nothing above them. This map has no enclosing shape at
all, and ``tests/test_anatomy.py`` enforces that nothing in it is large
enough to act as one. Seven co-equal pillars sit around a policy engine at
the centre. There is a middle; there is no inside.

The pillars are the US Department of Defense zero-trust reference
architecture's, not a vendor's list, because Project Fort Zero was
validated against the DoD's model — reaching Target Level as a sovereign,
on-premises private cloud in April 2025.
"""

from __future__ import annotations

from .leveling import L
from .models import Pillar, Photo, SourceLink, Stat, ZeroTrustMap

# The only shipped visual is a self-contained schematic drawn for this
# project — not a Dell product image — with an honest credit line.
PILLAR_ILLO = Photo(
    url="/fortzero-pillars.svg",
    caption=(
        "A decision architecture with a centre and no edge. Every request "
        "is ruled on by the policy engine using all seven pillars, and "
        "being on the network is one input among them rather than a way in."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

# Pillar geometry: a ring around the policy engine. Every pillar is drawn
# the same size, because the DoD model treats them as co-equal and a
# diagram that made one bigger would be arguing with it.
PILLAR_W = 28.0
PILLAR_H = 12.0

MAP_W = 100.0
MAP_H = 72.0


def _pillar(pid: str, kind: str, label: str, x: float, y: float, desc: str) -> Pillar:
    return Pillar(
        id=pid, kind=kind, label=label,
        x=x, y=y, w=PILLAR_W, h=PILLAR_H, description=desc,
    )


ANATOMY = ZeroTrustMap(
    id="fortzero",
    name="Dell Project Fort Zero — zero-trust decision architecture",
    vendor="Dell Technologies",
    form_factor="Turnkey sovereign on-premises private cloud",
    generation="US DoD Target Level zero-trust validation (April 2025)",
    year=2025,
    width=MAP_W,
    height=MAP_H,
    overview=L(
        novice=(
            "Most computer security has worked like a walled building. You "
            "check people at the door, and once they are inside you assume "
            "they "
            "belong there. The flaw is obvious once stated: anyone who does "
            "get "
            "in — a stolen password is usually enough — can then wander "
            "freely, "
            "and attackers routinely spend weeks doing exactly that before "
            "anyone notices. Zero trust throws the walls away rather than "
            "making them thicker. There is no inside. Every single request to "
            "reach something is judged on its own, using who is asking, what "
            "machine they are on, where they are connecting from, and how "
            "sensitive the thing is — and the permission it grants expires "
            "shortly afterwards. Being on the company network counts as a "
            "small "
            "piece of evidence, not as a key. This diagram deliberately has no "
            "box drawn around anything, because there is nothing to be inside "
            "of: seven equally important considerations arranged around the "
            "component that makes the decisions. Watch what happens in the "
            "story when an attacker does get onto the internal network. "
            "Nothing "
            "happens, and that is the whole idea."
        ),
        plain=(
            "Project Fort Zero is Dell's ready-built zero-trust private cloud, "
            "and in April 2025 it passed the US Department of Defense's Target "
            "Level assessment as a sovereign, on-premises deployment, tested "
            "against serious attack. What makes it worth a twin is the "
            "assumption it reverses. Security was traditionally built on a "
            "perimeter: check at the boundary, then treat everything behind it "
            "as trustworthy. When that fails, it fails the same way — whoever gets "
            "in inherits everything the inside was allowed to do and moves "
            "sideways at leisure. Zero trust deletes the idea instead of "
            "reinforcing it. Every request is decided individually on "
            "identity, "
            "the device's condition, network context, the application, and the "
            "sensitivity of the data — and the decision expires. Being on the "
            "corporate network is evidence, not entry. So the map is drawn "
            "with "
            "no enclosing shape at all: seven equal pillars around a decision "
            "point. Note what the trace shows when an attacker compromises a "
            "machine inside the network: nothing."
        ),
        standard=(
            "Project Fort Zero is Dell's turnkey zero-trust private cloud, and "
            "in April 2025 it completed the US Department of Defense's "
            "assessment for Target Level validation — tested against "
            "sophisticated attack, as a sovereign, on-premises deployment. "
            "What "
            "makes it worth a twin is not the product's feature list but the "
            "assumption it inverts. Security has historically been built on a "
            "perimeter: verify at the boundary, then treat what is behind it "
            "as "
            "trusted. When that model fails, it fails the same way — an attacker "
            "who gets inside once inherits everything the inside was allowed "
            "to "
            "do, and moves sideways at leisure. Zero trust removes the concept "
            "rather than hardening it. There is no inside. Every request is "
            "ruled on individually, using identity, device posture, network "
            "context, workload, and data sensitivity together, and the ruling "
            "expires. Being on the corporate network is evidence a policy "
            "engine weighs; it is not a way in. This map is therefore drawn "
            "with no enclosing shape at all: seven co-equal pillars around a "
            "decision point. Note what happens in the trace when an attacker "
            "compromises a host inside the network — nothing does, which is "
            "the entire architecture in one step."
        ),
        technical=(
            "Dell's turnkey zero-trust private cloud, DoD Target Level "
            "validated in April 2025 as a sovereign on-premises deployment and "
            "tested under adversarial assessment. The point is the inverted "
            "assumption, not the feature list. Perimeter security verifies at "
            "the boundary and trusts what is behind it, and its "
            "recurring failure is the same: initial access confers everything the interior was "
            "permitted, and lateral movement follows. Zero trust removes the "
            "concept. Authorization is per-request across identity, device "
            "posture, network context, workload, and data sensitivity, with an "
            "expiring decision. Network position is an input, not an entry "
            "path. Hence a map with no enclosing shape: seven co-equal pillars "
            "around a policy decision point. The breach step is the "
            "architecture in one frame."
        ),
        expert=(
            "Turnkey zero-trust private cloud; DoD Target Level, April 2025, "
            "sovereign on-prem, adversarially assessed. Inverts the perimeter "
            "assumption: no implicit trust from position, per-request "
            "authorization across the seven DoD pillars, expiring decisions, "
            "least privilege at single-resource granularity. Network position "
            "is an input to policy, not an entry path — so lateral movement "
            "has "
            "nothing to inherit. Map carries no enclosing shape by design."
        ),
    ),
    regions=[
        _pillar(
            "identity", "identity", "Identity",
            2, 2,
            L(
                standard=(
                    "Who is asking. Strong authentication, multi-factor by "
                    "default, and — the part organizations underestimate — "
                    "authorization that is re-evaluated rather than issued once. A "
                    "credential here is not a key that opens doors for eight "
                    "hours; it is one input to a decision that will be made again "
                    "shortly. The practical consequence is that a stolen "
                    "credential buys an attacker far less than it does in a "
                    "perimeter model, because it has to survive continuous "
                    "re-examination alongside device posture and behaviour rather "
                    "than being presented once at a gate. The DoD strategy's own "
                    "name for this pillar is User."
                ),
                novice=(
                    "This part answers the question \"who is asking?\". It covers "
                    "signing in with strong proof, normally more than one kind "
                    "(multi-factor authentication). It also covers something "
                    "organizations tend to underrate: the decision about what you "
                    "may do is made again and again, not once. A login here is not "
                    "a key that opens doors for the next eight hours. It is one "
                    "piece of evidence in a decision that will be made again "
                    "shortly. In practice this means a stolen password gets an "
                    "attacker much less than it would in the old walled model. It "
                    "is not shown once at a gate. It has to keep passing "
                    "inspection, alongside checks on the machine being used and on "
                    "how the account is behaving. The Department of Defense's own "
                    "name for this pillar is User."
                ),
                expert=(
                    "Strong, multi-factor authentication and authorization that is "
                    "re-evaluated, not issued once. A credential is one input to a "
                    "recurring decision, so a stolen one must survive continuous "
                    "re-examination with posture and behaviour. The DoD strategy "
                    "calls this pillar User."
                ),
            ),
        ),
        _pillar(
            "device", "device", "Device",
            36, 2,
            L(
                standard=(
                    "What the request is coming from, and whether that machine is "
                    "in a state anyone should trust today. Posture means current "
                    "patch level, disk encryption, whether endpoint protection is "
                    "running and reporting, whether the device is the one it "
                    "claims to be. A managed laptop is not automatically "
                    "trustworthy — it is trustworthy while its posture holds, and "
                    "the moment it stops reporting cleanly its access narrows "
                    "without anybody filing a ticket. This is also where the "
                    "hardware root of trust matters, which this repo's iDRAC twin "
                    "covers at the server level."
                ),
                novice=(
                    "This part looks at the machine the request comes from and asks "
                    "whether it is in a fit state to be trusted today. The word for "
                    "that state is posture. It means whether the latest software "
                    "updates are installed, whether the disk is encrypted, whether "
                    "the security software is running and reporting in, and whether "
                    "the machine really is the one it says it is. A company-managed "
                    "laptop is not trusted automatically. It is trusted for as long "
                    "as it stays in good condition. The moment it stops reporting "
                    "cleanly, what it can reach shrinks, and no one has to raise a "
                    "ticket for that to happen. This is also where a tamper-proof "
                    "chip inside the machine matters, the hardware root of trust. "
                    "The iDRAC twin in this repo shows that idea inside a server."
                ),
                expert=(
                    "Per-request posture: patch level, disk encryption, endpoint "
                    "protection reporting, device attestation. Trust holds while "
                    "posture holds and access narrows automatically when it lapses. "
                    "Anchored in the hardware root of trust, covered at server "
                    "level by this repo's iDRAC twin."
                ),
            ),
        ),
        _pillar(
            "network", "network", "Network context",
            70, 2,
            L(
                standard=(
                    "Where the request came from — and the pillar most likely to "
                    "be misread. In a perimeter architecture, network position "
                    "is the authorization: get onto the internal segment and you "
                    "are in. Here it is evidence and nothing more, weighed "
                    "alongside everything else. A request from the office network "
                    "is not granted; it is merely slightly less surprising. What "
                    "the network layer does contribute is segmentation fine enough "
                    "that a compromised host has almost nothing adjacent to reach "
                    "— which is why the breach step in this trace goes nowhere."
                ),
                novice=(
                    "This part looks at where the request came from, and it is the "
                    "one people most often get wrong. In the old walled model, "
                    "being on the internal network was the permission. Get onto it "
                    "and you were in. Here the location is only a clue, weighed "
                    "together with everything else. A request from the office "
                    "network is not approved because of that. It is just a little "
                    "less surprising than one from somewhere unusual. The network "
                    "does add one real protection. It is divided into pieces so "
                    "small that a machine an attacker has taken over has almost "
                    "nothing nearby to reach. That is why, in the story this twin "
                    "plays, the break-in step leads nowhere."
                ),
                expert=(
                    "Network position is evidence, never authorization: an "
                    "on-segment request is only less surprising. The pillar's real "
                    "contribution is segmentation fine enough that a compromised "
                    "host has almost nothing adjacent, which is why the trace's "
                    "breach step goes nowhere."
                ),
            ),
        ),
        _pillar(
            "workload", "workload", "Application & workload",
            2, 30,
            L(
                standard=(
                    "The application or service being reached, treated as "
                    "something that must also authenticate rather than as a thing "
                    "sitting safely behind a firewall. Services verify each other; "
                    "an internal API does not accept a call simply because the "
                    "caller is internal. This is the part of zero trust that "
                    "rearranges the most existing software, because a great deal "
                    "of enterprise code was written on the assumption that "
                    "anything able to reach it was entitled to talk to it."
                ),
                novice=(
                    "This part is the application or service someone is trying to "
                    "reach. In the old model an application sat behind a firewall "
                    "and assumed it was safe there. Here the application has to "
                    "prove who it is too, and it has to check whoever calls it. "
                    "Services verify each other. An internal service does not "
                    "accept a request just because the request came from another "
                    "internal service. Of everything in zero trust, this forces the "
                    "most change to software that already exists. A great deal of "
                    "business software was written to assume that anything able to "
                    "connect to it was allowed to talk to it."
                ),
                expert=(
                    "Workloads authenticate too: services verify each other, and an "
                    "internal API does not accept a call because the caller is "
                    "internal. This rearranges the most existing software, since "
                    "much enterprise code treats reachability as entitlement."
                ),
            ),
        ),
        _pillar(
            "data", "data", "Data",
            70, 30,
            L(
                standard=(
                    "The resource itself — classified, labelled, and protected "
                    "independently of wherever it happens to be sitting. The "
                    "discipline is that sensitivity travels with the data rather "
                    "than being a property of the folder it is in, so a file does "
                    "not become less confidential by being copied somewhere "
                    "convenient. This is also the pillar with the most overlap "
                    "with the rest of this repo: this repo's PowerProtect twin "
                    "protects data by isolating it, and the Cyber Detect twin "
                    "verifies its integrity — access control decides who may reach "
                    "it in the first place."
                ),
                novice=(
                    "This part is the thing being protected: the data itself. Each "
                    "piece is sorted by how sensitive it is and labelled, and the "
                    "protection follows the label wherever the data goes. The rule "
                    "is that sensitivity belongs to the data and not to the folder "
                    "it sits in. A confidential file stays confidential when "
                    "someone copies it to a more convenient place. This pillar also "
                    "touches other twins in this repo more than any other does. The "
                    "PowerProtect twin protects data by keeping a copy isolated. "
                    "The Cyber Detect twin checks that a copy has not been damaged. "
                    "The access control shown here decides who may reach the data "
                    "in the first place."
                ),
                expert=(
                    "Classified, labelled and protected independently of location; "
                    "sensitivity travels with the data, not the folder. Overlaps "
                    "the PowerProtect twin (isolation) and the Cyber Detect twin "
                    "(integrity); access control decides who may reach the data at "
                    "all."
                ),
            ),
        ),
        _pillar(
            "visibility", "visibility", "Visibility & analytics",
            19, 58,
            L(
                standard=(
                    "What is actually happening, continuously. Zero trust needs "
                    "far more telemetry than a perimeter model, for a structural "
                    "reason: if decisions are made per request rather than once at "
                    "a gate, the decisions need evidence per request. Behaviour "
                    "analytics feed the policy engine so an account doing "
                    "something out of character sees its access narrow "
                    "automatically. This repo's CloudIQ twin covers the same "
                    "instinct applied to infrastructure health — watch "
                    "everything, notice the anomaly, act before the incident."
                ),
                novice=(
                    "This part watches what is actually happening, all the time. "
                    "Zero trust needs far more monitoring data, called telemetry, "
                    "than the old walled model did, and the reason is built into "
                    "the design. If a decision is made for every request and not "
                    "once at a gate, every decision needs its own evidence. "
                    "Software that studies behaviour passes what it sees to the "
                    "policy engine. When an account does something out of "
                    "character, the things it can reach shrink automatically. The "
                    "CloudIQ twin in this repo applies the same instinct to the "
                    "health of equipment: watch everything, notice what is unusual, "
                    "and act before it becomes an incident."
                ),
                expert=(
                    "Per-request decisions need per-request evidence, so telemetry "
                    "volume far exceeds a perimeter model's. Behaviour analytics "
                    "feed the policy engine and out-of-character activity narrows "
                    "access automatically. The CloudIQ twin applies the same "
                    "instinct to infrastructure health."
                ),
            ),
        ),
        _pillar(
            "automation", "automation", "Automation & orchestration",
            53, 58,
            L(
                standard=(
                    "Response that moves faster than a person can. When analytics "
                    "flag something, the reaction — narrowing access, forcing "
                    "re-authentication, isolating a host — has to happen in "
                    "seconds, because an attacker with a foothold is measuring "
                    "their opportunity in exactly that unit. This is the pillar "
                    "that decides whether the architecture is real or "
                    "aspirational: continuous verification that produces alerts "
                    "for humans to triage in the morning is a perimeter model "
                    "with better logging."
                ),
                novice=(
                    "This part reacts faster than a person can. When the monitoring "
                    "flags something, the response has to happen within seconds. It "
                    "might reduce what an account can reach, make the person sign "
                    "in again, or cut a machine off from the rest. Seconds matter "
                    "because an attacker who has got a first foothold is working at "
                    "that speed too. This pillar decides whether the whole design "
                    "is real or only a plan on paper. If constant checking produces "
                    "nothing more than a list of alerts for staff to work through "
                    "in the morning, the result is the old walled model with better "
                    "record-keeping."
                ),
                expert=(
                    "Response in seconds: narrowing access, forcing "
                    "re-authentication, isolating a host. This pillar decides "
                    "whether the architecture is real or aspirational; verification "
                    "that only yields alerts for morning triage is a perimeter "
                    "model with better logging."
                ),
            ),
        ),
        Pillar(
            id="policy", kind="policy", label="Policy engine",
            x=36, y=30, w=PILLAR_W, h=PILLAR_H,
            description=(
                L(
                    standard=(
                        "The decision point, consulted on every single request — "
                        "and the only thing in this diagram at the centre of "
                        "anything. It combines all seven pillars into one ruling "
                        "for one request against one resource, then attaches a "
                        "lifetime to it. Two properties follow that are easy to "
                        "state and hard to build. First, the decision is per "
                        "request, so nothing accumulates: being allowed to read "
                        "one document a moment ago is not an argument for reading "
                        "the next one. Second, the decision expires, so trust here "
                        "is a lease rather than a property. The engineering cost "
                        "of that is real — this is a component that has to answer "
                        "constantly, quickly, and correctly, and if it is slow the "
                        "organization will route around it, which is how zero "
                        "trust projects usually die."
                    ),
                    novice=(
                        "This is where the decision is made, and it is asked about "
                        "every single request. It is also the only thing in this "
                        "diagram that sits at the centre of anything. It takes what all "
                        "seven pillars report and turns it into one answer, for one "
                        "request, about one resource. Then it puts a time limit on that "
                        "answer. Two consequences follow that are simple to say and "
                        "hard to build. First, each answer covers one request only, so "
                        "nothing piles up. Being allowed to read one document a moment "
                        "ago is no reason to be allowed the next. Second, each answer "
                        "runs out, so trust here is rented for a while and never owned. "
                        "The cost is real. This component has to answer all the time, "
                        "quickly, and correctly. If it is slow, people will find ways "
                        "to go around it, and that is how zero-trust projects usually "
                        "die."
                    ),
                    expert=(
                        "The decision point, consulted on every request: all seven "
                        "pillars into one ruling for one request against one resource, "
                        "with a lifetime. Per-request, so nothing accumulates; "
                        "expiring, so trust is a lease. It must answer constantly, "
                        "quickly and correctly, and a slow one gets routed around."
                    ),
                )
            ),
        ),
    ],
    stats=[
        Stat(label="Model", value="US DoD zero-trust reference architecture"),
        Stat(label="Validation", value="DoD Target Level, April 2025"),
        Stat(label="Deployment", value="Sovereign, on-premises private cloud"),
        Stat(label="Pillars", value="7, co-equal, plus a central policy engine"),
        Stat(label="Decision scope", value="One request, one resource, one lease"),
        Stat(label="Implicit trust", value="None — including inside the network"),
        Stat(label="Verification", value="Continuous, not once at a gate"),
        Stat(label="Assessment", value="Tested against sophisticated attack"),
    ],
    photo=PILLAR_ILLO,
    sources=[
        SourceLink(
            label="Dell achieves US DoD validation for zero-trust solution (April 2025)",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2025~04~dell-technologies-achieves-us-department-of-defense-validation-for-zero-trust-solution.htm",
        ),
        SourceLink(
            label="Dell — Zero Trust",
            url="https://www.dell.com/en-us/lp/dt/security-zero-trust",
        ),
        SourceLink(
            label="Dell Technologies Project Fort Zero to transform security (May 2023)",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2023~05~dell-technologies-project-fort-zero-to-transform-security.htm",
        ),
        SourceLink(
            label="US DoD Zero Trust Strategy (pillars; Target and Advanced levels)",
            url="https://dodcio.defense.gov/Portals/0/Documents/Library/DoD-ZTStrategy.pdf",
        ),
    ],
)
