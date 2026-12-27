"""Use-case build sheets for the NativeEdge twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Quantities and outcomes are illustrative, anchored
to the Dell sources carried in anatomy.py."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="retail-branches",
        title="Four hundred branches, provisioned by shop managers",
        summary=(
            "The canonical estate: every branch gets a box and a one-line "
            "instruction — plug in the black cable — and the platform does "
            "the rest."
        ),
        narrative=[
            L(
                standard=(
                    "A retailer with four hundred branches has four hundred "
                    "sites and zero site technicians, and the arithmetic of "
                    "visiting them is the whole problem: a two-hour visit per "
                    "site is a hundred working weeks of travel for every "
                    "rollout, repeated at every refresh. So the deployment "
                    "plan is a shipping manifest and one sentence for the "
                    "shop manager: plug in the power lead and the black "
                    "network cable. Everything this twin's trace shows — "
                    "attestation, claiming, provisioning, blueprint, "
                    "workload — then happens four hundred times without a "
                    "single additional on-site action."
                ),
                novice=(
                    "A retailer has four hundred shops and no technician at any of "
                    "them. The whole problem is the cost of visiting. If each visit "
                    "takes two hours, four hundred visits add up to a hundred "
                    "working weeks of travel, and that is spent again every time "
                    "the equipment is replaced. So the plan is a list of parcels to "
                    "send and one sentence for each shop manager: plug in the power "
                    "lead and the black network cable. Everything this twin's trace "
                    "shows then happens four hundred times with nobody doing "
                    "anything more at the shop. The device proves its identity, the "
                    "platform accepts it, the operating system is installed, the "
                    "blueprint is applied and the applications start."
                ),
                expert=(
                    "Four hundred branches, zero site technicians: a two-hour visit "
                    "each is a hundred working weeks per rollout. The plan is a "
                    "shipping manifest and one sentence for the shop manager. The "
                    "trace's attestation, claim, provisioning, blueprint and "
                    "workload then run four hundred times with no further on-site "
                    "action."
                ),
            ),
            L(
                standard=(
                    "The estate stays uniform because it was never touched "
                    "individually: every branch converges on the same "
                    "blueprint, runs the same point-of-sale and back-office "
                    "stack from the catalog, and takes updates in the same "
                    "maintenance window. When a branch's hardware fails, the "
                    "replacement ships from depot, the shop manager repeats "
                    "the sentence, and the blueprint rebuilds the site — "
                    "repair is re-onboarding, not troubleshooting."
                ),
                novice=(
                    "All four hundred shops stay the same as each other because "
                    "nobody ever set one up by hand. Every shop is brought into "
                    "line with the same blueprint, runs the same till and "
                    "back-office software from the catalog, and receives updates in "
                    "the same agreed time slot. When the device in a shop breaks, a "
                    "new one is posted from the warehouse. The shop manager plugs "
                    "it in exactly as before, and the blueprint builds the shop's "
                    "setup again from nothing. A repair is simply the first-day "
                    "setup done a second time. Nobody has to work out what went "
                    "wrong."
                ),
                expert=(
                    "Uniform because never touched individually: one blueprint, one "
                    "catalog stack, one maintenance window. On hardware failure a "
                    "replacement ships from depot and the blueprint rebuilds the "
                    "site. Repair is re-onboarding."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="endpoints", option_id="gateways", qty=400,
                rationale="One box per branch; installed by whoever is there.",
            ),
            UseCaseItem(
                category_id="identity", option_id="secure-onboarding", qty=400,
                rationale=(
                    "Four hundred unattended network joins are four "
                    "hundred reasons to attest first."
                ),
            ),
            UseCaseItem(
                category_id="orchestrator", option_id="orchestrator-ha", qty=1,
                rationale="One control plane; the estate is the unit of operation.",
            ),
            UseCaseItem(
                category_id="blueprints", option_id="blueprints-declarative", qty=1,
                rationale="One branch blueprint; four hundred convergences.",
            ),
            UseCaseItem(
                category_id="applications", option_id="catalog-apps", qty=1,
                rationale="Point-of-sale and back-office from the validated catalog.",
            ),
            UseCaseItem(
                category_id="connectivity", option_id="intermittent-wan", qty=400,
                rationale="Branch broadband drops daily; the platform assumes it.",
            ),
        ],
        outcomes=[
            Stat(label="Sites", value="400, no technician at any of them"),
            Stat(label="On-site human actions", value="One per site — power and a cable"),
            Stat(label="Hardware repair", value="Ship a box; re-onboarding rebuilds it"),
        ],
    ),
    UseCase(
        id="vision-inspection",
        title="A vision model on the line, updated without a visit",
        summary=(
            "Computer-vision quality inspection at the edge, retrained "
            "centrally, landed at every plant by blueprint — the day-2 "
            "story."
        ),
        narrative=[
            L(
                standard=(
                    "A manufacturer runs camera-based quality inspection on "
                    "its lines: a model watches every part, flags defects in "
                    "milliseconds, and cannot tolerate a cloud round trip — "
                    "the line moves faster than the network. So inference "
                    "runs at the edge, on XR-class servers beside the line, "
                    "and the platform's job begins after deployment: models "
                    "drift, defects evolve, and the data-science team "
                    "retrains monthly. Without an estate platform, every "
                    "retrain is a plant-by-plant visit; with one, the new "
                    "model is a catalog version bump referenced by the "
                    "blueprint, and the estate converges in a maintenance "
                    "window."
                ),
                novice=(
                    "A manufacturer uses cameras to check quality on its production "
                    "lines. An AI model looks at every part and marks the faulty "
                    "ones within thousandths of a second. It cannot send each "
                    "picture to a distant cloud and wait for an answer, because the "
                    "line moves faster than the network can reply. So the model "
                    "runs on rugged XR servers placed beside the line. The "
                    "platform's real work starts after that first installation. "
                    "Models become less accurate over time, new kinds of defect "
                    "appear, and the data-science team trains a new version of the "
                    "model every month. Without a platform for all the sites, each "
                    "new version would mean a visit to every plant. With one, the "
                    "new model is a new version number in the catalog that the "
                    "blueprint points to, and every plant picks it up in its next "
                    "maintenance slot."
                ),
                expert=(
                    "Camera-based inspection with millisecond verdicts cannot take "
                    "a cloud round trip, so inference runs on XR-class servers "
                    "beside the line. Models drift and are retrained monthly; each "
                    "retrain is a catalog version bump referenced by the blueprint, "
                    "converged in a maintenance window."
                ),
            ),
            L(
                standard=(
                    "The trace's security beat matters doubly here: a device "
                    "on a factory network sits next to operational equipment "
                    "that must never meet an unauthenticated machine, so "
                    "attestation-before-anything is plant policy, not "
                    "IT preference. And the telemetry flowing back — "
                    "inference rates, defect counts, device health — is what "
                    "the observability side turns into the next retraining "
                    "decision, closing the loop between the line and the "
                    "data-science team."
                ),
                novice=(
                    "The security step in the trace matters twice over here. A "
                    "device on a factory network sits beside the machines that run "
                    "the plant, and those machines must never share a network with "
                    "a computer whose identity has not been proved. So checking a "
                    "device before giving it anything is a rule of the plant, not "
                    "just something the IT team prefers. The reports that flow back "
                    "also matter: how fast the model is working, how many defects "
                    "it finds, and how healthy the devices are. The monitoring side "
                    "uses them to decide when the model should be trained again, "
                    "which connects the production line back to the data-science "
                    "team."
                ),
                expert=(
                    "A device on a factory network borders OT equipment, so "
                    "attestation before anything is plant policy. Returned "
                    "telemetry (inference rates, defect counts, device health) "
                    "drives the next retraining decision."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="endpoints", option_id="poweredge-xr", qty=24,
                rationale="Rugged short-depth servers beside the lines, GPU-equipped.",
            ),
            UseCaseItem(
                category_id="edge-ai", option_id="inference-at-edge", qty=24,
                rationale="Millisecond verdicts; the line outruns any cloud.",
            ),
            UseCaseItem(
                category_id="applications", option_id="customer-workloads", qty=1,
                rationale="The inspection model is the customer's own container.",
            ),
            UseCaseItem(
                category_id="blueprints", option_id="blueprints-declarative", qty=1,
                rationale="A retrain is a version bump; the estate converges.",
            ),
            UseCaseItem(
                category_id="security", option_id="zero-trust-edge", qty=24,
                rationale="Factory networks border OT gear; nothing implicit.",
            ),
            UseCaseItem(
                category_id="observability", option_id="aiops-integration", qty=1,
                rationale="Defect and drift telemetry drives the next retrain.",
            ),
        ],
        outcomes=[
            Stat(label="Plants", value="6 · 24 line servers"),
            Stat(label="Model updates", value="Monthly, zero site visits"),
            Stat(label="Verdict latency", value="Milliseconds, on the line"),
        ],
    ),
    UseCase(
        id="substation-cloud",
        title="A distributed private cloud across substations",
        summary=(
            "A utility's estate where disconnection is by design: sites "
            "that run autonomously and reconcile when the link returns."
        ),
        narrative=[
            L(
                standard=(
                    "A utility operates edge compute at dozens of "
                    "substations — protection analytics, grid telemetry, "
                    "camera security — and its network philosophy inverts "
                    "the datacenter's: substations are *designed* to operate "
                    "disconnected, because the grid must not depend on a WAN "
                    "link. The platform's assumed-intermittent connectivity "
                    "stops being resilience engineering and becomes the "
                    "operating mode: sites run autonomously on their "
                    "blueprint-declared state, and when the link returns "
                    "they reconcile — pulling updates, pushing telemetry, "
                    "rotating certificates — before going quiet again."
                ),
                novice=(
                    "An electricity company runs computers at dozens of "
                    "substations. They analyse the equipment that protects the "
                    "grid, collect measurements from the grid, and run the security "
                    "cameras. A data centre expects its network to be up all the "
                    "time. A substation is designed for the opposite, to work while "
                    "cut off, because the electricity supply must never depend on a "
                    "long-distance network link. So the platform's habit of "
                    "expecting links to drop is no longer a safety measure here. It "
                    "is the normal way of working. Each site runs by itself, in the "
                    "state its blueprint describes. When the link comes back, the "
                    "site catches up: it fetches updates, sends its measurements "
                    "and renews its security certificates. Then it goes quiet "
                    "again."
                ),
                expert=(
                    "Dozens of substations running protection analytics, grid "
                    "telemetry and camera security, designed to operate "
                    "disconnected. Assumed-intermittent connectivity becomes the "
                    "operating mode: sites run on blueprint-declared state and "
                    "reconcile (updates, telemetry, certificate rotation) when the "
                    "link returns."
                ),
            ),
            L(
                standard=(
                    "This is the pattern the product is now named for: in "
                    "May 2026 Dell renamed NativeEdge to Dell Distributed "
                    "Private Cloud — many small sites behaving as one "
                    "cloud. The "
                    "security posture is the strictest in this twin — "
                    "critical infrastructure, physically exposed cabinets, "
                    "regulatory audit — and it leans entirely on the "
                    "attestation gate and per-endpoint Zero Trust the trace "
                    "dwells on: every device proved its identity before it "
                    "existed, and no site's LAN is trusted because it is "
                    "remote, fenced, or familiar."
                ),
                novice=(
                    "This way of working is what the product is now named after. In "
                    "May 2026 Dell renamed NativeEdge to Dell Distributed Private "
                    "Cloud, meaning many small sites that behave as one cloud. "
                    "Security here is the strictest of any example in this twin. A "
                    "substation is critical infrastructure, its cabinets can be "
                    "physically reached, and regulators inspect the records. All of "
                    "that security rests on the two things the trace spends most "
                    "time on: the identity check at the start, and the Zero Trust "
                    "rules applied to every device. Every device proved who it was "
                    "before the platform accepted it. No site's own network is "
                    "trusted, however remote, fenced off or familiar the site is."
                ),
                expert=(
                    "The pattern behind the May 2026 rename to Dell Distributed "
                    "Private Cloud. Strictest posture in the twin: critical "
                    "infrastructure, exposed cabinets, regulatory audit. It rests "
                    "on the attestation gate and per-endpoint Zero Trust; no site "
                    "LAN is trusted."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="endpoints", option_id="poweredge-xr", qty=60,
                rationale="Substation cabinets: rugged, filtered, unattended.",
            ),
            UseCaseItem(
                category_id="connectivity", option_id="intermittent-wan", qty=60,
                rationale="Disconnection is the design, not the failure mode.",
            ),
            UseCaseItem(
                category_id="orchestrator", option_id="orchestrator-ha", qty=1,
                rationale="One estate brain, far from every substation.",
            ),
            UseCaseItem(
                category_id="security", option_id="zero-trust-edge", qty=60,
                rationale="Critical infrastructure in physically exposed cabinets.",
            ),
            UseCaseItem(
                category_id="identity", option_id="secure-onboarding", qty=60,
                rationale="Audit requires proof of what joined, and when.",
            ),
            UseCaseItem(
                category_id="services", option_id="validated-designs", qty=1,
                rationale="Engineered once against the energy reference design.",
            ),
        ],
        outcomes=[
            Stat(label="Substations", value="60, autonomous by design"),
            Stat(label="Reconciliation", value="Opportunistic — when the link is up"),
            Stat(label="Trust", value="Attested at joining; never assumed after"),
        ],
    ),
]
