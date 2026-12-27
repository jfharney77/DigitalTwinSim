"""Use cases: three situations where the loop earns its keep.

Same integrity rule as every twin: every config line resolves to a real
catalog category and option (enforced in tests/test_catalog.py), and the
narratives keep the repo's register — skeptical, specific, willing to name
the trade.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="fleet-refresh",
        title="Refreshing 5,000 laptops without a skip",
        summary=(
            "An enterprise retiring a laptop fleet wants residual value "
            "and certified data destruction rather than a store-room "
            "full of liability."
        ),
        narrative=[
            L(
                standard=(
                    "The estate: 5,000 corporate laptops at end of their "
                    "deployment, which is the cohort this twin's trace "
                    "follows. The default outcome — the one that happens "
                    "when nobody decides anything — is not recycling and "
                    "not landfill; it is the store-room. Retired laptops "
                    "accumulate in cupboards because the data risk of "
                    "letting a drive leave the building outweighs any "
                    "resale value anyone can name, and hardware that sits "
                    "in a cupboard for five years exits the refurbishment "
                    "window and becomes shredder feed with extra steps."
                ),
                novice=(
                    "A company has 5,000 work laptops that have reached the end of "
                    "their planned use. This is the same batch of laptops that this "
                    "twin's step-by-step trace follows. If nobody makes a decision, "
                    "the laptops are not recycled and they are not sent to "
                    "landfill. They go into a store-room. Old laptops pile up in "
                    "cupboards because their drives still hold company data, and "
                    "the risk of that data leaving the building looks bigger than "
                    "any money the laptops could be sold for. A laptop that sits in "
                    "a cupboard for five years becomes too old to be refurbished "
                    "and sold, so in the end it is shredded anyway, only later."
                ),
                expert=(
                    "5,000 corporate laptops at end of deployment, the cohort the "
                    "trace follows. The default outcome is the store-room: drive "
                    "data risk outweighs resale value, and five years in a cupboard "
                    "takes hardware out of the refurbishment window and into "
                    "shredder feed."
                ),
            ),
            L(
                standard=(
                    "Certified sanitization is what breaks the deadlock: "
                    "cryptographic erasure logged per serial number, with a "
                    "certificate the security team can file against the "
                    "asset register. Once the data objection is retired, "
                    "the fleet is inventory — graded, and split the way the "
                    "trace's sort step shows: the majority refurbished and "
                    "resold with the residual value credited back, the "
                    "remainder reclaimed for materials, and a stated "
                    "fraction lost. The credit is not charity; a "
                    "three-year-old business laptop has a real market "
                    "price, and the program works at scale precisely "
                    "because it pays."
                ),
                novice=(
                    "What breaks the deadlock is a wipe that can be proved. Each "
                    "drive is erased by destroying the key to its encrypted "
                    "contents, the erasure is recorded against the laptop's serial "
                    "number, and the security team receives a certificate it can "
                    "file against its list of equipment. Once the worry about data "
                    "is gone, the laptops are simply stock. They are graded and "
                    "divided the way the sort step of the trace shows. Most are "
                    "refurbished and sold, and the money from the sale is credited "
                    "back to the company. The rest are broken down for their "
                    "materials, and a stated small part is lost. The credit is not "
                    "a gift. A three-year-old business laptop has a real price, and "
                    "the programme works for thousands of laptops because it pays."
                ),
                expert=(
                    "Certified sanitization breaks the deadlock: cryptographic "
                    "erasure per serial, certificate filed against the asset "
                    "register. The fleet then splits as the trace's sort step "
                    "shows: majority refurbished and resold with residual value "
                    "credited, remainder reclaimed, a stated fraction lost."
                ),
            ),
            L(
                standard=(
                    "The honest fine print: residual value decays with "
                    "every CPU generation the fleet ages past, so the "
                    "economics reward returning hardware promptly — which "
                    "sits awkwardly alongside the fact that the greenest "
                    "option is usually to keep using it. The resolution is "
                    "to decide service life deliberately (with a mid-life "
                    "battery refresh, not by default at year three) and "
                    "then return the fleet the quarter it retires, rather "
                    "than letting either the sales cycle or the cupboard "
                    "decide."
                ),
                novice=(
                    "There is fine print. A used laptop is worth less every time a "
                    "newer generation of processor comes out, so the money rewards "
                    "a company for handing laptops back quickly. That sits "
                    "awkwardly beside another fact: the greenest choice is usually "
                    "to keep using the laptop. The way through is to decide on "
                    "purpose how long the laptops will serve, with a new battery "
                    "part-way through, and not to replace them at year three out of "
                    "habit. Then, in the same quarter that they are retired, hand "
                    "them back. That way neither the sales calendar nor the "
                    "cupboard makes the decision."
                ),
                expert=(
                    "Residual value decays with each CPU generation, rewarding "
                    "prompt return, while the greenest option is usually continued "
                    "use. Resolution: set service life deliberately with a mid-life "
                    "battery refresh, then return the fleet the quarter it retires."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="asset-recovery",
                option_id="secure-retirement",
                qty=5000,
                rationale=(
                    "The per-device sanitization certificate is what "
                    "gets 5,000 drives released by the security team."
                ),
            ),
            UseCaseItem(
                category_id="asset-recovery",
                option_id="residual-value",
                qty=5000,
                rationale=(
                    "Resale value credited against the replacement "
                    "purchase — the incentive that makes take-back "
                    "happen at all."
                ),
            ),
            UseCaseItem(
                category_id="refurbishment",
                option_id="refurb-resale",
                qty=3100,
                rationale=(
                    "The refurbishable majority goes back to work; "
                    "every unit defers a manufacturing cycle somewhere."
                ),
            ),
            UseCaseItem(
                category_id="reclamation",
                option_id="metal-recovery",
                qty=1900,
                rationale=(
                    "The non-refurbishable remainder is shredded and "
                    "separated; the metals come back, the fines do not."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Drives sanitized with certificate", value="5,000 of 5,000"),
            Stat(label="Units refurbished vs reclaimed", value="~3,100 vs ~1,900"),
            Stat(label="Mass not recovered", value="~4.5% — stated in the report"),
            Stat(label="Store-room liability", value="Zero units shelved"),
        ],
    ),
    UseCase(
        id="embodied-carbon",
        title="A datacenter refresh audited for embodied carbon",
        summary=(
            "An operator weighing replacement against life extension "
            "finds the interesting answer: keeping the racks usually wins."
        ),
        narrative=[
            L(
                standard=(
                    "The proposal on the table is familiar: replace "
                    "three-year-old servers with new ones that are 20% more "
                    "power-efficient, and book the energy saving as a "
                    "sustainability win. The embodied-carbon audit runs the "
                    "other side of the ledger: most of a server's lifetime "
                    "footprint is committed at manufacture — metals, "
                    "boards, and fabrication — before the first watt is "
                    "drawn at the socket. At rack scale the numbers stop "
                    "being abstract: this repo's DellPowerEdgeXE9712 twin "
                    "is tonnes of copper, steel, and silicon in a single "
                    "rack, and a refresh is all of that, again."
                ),
                novice=(
                    "The proposal is a familiar one. Replace servers that are three "
                    "years old with new ones that use 20% less electricity for the "
                    "same work, and count the electricity saved as a win for the "
                    "environment. An embodied-carbon audit looks at the other half "
                    "of the sum. Embodied carbon is "
                    + term("embodied carbon", "the emissions caused by making a machine")
                    + ": the metals, the circuit boards and the chip "
                    "factories. Most of a server's lifetime emissions are caused "
                    "before it is ever switched on. At the scale of a full rack "
                    "this is easy to picture. The DellPowerEdgeXE9712 twin in this "
                    "collection is tonnes of copper, steel and silicon in one rack, "
                    "and replacing it means making all of that again."
                ),
                expert=(
                    "Proposal: swap three-year-old servers for units 20% more "
                    "power-efficient and book the energy saving. The audit runs the "
                    "manufacture side: most lifetime footprint is committed before "
                    "the first watt. At rack scale (see the DellPowerEdgeXE9712 "
                    "twin) a refresh is tonnes of copper, steel and silicon again."
                ),
            ),
            L(
                standard=(
                    "Run honestly, the comparison usually lands on "
                    "extension: a 20% operating efficiency gain takes years "
                    "to repay a whole second manufacturing run, and the "
                    "crossover moves further out wherever the grid feeding "
                    "the datacenter is clean. The product carbon footprint "
                    "data is what makes the calculation possible at all — "
                    "estimates, not audits, but good enough to size the "
                    "lever. The audit's usual conclusion is the trace's "
                    "repair and extend steps wearing enterprise clothes: "
                    "add memory, swap drives, defer the refresh."
                ),
                novice=(
                    "When the comparison is done fairly, keeping the old servers "
                    "usually wins. A server that uses 20% less electricity needs "
                    "years of running before that saving makes up for the emissions "
                    "of building it. Where the electricity already comes from clean "
                    "sources, the saving is smaller and it takes longer still. The "
                    "published carbon footprint figures for each model are what "
                    "make this sum possible. They are estimates, not audited "
                    "measurements, but they are good enough to show which choice is "
                    "bigger. The audit usually ends where this twin's repair and "
                    "extend steps end, in data-centre form: add memory, swap the "
                    "drives, and put off the replacement."
                ),
                expert=(
                    "The comparison usually lands on extension: a 20% efficiency "
                    "gain takes years to repay a second manufacturing run, longer "
                    "on a clean grid. PCF data sizes the lever. The usual "
                    "conclusion is the trace's repair and extend steps: add memory, "
                    "swap drives, defer."
                ),
            ),
            L(
                standard=(
                    "The trade-offs deserve naming: extension is not free "
                    "(support contracts, failure rates, and performance "
                    "per watt all age), and there are genuine crossover "
                    "cases — grids running on coal, workloads starved for "
                    "the new generation's accelerators. The point of the "
                    "audit is not that replacement is always wrong; it is "
                    "that the default assumption — newer is greener — "
                    "reliably ignores the manufacture side of the ledger, "
                    "and the manufacture side usually dominates."
                ),
                novice=(
                    "Keeping old servers has costs too, and they should be said out "
                    "loud. Support contracts get more expensive, old parts fail "
                    "more often, and an old server does less work for each watt "
                    "than a new one. There are also real cases where replacing is "
                    "the better choice, such as a data centre whose electricity "
                    "comes from coal, or work that badly needs the faster chips in "
                    "the new generation. The audit does not say replacing is always "
                    "wrong. It says that the usual belief, that newer is greener, "
                    "leaves out the emissions of building the new machine, and "
                    "those emissions are usually the larger part."
                ),
                expert=(
                    "Extension is not free: support contracts, failure rates and "
                    "performance per watt all age, and coal grids or "
                    "accelerator-starved workloads are real crossover cases. The "
                    "audit's point is that 'newer is greener' ignores the "
                    "manufacture side, which usually dominates."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="lifecycle-reporting",
                option_id="pcf-data",
                qty=1,
                rationale=(
                    "The manufacture-versus-use split per model is the "
                    "datum the whole decision turns on."
                ),
            ),
            UseCaseItem(
                category_id="life-extension",
                option_id="upgrade-in-place",
                qty=400,
                rationale=(
                    "Memory and storage raise the deployed fleet's "
                    "ceiling for a fraction of a refresh's footprint."
                ),
            ),
            UseCaseItem(
                category_id="life-extension",
                option_id="fleet-refresh-deferral",
                qty=1,
                rationale=(
                    "The deferral is the decision: two more years of "
                    "service before manufacture is paid again."
                ),
            ),
            UseCaseItem(
                category_id="lifecycle-reporting",
                option_id="sustainability-dashboard",
                qty=1,
                rationale=(
                    "Energy and outcome telemetry to check the "
                    "deferral's arithmetic against reality next year."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Refresh deferred", value="~2 years"),
            Stat(label="Embodied carbon avoided", value="A second manufacturing run"),
            Stat(label="Efficiency payback honestly stated", value="Years, not months"),
            Stat(label="Decision basis", value="Both sides of the ledger"),
        ],
    ),
    UseCase(
        id="provenance-reporting",
        title="Reporting material provenance under regulatory pressure",
        summary=(
            "A manufacturer facing disclosure rules must state where "
            "material came from and where it went — including the "
            "fraction that went nowhere."
        ),
        narrative=[
            L(
                standard=(
                    "Disclosure regimes — CSRD-style sustainability "
                    "reporting, right-to-repair rules, battery-passport "
                    "requirements — are converging on the same demand: not "
                    "a pledge but a ledger. What fraction of input material "
                    "was recovered, from where; what fraction of retired "
                    "product was reused, reclaimed, or lost. The structure "
                    "being demanded is exactly this twin's conservation "
                    "invariant: reused plus reclaimed plus lost must equal "
                    "mass in, and a report that cannot make those columns "
                    "balance is describing a diagram, not a supply chain."
                ),
                novice=(
                    "New rules are arriving from several directions. There are "
                    "sustainability reporting laws such as the European CSRD, laws "
                    "that give owners the right to repair what they buy, and rules "
                    "that require a record, called a battery passport, of what is "
                    "in each battery. They all ask for the same thing: not a "
                    "promise, but a set of accounts. How much of the material going "
                    "in was recovered, and from where? How much of the retired "
                    "product was reused, how much was broken down for materials, "
                    "and how much was lost? That is the rule this twin checks at "
                    "every step: what was reused, plus what was reclaimed, plus "
                    "what was lost, must add up to the weight that went in. A "
                    "report whose columns do not add up is describing a drawing, "
                    "not a real flow of material."
                ),
                expert=(
                    "CSRD-style reporting, right-to-repair and battery-passport "
                    "rules converge on a ledger: recovered input fraction by "
                    "origin; retired product reused, reclaimed or lost. That is "
                    "this twin's conservation invariant: reused + reclaimed + lost "
                    "equals mass in."
                ),
            ),
            L(
                standard=(
                    "The compliance path assembles from the loop's parts: "
                    "provenance from the material-inputs side (with the "
                    "recycled share stated per material, because a blended "
                    "34% hides that the cobalt fraction is the hard one), "
                    "end-of-life outcomes from asset recovery's certified "
                    "records, and the whole thing aggregated by the "
                    "reporting layer into the estate-level evidence an "
                    "auditor can test. The per-device sanitization and "
                    "outcome certificates turn out to be the load-bearing "
                    "documents — they are the only place the reported "
                    "kilograms attach to serial numbers."
                ),
                novice=(
                    "The report is put together from the parts of the loop. The "
                    "record of where material came from is taken from the "
                    "purchasing side, with the recycled share given separately for "
                    "each material. That matters because a single blended figure of "
                    "34% hides the fact that cobalt is the hard one. The record of "
                    "what happened to retired devices comes from the certified "
                    "take-back service. The reporting layer then adds all of it up "
                    "for the whole company, in a form an auditor can test. The "
                    "certificates issued for each device turn out to carry the most "
                    "weight, because they are the only place where the kilograms in "
                    "the report are tied to the serial numbers of real machines."
                ),
                expert=(
                    "Provenance from material inputs, recycled share stated per "
                    "material (a blended 34% hides the cobalt fraction); "
                    "end-of-life outcomes from asset recovery's certified records; "
                    "aggregation by the reporting layer. Per-device certificates "
                    "are the only place reported kilograms attach to serial "
                    "numbers."
                ),
            ),
            L(
                standard=(
                    "The uncomfortable line in the report is the honest "
                    "one: the loss row. A filing that claims zero loss "
                    "invites the auditor to find it; a filing that states "
                    "4.5% lost as fines and slag, with the process it was "
                    "lost in, is credible precisely because it admits the "
                    "leak. Regulation is, in effect, mandating the loss "
                    "region onto everyone's lifecycle map — which is this "
                    "twin's argument arriving with penalties attached."
                ),
                novice=(
                    "The line in the report that is hardest to write is the honest "
                    "one: the row for what was lost. A report that claims nothing "
                    "was lost invites the auditor to go and find the loss. A report "
                    "that says 4.5% was lost, as dust too fine to sort and as waste "
                    "left in the furnace, and names the step where it was lost, is "
                    "believed because it admits the leak. In effect the rules are "
                    "forcing every company to draw the loss box on its own map. "
                    "That is the argument this twin makes, now with penalties "
                    "attached."
                ),
                expert=(
                    "The loss row is the credible one. Zero loss invites the "
                    "auditor to find it; 4.5% lost as fines and slag, with the "
                    "process named, is believed. Regulation is mandating the loss "
                    "region onto every lifecycle map."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="material-inputs",
                option_id="recycled-metals",
                qty=1,
                rationale=(
                    "Provenance starts at procurement: recovered-content "
                    "share stated per metal, not blended."
                ),
            ),
            UseCaseItem(
                category_id="reclamation",
                option_id="battery-reclamation",
                qty=1,
                rationale=(
                    "Battery-passport rules make cobalt and lithium "
                    "recovery the most scrutinized row in the filing."
                ),
            ),
            UseCaseItem(
                category_id="asset-recovery",
                option_id="secure-retirement",
                qty=1,
                rationale=(
                    "Certified outcomes per serial number are what let "
                    "reported kilograms survive an audit."
                ),
            ),
            UseCaseItem(
                category_id="lifecycle-reporting",
                option_id="sustainability-dashboard",
                qty=1,
                rationale=(
                    "Aggregates the ledger — including the loss row — "
                    "into the disclosure the regulator actually reads."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Ledger structure", value="Reused + reclaimed + lost = mass in"),
            Stat(label="Recycled input", value="Stated per material, not blended"),
            Stat(label="Loss row", value="Stated at 4.5% — not zero"),
            Stat(label="Audit anchor", value="Certificates per serial number"),
        ],
    ),
]
