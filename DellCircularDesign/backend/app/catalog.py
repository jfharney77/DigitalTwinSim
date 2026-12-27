"""Catalog data: the circular-design toolkit, as categories and options.

Not a bill of materials — the subject is a set of practices, so the
catalog lists them the way the CloudIQ twin lists capabilities. Each
category maps onto the lifecycle map via ``region_ids``, and each
``limits`` line carries the honest constraint rather than a spec-sheet
boast: recycled content is easiest where it matters least, refurbishment
competes with the incentive to sell new units, and the largest lever in
the whole loop is keeping devices in service longer — not recycling them.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="material-inputs",
        name="Material inputs",
        blurb=(
            "What goes into the pool: recovered metals and plastics "
            "alongside virgin material, plus bio-based alternatives."
        ),
        limits=(
            "Easiest in steel and plastics; hardest in the rare elements "
            "that matter most. 34% recycled input is not 34% of the cobalt."
        ),
        region_ids=["materials"],
        options=[
            CatalogOption(
                id="recycled-metals",
                name="Recycled cobalt, copper, steel & aluminium",
                summary=(
                    "Closed-loop metals recovered from returned hardware "
                    "and fed back into new products."
                ),
                details=L(
                    standard=(
                        "Closed-loop means "
                        + term(
                            "closed-loop (materials)",
                            "the material comes back from the same industry that used "
                            "it",
                        )
                        + ": chassis aluminium "
                        "smelted from recovered chassis, recycled cobalt "
                        "from take-back battery packs going into new cells. "
                        "The metals differ enormously in difficulty. Steel "
                        "and aluminium recycle nearly indefinitely at high "
                        "purity through infrastructure a century old; cobalt "
                        "requires hydrometallurgy — "
                        + term("hydrometallurgy", "chemical leaching of shredded battery material")
                        + " — and comes back at real "
                        "cost in energy and reagents. Dell reports more than "
                        "95 million pounds of recycled and renewable "
                        "material in its fiscal-2024 products; the "
                        "number is real, and most of its mass is the easy "
                        "fraction."
                    ),
                    novice=(
                        "Closed-loop means a material comes back from the same industry "
                        "that used it. The aluminium in a new laptop case is melted "
                        "down from old laptop cases, and the cobalt in a new battery "
                        "comes from batteries that customers handed back. Some metals "
                        "are far easier to recycle than others. Steel and aluminium can "
                        "be melted and reused almost without limit, in plants that have "
                        "existed for a century. Cobalt is much harder: the old battery "
                        "is shredded and the metal is dissolved out with chemicals, a "
                        "process called hydrometallurgy, and that costs real energy and "
                        "money. Dell reports more than 95 million pounds of recycled "
                        "and renewable material in the products it made in fiscal 2024. "
                        "That number is real, but most of that weight is the easy "
                        "metals, not the hard ones."
                    ),
                    expert=(
                        "Closed-loop recovery: chassis aluminium from recovered "
                        "chassis, cobalt from take-back packs into new cells. Steel and "
                        "aluminium recycle near-indefinitely at high purity; cobalt "
                        "needs hydrometallurgy at real energy and reagent cost. Dell "
                        "reports 95M+ lb of recycled and renewable material in FY24 "
                        "products, most of it the easy fraction by mass."
                    ),
                ),
            ),
            CatalogOption(
                id="recycled-plastics",
                name="Post-consumer & reclaimed plastics",
                summary=(
                    "Recycled plastics, including reclaimed and "
                    "ocean-bound streams, in enclosures and components."
                ),
                details=L(
                    standard=(
                        "Post-consumer recycled plastic — material that has "
                        "already been a product once — displaces virgin "
                        "polymer in bezels, fan housings, and enclosure "
                        "parts. The honest caveat is that plastics "
                        "downgrade: each melt shortens the polymer chains, "
                        "so recycled resin tends to move down-market rather "
                        "than around in a true circle. That makes plastic "
                        "recycling a ramp with a few turns, not a loop — "
                        "useful, and not the same claim as closed-loop "
                        "aluminium."
                    ),
                    novice=(
                        "Post-consumer recycled plastic is plastic that has already "
                        "been a product once, such as a bottle or an old computer case. "
                        "It replaces brand-new plastic in parts like the frame around "
                        "the screen, the fan housings and pieces of the case. There is "
                        "a catch. Plastic is made of long chains of molecules, and "
                        "every time it is melted the chains get shorter and the plastic "
                        "gets weaker. So recycled plastic usually ends up in a cheaper "
                        "kind of product each time instead of going round in a true "
                        "circle. Plastic recycling is useful, but it is a slope with a "
                        "few turns, not a loop. It is not the same claim as aluminium, "
                        "which really can go round again."
                    ),
                    expert=(
                        "PCR resin displaces virgin polymer in bezels, fan housings and "
                        "enclosure parts. Each melt shortens the chains, so resin "
                        "cascades down-market: a ramp, not a loop, and not the "
                        "closed-loop aluminium claim."
                    ),
                ),
            ),
            CatalogOption(
                id="bio-based",
                name="Bio-based & renewable alternatives",
                summary=(
                    "Renewable inputs — bio-based rubber, tree-based "
                    "fibres, reclaimed carbon fiber — where chemistry allows."
                ),
                details=L(
                    standard=(
                        "Some fractions can be swapped from fossil to "
                        "renewable feedstock outright: bio-based rubber in "
                        "keyboard feet, tree-based fibre composites, "
                        "reclaimed carbon fiber from aerospace scrap in "
                        "lids. These substitutions are genuinely good and "
                        "genuinely small — grams per device — and they do "
                        "not touch the battery or the board, where the "
                        "material problems that decide the loop's fate "
                        "actually live."
                    ),
                    novice=(
                        "Some parts can be made from renewable material instead of "
                        "oil-based material. The rubber feet under a keyboard can be "
                        "bio-based, some panels use fibre that comes from trees, and "
                        "laptop lids can use carbon fibre left over as scrap from the "
                        "aerospace industry. These swaps are good, and they are small: "
                        "a few grams in each device. They do not change the battery or "
                        "the circuit board, and those are the two parts where the hard "
                        "material problems are."
                    ),
                    expert=(
                        "Fossil-to-renewable swaps where chemistry allows: bio-based "
                        "rubber feet, tree-fibre composites, reclaimed aerospace carbon "
                        "fiber in lids. Grams per device, and nothing in the battery or "
                        "the board."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="packaging",
        name="Packaging",
        blurb=(
            "The solved corner: about 97% of packaging from recycled or "
            "renewable material."
        ),
        limits=(
            "Grams against the device's kilograms. Recycled cardboard "
            "does not offset a virgin cobalt supply chain."
        ),
        region_ids=["packaging"],
        options=[
            CatalogOption(
                id="fibre-packaging",
                name="Recycled & moulded-fibre packaging",
                summary=(
                    "Cardboard and moulded fibre cushions from recycled "
                    "and renewable sources."
                ),
                details=L(
                    standard=(
                        "Packaging is where circular targets get hit first "
                        "and hardest, because cardboard and moulded fibre "
                        "are the easiest material class on Earth to recycle "
                        "and the recovery chain already exists in every "
                        "city. Dell's ~97% recycled-or-renewable packaging "
                        "figure is credible for exactly that reason. The "
                        "win is real; its scale should be stated honestly — "
                        "a few hundred grams per shipped device, gone from "
                        "the ledger within weeks of delivery."
                    ),
                    novice=(
                        "Packaging is the first place a company reaches its recycling "
                        "targets. Cardboard and moulded fibre, the pressed paper pulp "
                        "that holds a product in its box, are the easiest materials "
                        "there are to recycle, and every city already collects them. "
                        "That is why Dell's figure of about 97% recycled or renewable "
                        "packaging is believable. The win is real, but it is small next "
                        "to the device itself: a few hundred grams of packaging for "
                        "each device shipped, and it has left the picture within weeks "
                        "of delivery."
                    ),
                    expert=(
                        "Cardboard and moulded fibre: the easiest material class to "
                        "recycle, with a recovery chain in every city, hence the "
                        "credible ~97% figure. Scale: a few hundred grams per device, "
                        "off the ledger within weeks."
                    ),
                ),
            ),
            CatalogOption(
                id="multipack",
                name="Multipack & reduced shipping material",
                summary=(
                    "Bulk packing for fleet orders — less material per "
                    "device and denser freight."
                ),
                details=(
                    "For an enterprise taking 5,000 units, single-boxing "
                    "is waste with extra steps. Multipack ships devices "
                    "in shared cartons, cutting packaging mass per "
                    "device and improving pallet density, which quietly "
                    "reduces freight emissions too. It is the rare "
                    "circular measure that also saves the buyer money "
                    "with no trade-off to name."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="design-for-repair",
        name="Design for repair",
        blurb=(
            "Decisions made at the CAD stage — screws not glue, modular "
            "parts — that decide what recovery can do seven years later."
        ),
        limits=(
            "Repairability trades against thinness and water resistance, "
            "and against the incentive to sell replacement units."
        ),
        region_ids=["manufacture", "service"],
        options=[
            CatalogOption(
                id="replaceable-battery",
                name="Customer-replaceable battery",
                summary=(
                    "A pack that lifts out with a screwdriver instead of "
                    "a heat gun."
                ),
                details=L(
                    standard=(
                        "The battery is the component that ages fastest and "
                        "the one most likely to end a laptop's life, so "
                        "whether it is screwed or glued in is arguably the "
                        "single most consequential circular-design decision "
                        "in the product. A customer-replaceable pack turns "
                        "end-of-life at year four into a ten-minute service "
                        "event — a 300-gram part deferring a two-kilogram "
                        "replacement and the manufacturing run behind it. "
                        "The trade is real: glued packs allow thinner "
                        "chassis, and thin sells."
                    ),
                    novice=(
                        "The battery wears out faster than any other part of a laptop, "
                        "and a worn battery is the most common reason a laptop is "
                        "thrown away. So whether the battery is held in with screws or "
                        "with glue may be the most important decision in the whole "
                        "design. If the owner can lift the battery out with a "
                        "screwdriver, a laptop that would have been finished after four "
                        "years gets a ten-minute repair instead. A part that weighs 300 "
                        "grams saves replacing a machine that weighs two kilograms, and "
                        "saves building that replacement in a factory. There is a real "
                        "cost to this choice: gluing the battery in lets the laptop be "
                        "thinner, and thin laptops sell well."
                    ),
                    expert=(
                        "The fastest-ageing part and the usual end-of-life trigger. A "
                        "screwed-in pack makes year-four retirement a ten-minute swap: "
                        "300 g defers a 2 kg replacement and its manufacturing run. "
                        "Glued packs buy thinness."
                    ),
                ),
            ),
            CatalogOption(
                id="modular-design",
                name="Modular, simplified internals",
                summary=(
                    "Standard screws, simplified cabling, and modular "
                    "keyboards, fans, and ports."
                ),
                details=L(
                    standard=(
                        "Modularity is what makes the second and third "
                        "repairs economic, not just the first: a keyboard "
                        "that swaps without removing the mainboard, fans on "
                        "connectors rather than solder, USB-C ports on "
                        "daughterboards. It also speeds refurbishment at "
                        "end of life — triage time per device is a direct "
                        "cost in the recovery fork, and simplified "
                        "internals are why the refurbish path can carry "
                        "most of the cohort's mass profitably."
                    ),
                    novice=(
                        "Modular means the laptop is built from separate pieces that "
                        "come out one at a time. The keyboard can be swapped without "
                        "taking out the main circuit board. The fans plug in instead of "
                        "being soldered on. The USB-C ports sit on their own small "
                        "boards. This makes the second and third repair in a laptop's "
                        "life cheap enough to be worth doing, not only the first. It "
                        "also helps at the end of the laptop's life. People who "
                        "refurbish returned laptops are paid for by how quickly they "
                        "can check and fix each one, and simple insides are what let "
                        "most of a returned batch be refurbished at a profit."
                    ),
                    expert=(
                        "Keyboard swaps without pulling the mainboard, fans on "
                        "connectors, USB-C on daughterboards: repairs two and three "
                        "stay economic. Triage time per device is a direct cost in the "
                        "recovery fork, so simplified internals let the refurbish path "
                        "carry most of the cohort's mass."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="repair-support",
        name="Repair support",
        blurb=(
            "Spare parts, tutorials, and an AR repair assistant — the "
            "infrastructure that turns repairability into repairs."
        ),
        limits=(
            "A replaceable part with no spare-part supply or guide is a "
            "brochure feature. Support has to outlive the sales cycle."
        ),
        region_ids=["service"],
        options=[
            CatalogOption(
                id="spare-parts",
                name="Spare parts availability",
                summary=(
                    "Batteries, keyboards, fans, and boards stocked for "
                    "years after the product ships."
                ),
                details=L(
                    standard=(
                        "Design-for-repair is only half the transaction; "
                        "the other half is a battery still being orderable "
                        "in year six. Parts availability is a warehouse "
                        "commitment with real carrying cost, and it is "
                        "where repair programs quietly die when the "
                        "commercial pressure to sell new units wins. An "
                        "enterprise buyer evaluating circular claims "
                        "should ask for the parts-availability window in "
                        "writing before asking anything else."
                    ),
                    novice=(
                        "A laptop that is easy to repair is only half of what is "
                        "needed. The other half is being able to order a new battery "
                        "for it six years after it was sold. Keeping parts in stock "
                        "means paying for warehouse space for years, and this is where "
                        "repair programmes often fade away, because a company would "
                        "rather sell a new laptop than a spare part. A business that is "
                        "judging a supplier's circular claims should first ask, in "
                        "writing, how many years the parts will stay available."
                    ),
                    expert=(
                        "Repairability needs a battery orderable in year six. Parts "
                        "availability is a warehouse commitment with carrying cost, and "
                        "where repair programs lose to new-unit sales. Ask for the "
                        "availability window in writing first."
                    ),
                ),
            ),
            CatalogOption(
                id="ar-assistant",
                name="AR repair assistant & tutorials",
                summary=(
                    "Guided repair — augmented-reality overlays and "
                    "step-by-step tutorials for common procedures."
                ),
                details=L(
                    standard=(
                        "An AR (augmented reality) assistant overlays the "
                        "procedure on the actual device through a phone "
                        "camera — which screws, in which order, with which "
                        "part — turning a battery or keyboard swap into "
                        "something IT technicians and confident users do "
                        "at a desk rather than a depot. The point is "
                        "throughput: a repair that needs a mail-in program "
                        "gets skipped, and a skipped repair is an early "
                        "retirement."
                    ),
                    novice=(
                        "AR stands for augmented reality. You point a phone camera at "
                        "the laptop and the screen shows the repair steps drawn on top "
                        "of the real machine: which screws to take out, in what order, "
                        "and which part to change. With that help, swapping a battery "
                        "or a keyboard is something an IT technician or a confident "
                        "owner can do at a desk, without posting the laptop to a repair "
                        "centre. That matters because a repair that needs the laptop to "
                        "be mailed away often does not happen at all, and a laptop that "
                        "is not repaired is retired early."
                    ),
                    expert=(
                        "AR overlays the procedure on the device through a phone "
                        "camera, moving battery and keyboard swaps from depot to desk. "
                        "The point is throughput: a mail-in repair gets skipped, and a "
                        "skipped repair is an early retirement."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="life-extension",
        name="Service-life extension",
        blurb=(
            "The largest lever in the loop: every extra year of service "
            "defers a pass through manufacture."
        ),
        limits=(
            "Competes directly with the incentive to sell new units — "
            "and, eventually, with real performance and security limits."
        ),
        region_ids=["service", "deployment"],
        options=[
            CatalogOption(
                id="fleet-refresh-deferral",
                name="Refresh deferral program",
                summary=(
                    "Mid-life battery and part refresh instead of "
                    "whole-fleet replacement at year four."
                ),
                details=L(
                    standard=(
                        "The standard corporate refresh cycle — replace "
                        "everything at 3–4 years — is timed to the fade of "
                        "a non-replaceable battery. A mid-life refresh "
                        "(battery, maybe SSD and keyboard) stretches the "
                        "same fleet toward seven years, and the arithmetic "
                        "dominates everything else in this catalog: "
                        "manufacture is where the footprint lives, and "
                        "deferring it beats any recovery rate. The honest "
                        "counterweights are OS support windows, security "
                        "baselines, and users' patience with ageing "
                        "hardware — service life ends when any one of "
                        "those does, not when the chassis wears out."
                    ),
                    novice=(
                        "Most companies replace all their laptops every three or four "
                        "years. That timing matches how long a battery lasts when it "
                        "cannot be replaced. A mid-life refresh changes the battery, "
                        "and perhaps the storage drive and the keyboard, and keeps the "
                        "same laptops working for about seven years. This matters more "
                        "than anything else in this catalog. Most of a laptop's "
                        "environmental cost comes from building it, so putting off "
                        "building a new one does more good than any amount of "
                        "recycling. There are honest limits. The operating system stops "
                        "getting updates, security rules tighten, and people lose "
                        "patience with an old machine. A laptop's working life ends "
                        "when any one of those runs out, not when the case wears out."
                    ),
                    expert=(
                        "The 3-4 year refresh tracks the fade of a non-replaceable "
                        "battery. A mid-life battery, SSD and keyboard refresh "
                        "stretches the fleet toward seven years, and deferring "
                        "manufacture beats any recovery rate. Limits: OS support "
                        "windows, security baselines, user patience."
                    ),
                ),
            ),
            CatalogOption(
                id="upgrade-in-place",
                name="Upgrade in place",
                summary=(
                    "RAM, storage, and battery upgrades that raise a "
                    "deployed fleet's ceiling."
                ),
                details=L(
                    standard=(
                        "Where memory and storage are socketed rather than "
                        "soldered, a deployed device's working ceiling can "
                        "be raised for a fraction of replacement cost — "
                        "16 GB to 32 GB is often the difference between "
                        "'unusably slow' and two more years of service. "
                        "Soldered RAM, the industry's default in thin "
                        "designs, closes this door at purchase time; a "
                        "buyer who wants it open has to choose it on the "
                        "order form, not at year four."
                    ),
                    novice=(
                        "In some laptops the memory and the storage drive plug into "
                        "sockets, so they can be taken out and replaced with bigger "
                        "ones. That lets a laptop already in use be made faster for a "
                        "small part of the price of a new one. Going from 16 GB of "
                        "memory to 32 GB is often the difference between a machine that "
                        "is too slow to use and one that lasts two more years. Many "
                        "thin laptops have their memory soldered to the board, which "
                        "means it can never be changed. A buyer who wants to be able to "
                        "upgrade later has to choose a model with sockets when "
                        "ordering. By year four it is too late."
                    ),
                    expert=(
                        "Socketed memory and storage raise a deployed device's ceiling "
                        "for a fraction of replacement cost; 16 GB to 32 GB is often "
                        "two more years. Soldered RAM closes the option at purchase."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="asset-recovery",
        name="Asset Recovery Services",
        blurb=(
            "Certified take-back: collection, inventory, data "
            "sanitization with a certificate per device, and residual value back."
        ),
        limits=(
            "Only collects what customers actually return — drawers and "
            "store-rooms full of retired laptops are the leak this "
            "service exists to plug."
        ),
        region_ids=["recovery"],
        options=[
            CatalogOption(
                id="secure-retirement",
                name="Secure retirement & data sanitization",
                summary=(
                    "Cryptographic erasure with a per-device "
                    "certificate, or physical destruction where policy demands."
                ),
                details=L(
                    standard=(
                        "The reason enterprises hoard retired hardware is "
                        "not sentiment, it is data: the residual risk on "
                        "5,000 used drives outweighs any resale value "
                        "unless erasure is provable. Asset recovery leads "
                        "with certified sanitization — cryptographic "
                        "erasure logged per serial number, with physical "
                        "destruction as the fallback for drives that fail "
                        "to verify — because the certificate is what "
                        "converts a compliance problem into a returnable "
                        "asset. Everything else in the recovery fork "
                        "depends on this step happening first."
                    ),
                    novice=(
                        "Companies keep their old laptops in cupboards for one main "
                        "reason: the data still on the drives. The risk that "
                        "information leaks from 5,000 used drives is worth more than "
                        "anything the old laptops could be sold for, unless the company "
                        "can prove every drive was wiped. So the take-back service "
                        "starts with a certified wipe. Each drive is erased by "
                        "destroying the key that unlocks its encrypted contents, and "
                        "the result is recorded against that laptop's serial number. A "
                        "drive that cannot be confirmed as wiped is physically "
                        "destroyed. The certificate is what turns an old laptop from a "
                        "risk into something that can safely be handed back. Nothing "
                        "else in the recovery process can start until this step is "
                        "done."
                    ),
                    expert=(
                        "Hoarding is a data-risk decision. Recovery leads with "
                        "cryptographic erasure logged per serial, physical destruction "
                        "for drives that fail to verify. The certificate turns a "
                        "compliance problem into a returnable asset and gates the rest "
                        "of the fork."
                    ),
                ),
            ),
            CatalogOption(
                id="residual-value",
                name="Residual value return",
                summary=(
                    "Resale value of refurbishable units credited back "
                    "against the next purchase."
                ),
                details=L(
                    standard=(
                        "A three-to-seven-year-old business laptop is not "
                        "waste; it is inventory with a market price, and "
                        "asset recovery audits, grades, and resells the "
                        "working fraction, returning the value to the "
                        "customer. This is the mechanism that aligns the "
                        "incentives: take-back happens at scale when it "
                        "pays, not when it is virtuous. It is also, "
                        "candidly, in tension with new-unit sales — a "
                        "healthy secondary market is a competitor the "
                        "vendor chose to host."
                    ),
                    novice=(
                        "A business laptop that is three to seven years old is not "
                        "rubbish. It is stock that someone will pay for. The recovery "
                        "service checks each returned laptop, gives it a grade, sells "
                        "the ones that still work, and pays the money back to the "
                        "customer. This payment is what makes take-back happen in large "
                        "numbers: companies return hardware when it pays them to, not "
                        "because it is the right thing to do. It also works against the "
                        "supplier's own business of selling new laptops, because every "
                        "good second-hand laptop competes with a new one."
                    ),
                    expert=(
                        "A 3-7 year old business laptop has a market price. Recovery "
                        "audits, grades and resells the working fraction and credits "
                        "the customer, which is what makes take-back scale. It is also "
                        "a secondary market competing with new-unit sales."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="refurbishment",
        name="Refurbishment & second life",
        blurb=(
            "The inner return: devices retested, re-batteried, regraded, "
            "and redeployed whole."
        ),
        limits=(
            "Only worth doing while the resale market wants the model — "
            "refurbishment value decays with every CPU generation."
        ),
        region_ids=["refurbish", "deployment"],
        options=[
            CatalogOption(
                id="refurb-redeploy",
                name="Refurbish & redeploy",
                summary=(
                    "Recovered units returned to the customer's own "
                    "fleet for lighter roles."
                ),
                details=L(
                    standard=(
                        "The shortest loop of all: a device too slow for "
                        "engineering is still ample for a kiosk, a "
                        "conference room, or a spare pool. Internal "
                        "redeployment skips the resale market entirely — "
                        "no freight, no regrading margin — and keeps the "
                        "asset under the same security baseline. Its limit "
                        "is appetite: most estates can absorb a fraction "
                        "of a retiring cohort in lighter roles, not the "
                        "majority."
                    ),
                    novice=(
                        "This is the shortest path a laptop can take back into use. A "
                        "machine that is too slow for an engineer is still more than "
                        "enough to run a sign-in screen at a front desk, to sit in a "
                        "meeting room, or to wait on a shelf as a spare. Giving it a "
                        "new job inside the same company means it is never sold, never "
                        "shipped and never re-graded by a reseller, and it stays under "
                        "the company's own security rules. The limit is how many such "
                        "jobs there are. Most companies can reuse a small part of a "
                        "retiring batch this way, not most of it."
                    ),
                    expert=(
                        "Internal redeployment to kiosks, conference rooms and spare "
                        "pools: no freight, no regrading margin, same security "
                        "baseline. Limited by appetite; an estate absorbs a fraction of "
                        "a retiring cohort, not the majority."
                    ),
                ),
            ),
            CatalogOption(
                id="refurb-resale",
                name="Certified refurbished resale",
                summary=(
                    "Graded, warrantied second-life units sold into the "
                    "secondary market."
                ),
                details=L(
                    standard=(
                        "The majority path for refurbishable units: tested, "
                        "re-batteried, cosmetically graded, and sold with a "
                        "short warranty into markets where a three-year-old "
                        "business laptop is exactly the right product at "
                        "exactly the right price. Every unit sold here "
                        "defers a manufacturing cycle somewhere — usually "
                        "of a cheaper, worse device — which is why reuse "
                        "beats reclamation in the arithmetic even before "
                        "counting the embodied carbon."
                    ),
                    novice=(
                        "This is where most laptops that can be refurbished end up. "
                        "Each one is tested, given a new battery, graded on how worn it "
                        "looks, and sold with a short warranty. There are many buyers "
                        "for whom a three-year-old business laptop at a lower price is "
                        "the right machine. Every laptop sold this way means one fewer "
                        "new laptop has to be built somewhere, and the one not built is "
                        "usually cheaper and worse. That is why reusing a whole laptop "
                        "does more good than breaking it down for its materials."
                    ),
                    expert=(
                        "The majority path: tested, re-batteried, graded, sold with a "
                        "short warranty. Each sale defers a manufacturing cycle "
                        "elsewhere, usually of a cheaper device, so reuse beats "
                        "reclamation before embodied carbon is counted."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="reclamation",
        name="Materials reclamation",
        blurb=(
            "The outer return: shredding, separation, smelting, and "
            "hydrometallurgy, back to the materials pool."
        ),
        limits=(
            "Yields vary by material: metals return at high purity, "
            "plastics downgrade, and some mass is lost as fines and slag "
            "every pass — the leak is a property of the process."
        ),
        region_ids=["reclaim", "materials", "loss"],
        options=[
            CatalogOption(
                id="metal-recovery",
                name="Metal recovery & closed-loop smelting",
                summary=(
                    "Steel, aluminium, copper, and board-level precious "
                    "metals separated and returned to production."
                ),
                details=L(
                    standard=(
                        "Shredded material passes magnets for steel, "
                        "eddy-current separators for aluminium, and "
                        "smelters that recover copper, gold, and palladium "
                        "from board fractions. The metals are reclamation's "
                        "success story — recoverable at high purity, "
                        "repeatedly. They are also where the leak is "
                        "measured: shredder fines too small to sort and "
                        "metal left in slag are physical properties of the "
                        "process, and any accounting that reports 100% "
                        "recovery has stopped counting somewhere."
                    ),
                    novice=(
                        "Laptops that cannot be reused are shredded, and the pieces are "
                        "sorted. Magnets pull out the steel. A machine called an "
                        "eddy-current separator uses a spinning magnetic field to throw "
                        "the aluminium off the belt. The pieces of circuit board go to "
                        "a smelter, a furnace that recovers the copper, gold and "
                        "palladium. Metals are what recycling does best: they come back "
                        "clean, and they can come back again and again. Metals are also "
                        "where the losses can be measured. Some shredded dust is too "
                        "fine to sort, and some metal stays behind in the waste left in "
                        "the furnace. Those losses are part of the process, so any "
                        "report that claims 100% recovery has stopped counting "
                        "somewhere."
                    ),
                    expert=(
                        "Magnets for steel, eddy-current separation for aluminium, "
                        "smelting for copper, gold and palladium from board fractions. "
                        "High purity, repeatable. Fines too small to sort and metal "
                        "left in slag are process properties; a 100% claim has stopped "
                        "counting."
                    ),
                ),
            ),
            CatalogOption(
                id="battery-reclamation",
                name="Battery reclamation",
                summary=(
                    "Cobalt and lithium recovered from packs by "
                    "hydrometallurgy and returned to cell production."
                ),
                details=L(
                    standard=(
                        "Battery packs are removed before shredding — a "
                        "fire risk otherwise — and processed separately: "
                        "discharged, dismantled, and leached "
                        "hydrometallurgically to recover cobalt, lithium, "
                        "and nickel. This is the hardest and most "
                        "important corner of reclamation, because these "
                        "are the elements with the ugliest virgin supply "
                        "chains, and the recovered fraction of them — not "
                        "the recycled steel — is the number that decides "
                        "whether 'recycled cobalt in new batteries' is a "
                        "supply chain or a press release."
                    ),
                    novice=(
                        "Batteries are taken out before a laptop is shredded, because a "
                        "battery in a shredder can catch fire. They are handled on "
                        "their own. Each pack is drained of charge and taken apart, and "
                        "the cobalt, lithium and nickel are dissolved out with "
                        "chemicals, the process called hydrometallurgy. This is the "
                        "hardest part of recycling and the most important one, because "
                        "mining these metals new does the most harm. How much of them "
                        "is actually recovered, and not how much steel is recycled, "
                        "decides whether 'recycled cobalt in new batteries' describes a "
                        "working supply of material or only a slogan."
                    ),
                    expert=(
                        "Packs come out before shredding (fire risk), then discharge, "
                        "dismantling and hydrometallurgical leaching for cobalt, "
                        "lithium and nickel. The recovered fraction of these elements, "
                        "not recycled steel, is the number that tests the "
                        "recycled-cobalt claim."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="lifecycle-reporting",
        name="Lifecycle reporting",
        blurb=(
            "Provenance, per-product carbon footprint data, and "
            "end-of-life outcome reporting for the estate."
        ),
        limits=(
            "A report is evidence, not an outcome — reported kilograms "
            "still have to balance against collected ones."
        ),
        region_ids=["recovery", "materials"],
        options=[
            CatalogOption(
                id="pcf-data",
                name="Product carbon footprint data",
                summary=(
                    "Published per-model estimates of lifetime and "
                    "embodied emissions."
                ),
                details=L(
                    standard=(
                        "Product carbon footprint (PCF) documents estimate "
                        "a model's lifetime emissions and — the useful part "
                        "— how they split between manufacture and use. For "
                        "client devices the manufacture share dominates, "
                        "which is the datum that justifies every repair "
                        "and deferral decision upstream of it. PCFs are "
                        "estimates built on factors and assumptions; they "
                        "are for comparing options and sizing levers, not "
                        "for auditing grams."
                    ),
                    novice=(
                        "A product carbon footprint, or PCF, is "
                        + term(
                            "product carbon footprint",
                            "a published estimate of the greenhouse-gas emissions one "
                            "model of device causes over its whole life",
                        )
                        + ". The useful part is how that total is split "
                        "between building the device and using it. For laptops and "
                        "desktops, building the device is the larger share. That one "
                        "fact is the reason repairing a device and keeping it longer do "
                        "so much good. A PCF is an estimate built on averages and "
                        "assumptions. Use it to compare choices and to see which "
                        "decision matters most, not to count exact grams."
                    ),
                    expert=(
                        "PCF documents estimate lifetime emissions and the "
                        "manufacture-versus-use split. For client devices manufacture "
                        "dominates, which justifies every repair and deferral upstream. "
                        "Estimates on factors and assumptions: for sizing levers, not "
                        "auditing grams."
                    ),
                ),
            ),
            CatalogOption(
                id="sustainability-dashboard",
                name="Sustainability dashboard & outcome reports",
                summary=(
                    "Fleet-level telemetry: energy, estimated "
                    "emissions, and certified end-of-life outcomes."
                ),
                details=L(
                    standard=(
                        "The reporting layer aggregates what the estate "
                        "actually did — energy drawn, refresh cycles, "
                        "devices returned, kilograms refurbished versus "
                        "reclaimed, sanitization certificates — into the "
                        "evidence regulators and CSRD-style disclosure "
                        "regimes increasingly demand. It is the same "
                        "telemetry-to-insight shape as this repo's "
                        "DellCloudIQ twin, pointed at material instead of "
                        "failures; and like all telemetry it is only as "
                        "honest as the leak it is willing to print."
                    ),
                    novice=(
                        "The reporting layer gathers up what a company's equipment "
                        "actually did: how much electricity it drew, how often it was "
                        "replaced, how many devices were handed back, how many "
                        "kilograms were refurbished and how many were broken down for "
                        "materials, and the wipe certificates. Regulators increasingly "
                        "ask for this evidence, for example under the European "
                        "sustainability reporting rules known as CSRD. It works the "
                        "same way as this collection's DellCloudIQ twin, which turns "
                        "measurements into findings, except that it follows material "
                        "instead of failures. Like any report built from measurements, "
                        "it is only as honest as the losses it is willing to show."
                    ),
                    expert=(
                        "Aggregates energy, refresh cycles, returns, kilograms "
                        "refurbished versus reclaimed and sanitization certificates "
                        "into evidence for CSRD-style disclosure. Same "
                        "telemetry-to-insight shape as the DellCloudIQ twin, pointed at "
                        "material; only as honest as the leak it prints."
                    ),
                ),
            ),
        ],
    ),
]
