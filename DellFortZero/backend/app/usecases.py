"""Use cases: three zero-trust adoptions, as backend data.

Each is a build sheet whose category and option ids must resolve against
``catalog.py`` — enforced in ``tests/test_catalog.py``. The narratives are
written for a reader who understands infrastructure but has not designed
around the assumption that the network is hostile.

All three turn on the same reversal from different angles: position grants
nothing. What differs is what the organization is defending against — a
nation-state, a supply chain, or its own sprawl.
"""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="sovereign-classified",
        title="A sovereign environment that must assume it is already breached",
        summary=(
            "Classified work in a facility where the threat model includes "
            "a capable adversary already holding a position inside."
        ),
        narrative=[
            L(
                standard=(
                    "Defence and intelligence environments start from an "
                    "assumption most enterprises resist: an adversary with time, "
                    "budget, and patience is inside, or will be. Once that is the "
                    "premise, perimeter security stops being a partial answer and "
                    "becomes an actively misleading one, because its entire value "
                    "proposition is that the inside can be trusted."
                ),
                novice=(
                    "Defence and intelligence organizations begin from an idea most "
                    "companies do not want to accept. They assume that a skilled "
                    "opponent with time, money and patience is already inside their "
                    "systems, or soon will be. Once you start from there, the usual "
                    "approach of guarding the outer wall is worse than incomplete. "
                    "It actively misleads, because the whole promise of a wall is "
                    "that whatever is inside it can be trusted."
                ),
                expert=(
                    "The premise is a resourced, patient adversary already inside. "
                    "On that premise perimeter security is not a partial answer but "
                    "a misleading one, since its value proposition is a trusted "
                    "interior."
                ),
            ),
            L(
                standard=(
                    "Zero trust is the design that survives the assumption. Every "
                    "request is ruled on individually, so an intruder holding a "
                    "credential and a network position holds two pieces of "
                    "evidence rather than a key. Lateral movement — the step that "
                    "converts a foothold into a catastrophe — has nowhere to go, "
                    "because segments are small and each hop is a fresh decision. "
                    "The breach step in this twin's trace is precisely this "
                    "scenario, and the counter that matters stays at zero."
                ),
                novice=(
                    "Zero trust is the design that still works under that "
                    "assumption. Every request is judged on its own. An intruder "
                    "who holds a stolen login and a place on the network therefore "
                    "holds two clues about a request, and not a key. Moving "
                    "sideways from machine to machine is the step that turns one "
                    "break-in into a catastrophe. Here it leads nowhere, because "
                    "the network is cut into small pieces and every hop between "
                    "them is a new decision. The break-in step in this twin's story "
                    "is exactly this situation. Watch the count of resources the "
                    "attacker can reach. It stays at zero."
                ),
                expert=(
                    "Per-request rulings make a credential plus a network position "
                    "two pieces of evidence, not a key. Lateral movement has "
                    "nowhere to go: small segments, a fresh decision per hop. The "
                    "trace's breach step is this scenario, and resources reachable "
                    "stays at zero."
                ),
            ),
            L(
                standard=(
                    "Sovereignty adds the second requirement. The environment has "
                    "to run on-premises, under the organization's own control, "
                    "with no dependency on a provider's cloud identity service or "
                    "on data leaving the jurisdiction. Project Fort Zero was "
                    "assessed by the US Department of Defense in exactly that "
                    "configuration — a sovereign, on-premises private cloud "
                    "reaching Target Level validation — which is a different and "
                    "more useful assurance than a feature comparison, because it "
                    "grades the architecture rather than the inventory."
                ),
                novice=(
                    "There is a second requirement, called sovereignty. The whole "
                    "system has to run in the organization's own buildings and "
                    "under its own control. It cannot depend on an outside "
                    "provider's cloud service to check identities, and its data "
                    "cannot leave the country's legal reach. The US Department of "
                    "Defense assessed Project Fort Zero in exactly that form: a "
                    "private cloud on the customer's premises, reaching the grade "
                    "called Target Level. That is a different and more useful kind "
                    "of assurance than comparing feature lists, because it grades "
                    "how the whole design works and not what parts are in the box."
                ),
                expert=(
                    "Sovereignty: on-premises, under the organization's control, no "
                    "dependency on a provider's cloud identity service, no data "
                    "leaving the jurisdiction. The DoD assessed Fort Zero in that "
                    "configuration at Target Level, which grades the architecture, "
                    "not the inventory."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="policy", option_id="maturity", qty=1,
                rationale=(
                    "External grading of the architecture, not of a "
                    "feature list — the distinction that matters when a "
                    "single gap voids the rest."
                ),
            ),
            UseCaseItem(
                category_id="policy", option_id="pdp", qty=1,
                rationale=(
                    "Per-request decisions with expiry; nothing "
                    "accumulates for an intruder to inherit."
                ),
            ),
            UseCaseItem(
                category_id="network", option_id="microsegmentation", qty=1,
                rationale=(
                    "Lateral movement is the step that turns an incident "
                    "into a disaster, and it needs neighbours to reach."
                ),
            ),
            UseCaseItem(
                category_id="device", option_id="root-of-trust", qty=1,
                rationale=(
                    "Posture reporting is only meaningful if it is "
                    "anchored in hardware malware cannot forge."
                ),
            ),
            UseCaseItem(
                category_id="identity", option_id="mfa", qty=1,
                rationale=(
                    "Phishing-resistant credentials — the cheapest control "
                    "available against the most common entry."
                ),
            ),
            UseCaseItem(
                category_id="data", option_id="classification", qty=1,
                rationale=(
                    "A policy engine cannot be proportionate about a "
                    "resource whose sensitivity nobody recorded."
                ),
            ),
            UseCaseItem(
                category_id="automation", option_id="soar", qty=1,
                rationale=(
                    "An attacker measures opportunity in seconds; a "
                    "response measured in shifts is not a response."
                ),
            ),
            UseCaseItem(
                category_id="visibility", option_id="siem", qty=1,
                rationale=(
                    "Signals that are innocuous alone and damning "
                    "together."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Threat model", value="Adversary assumed already inside"),
            Stat(label="Value of a network foothold", value="Zero"),
            Stat(label="Deployment", value="Sovereign, on-premises"),
            Stat(label="Assurance", value="DoD Target Level validation"),
        ],
    ),
    UseCase(
        id="supply-chain",
        title="A manufacturer whose suppliers need access but not trust",
        summary=(
            "Hundreds of third parties reaching specific systems, without "
            "any of them being on a trusted network."
        ),
        narrative=[
            L(
                standard=(
                    "The traditional answer to supplier access is a virtual "
                    "private network, and it has a structural flaw that everyone "
                    "quietly knows about: a VPN grants network presence, and "
                    "network presence in a perimeter architecture is most of the "
                    "way to everything. A supplier who needs to see one scheduling "
                    "system ends up on a segment from which a great deal more is "
                    "reachable, and their security posture becomes yours."
                ),
                novice=(
                    "The usual way to let a supplier in is a virtual private "
                    "network, or VPN, which connects their computer to your network "
                    "as if it were in your building. It has a built-in flaw that "
                    "everyone quietly knows about. A VPN puts the supplier on the "
                    "network, and in the old walled model, being on the network is "
                    "most of the way to everything. A supplier who only needs to "
                    "see one scheduling system ends up in a part of the network "
                    "from which a great deal more can be reached. From then on, any "
                    "weakness in their security is a weakness in yours."
                ),
                expert=(
                    "A VPN grants network presence, and in a perimeter architecture "
                    "presence is most of the way to everything. A supplier needing "
                    "one scheduling system lands on a segment with far more in "
                    "reach, and their security posture becomes yours."
                ),
            ),
            L(
                standard=(
                    "Per-request authorization dissolves the problem rather than "
                    "managing it. The supplier is granted the one application they "
                    "need, for as long as they need it, on the basis of who they "
                    "are and what device they are on — and nothing else becomes "
                    "reachable, because nothing is reachable by virtue of "
                    "position. There is no segment to be on. A compromised "
                    "supplier is a compromised supplier rather than a compromised "
                    "manufacturer."
                ),
                novice=(
                    "Deciding each request on its own makes the problem disappear "
                    "instead of just keeping it in check. The supplier is given the "
                    "one application they need, for as long as they need it, based "
                    "on who they are and what machine they are using. Nothing else "
                    "comes within reach, because here nothing is ever within reach "
                    "just because of where you are connected. There is no part of "
                    "the network for them to be on. If a supplier is broken into, "
                    "the attacker has that supplier's one permission and no more. "
                    "The manufacturer has not been broken into."
                ),
                expert=(
                    "Per-request authorization grants one application, "
                    "time-bounded, on identity and device. Nothing else is "
                    "reachable because nothing is reachable by position; there is "
                    "no segment to be on. A compromised supplier stays a "
                    "compromised supplier."
                ),
            ),
            L(
                standard=(
                    "The work in this configuration is mostly on the workload "
                    "pillar, and it is the honest hard part. Systems that suppliers "
                    "reach are typically old, were written to trust anything that "
                    "could connect to them, and cannot be modified. Wrapping them "
                    "in enforcement points is the pragmatic answer: it does not "
                    "make the application zero-trust-native, but it moves the "
                    "decision from the network edge to the application's front "
                    "door, which is a very large improvement for modest effort."
                ),
                novice=(
                    "Most of the work in this setup is on the application side, and "
                    "it is the hard part. The systems suppliers connect to tend to "
                    "be old. They were written to trust anything that could "
                    "connect, and they cannot be changed. The practical answer is "
                    "to place a checkpoint, called an enforcement point, directly "
                    "in front of each one. That does not turn the old application "
                    "into one built for zero trust. It does move the decision from "
                    "the edge of the whole network to the front door of that "
                    "application. For a modest amount of effort, that is a very "
                    "large improvement."
                ),
                expert=(
                    "The work sits in the workload pillar: old systems that trust "
                    "any connection and cannot be modified. Wrapping them in "
                    "enforcement points does not make them zero-trust-native but "
                    "moves the decision from the network edge to the application's "
                    "front door."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="workload", option_id="legacy-wrapping", qty=1,
                rationale=(
                    "The systems suppliers reach are old and cannot be "
                    "changed; enforcement in front of them is the "
                    "practical answer."
                ),
            ),
            UseCaseItem(
                category_id="policy", option_id="pep", qty=1,
                rationale=(
                    "Any path that misses an enforcement point is a path "
                    "where the old model still applies."
                ),
            ),
            UseCaseItem(
                category_id="identity", option_id="continuous-authz", qty=1,
                rationale=(
                    "A long-lived session token for a third party "
                    "reproduces the VPN problem in miniature."
                ),
            ),
            UseCaseItem(
                category_id="device", option_id="posture", qty=1,
                rationale=(
                    "The supplier's device hygiene is now an input to your "
                    "decisions rather than an assumption."
                ),
            ),
            UseCaseItem(
                category_id="network", option_id="encrypted-transit", qty=1,
                rationale=(
                    "Once there is no inside, unencrypted internal traffic "
                    "loses its justification."
                ),
            ),
            UseCaseItem(
                category_id="data", option_id="data-protection", qty=1,
                rationale=(
                    "Access control decides who may reach data; it does "
                    "not keep the data intact or recoverable."
                ),
            ),
            UseCaseItem(
                category_id="visibility", option_id="behaviour", qty=1,
                rationale=(
                    "A supplier account doing something out of character "
                    "should narrow on suspicion, not on proof."
                ),
            ),
            UseCaseItem(
                category_id="automation", option_id="adoption", qty=1,
                rationale=(
                    "Staged rollout, accepting that the weakest pillar "
                    "sets the real strength until it is done."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Supplier network presence", value="None"),
            Stat(label="Reachable per grant", value="One application"),
            Stat(label="Blast radius of a compromised supplier", value="That supplier"),
            Stat(label="Legacy systems", value="Wrapped, not rewritten"),
        ],
    ),
    UseCase(
        id="hybrid-estate",
        title="An enterprise whose perimeter stopped existing years ago",
        summary=(
            "Remote staff, three clouds, and contractors — an organization "
            "already without a boundary, formalizing the fact."
        ),
        narrative=[
            L(
                standard=(
                    "The most common starting point is not a decision to adopt "
                    "zero trust but the realization that the perimeter has already "
                    "gone. Staff work from home, workloads run in three clouds, "
                    "contractors come and go, and personal devices touch corporate "
                    "data daily. The boundary still appears on architecture "
                    "diagrams and no longer corresponds to anything. Security "
                    "controls built on it are protecting a shape that dissolved."
                ),
                novice=(
                    "Most organizations do not begin by deciding to adopt zero "
                    "trust. They begin by noticing that the wall around their "
                    "systems has already gone. Staff work from home. Software runs "
                    "with three different cloud providers. Contractors come and go. "
                    "People read company data on their own phones every day. The "
                    "boundary is still drawn on the diagrams, but it no longer "
                    "matches anything real. The security measures that depend on it "
                    "are guarding a shape that has dissolved."
                ),
                expert=(
                    "The usual starting point is recognising the perimeter is "
                    "already gone: remote staff, three clouds, contractors, "
                    "personal devices. The boundary survives on diagrams only, and "
                    "controls built on it protect a shape that dissolved."
                ),
            ),
            L(
                standard=(
                    "Adopting zero trust here is less a transformation than an "
                    "admission, and that reframing is useful politically as well "
                    "as technically: the argument is not 'let us build something "
                    "radical' but 'let us stop pretending'. The practical work "
                    "starts with the policy decision point and enforcement "
                    "coverage, because a decision engine nothing enforces is a log "
                    "and a path that misses enforcement is where the old "
                    "assumptions survive."
                ),
                novice=(
                    "For an organization like this, adopting zero trust is less a "
                    "grand change than an honest admission. Putting it that way "
                    "helps when persuading colleagues as well as when designing the "
                    "system. The case to make is not \"let us build something "
                    "radical\". It is \"let us stop pretending\". The practical work "
                    "starts with two things: the component that makes the "
                    "decisions, and making sure every route to every resource "
                    "passes through something that enforces them. A decision "
                    "nothing enforces is only a record in a log. A route that skips "
                    "enforcement is where the old assumptions live on."
                ),
                expert=(
                    "Here adoption is an admission, not a transformation: \"let us "
                    "stop pretending\". Work starts with the policy decision point "
                    "and enforcement coverage, since an unenforced decision is a "
                    "log and an uncovered path is where the old assumptions "
                    "survive."
                ),
            ),
            L(
                standard=(
                    "Two failure modes are worth naming in advance. Latency: a "
                    "policy engine that answers slowly gets exceptions built "
                    "around it, and the exceptions become permanent. And alert "
                    "volume: continuous verification generates far more telemetry "
                    "than a perimeter needs, and a system producing more alerts "
                    "than anyone reviews has converted a security control into a "
                    "compliance artefact. Both are organizational failures rather "
                    "than technical ones, and both are how most adoptions actually "
                    "stall."
                ),
                novice=(
                    "Two ways this fails are worth naming before you start. The "
                    "first is delay. If the component that makes the decisions "
                    "answers slowly, people ask for exceptions that skip it, and "
                    "the exceptions never go away. The second is the flood of "
                    "alerts. Checking constantly produces far more monitoring data "
                    "than the old walled model ever needed. A system that raises "
                    "more alerts than anyone reads has stopped protecting anything "
                    "and exists only so the organization can say it has one. Both "
                    "failures come from how the organization behaves and not from "
                    "the technology, and both are how most zero-trust projects "
                    "actually stall."
                ),
                expert=(
                    "Two failure modes: policy-engine latency, where exceptions get "
                    "built and become permanent, and alert volume, where unreviewed "
                    "alerts turn a control into a compliance artefact. Both are "
                    "organizational, and both are how most adoptions stall."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="policy", option_id="pdp", qty=1,
                rationale=(
                    "The starting component — and the one whose latency "
                    "decides whether people route around the architecture."
                ),
            ),
            UseCaseItem(
                category_id="policy", option_id="pep", qty=1,
                rationale=(
                    "Inventorying every path to every resource honestly is "
                    "the hardest and most valuable step."
                ),
            ),
            UseCaseItem(
                category_id="identity", option_id="mfa", qty=1,
                rationale=(
                    "Phishing-resistant credentials across a workforce "
                    "that is no longer on any particular network."
                ),
            ),
            UseCaseItem(
                category_id="device", option_id="posture", qty=1,
                rationale=(
                    "Personal and contractor devices become inputs rather "
                    "than exceptions — but brittle rules produce "
                    "workarounds."
                ),
            ),
            UseCaseItem(
                category_id="workload", option_id="service-identity", qty=1,
                rationale=(
                    "Services across three clouds cannot rely on being "
                    "reachable only by each other."
                ),
            ),
            UseCaseItem(
                category_id="visibility", option_id="behaviour", qty=1,
                rationale=(
                    "Per-request decisions need per-request evidence, and "
                    "behaviour is the most useful kind."
                ),
            ),
            UseCaseItem(
                category_id="automation", option_id="adoption", qty=1,
                rationale=(
                    "Incremental adoption is normal; the weakest pillar "
                    "sets the actual strength until it closes."
                ),
            ),
            UseCaseItem(
                category_id="data", option_id="classification", qty=1,
                rationale=(
                    "Usually deferred, and deferring it caps how good "
                    "everything else can be."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Perimeter", value="Already gone; now acknowledged"),
            Stat(label="Decision scope", value="Per request, with expiry"),
            Stat(label="Main risk", value="Policy latency and alert volume"),
            Stat(label="Adoption", value="Staged, weakest pillar sets the strength"),
        ],
    ),
]
