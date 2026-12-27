"""Lifecycle map data: Dell's circular design, drawn as a loop.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized — favor a correct mental model over supply-chain accuracy
(project scope guardrail).

The drawing is organized to make a shape visible, and the shape is a
cycle. Every other map in this repo is a box, a rack, or a left-to-right
path; this one has no end. Materials feed manufacture at the top-left,
devices flow right into deployment, the service loop keeps them there,
and recovery at the bottom forks three ways: the inner return (refurbish,
back up to deployment — the short loop, and the better one), the outer
return (reclaim, back across to materials — the long loop), and the leak
(loss, bottom-left, with no outgoing edge, because that is what a leak
is). ``flows_to`` carries the directed edges; ``tests/test_anatomy.py``
walks them and pins the loop closed — recovery must reach both materials
and deployment, and only ``loss`` may be a terminus.

The loss region is not decoration. A lifecycle map that shows only the
virtuous paths is marketing; this one draws the leak at full size and the
trace measures it.
"""

from __future__ import annotations

from .leveling import L
from .models import LifecycleMap, LifecycleRegion, SourceLink, Stat

ANATOMY = LifecycleMap(
    id="circular-design",
    name="Dell circular design — the material loop",
    vendor="Dell Technologies",
    form_factor="A product lifecycle drawn as a closed loop with a measured leak",
    generation="Circular design + Asset Recovery Services",
    year=2026,
    width=100,
    height=70,
    overview=L(
        novice=(
            "This picture is different from every other map in this "
            "collection: it is a circle, not a machine. It follows the "
            "materials inside a batch of laptops — the metal, the "
            "plastic, the battery chemicals — through their whole life. "
            "Raw material (about a third of it already recycled from "
            "older products) goes into the factory, becomes laptops, and "
            "the laptops go out to people who use them. The loop on the "
            "right is repair: fixing a battery or a keyboard keeps a "
            "laptop in use for years longer, and that matters more than "
            "any recycling, because building a new laptop is by far the "
            "most wasteful step — avoiding a rebuild saves more than "
            "recovering one ever can. When the laptops are finally taken "
            "back, they are sorted three ways: the good ones are cleaned "
            "up and used again (the short arrow back), the broken ones "
            "are shredded so their metals can go into new products (the "
            "long arrow back to the start), and a small amount — drawn "
            "honestly in the bottom corner — is simply lost, as dust and "
            "scrap nobody can recover. That lost box has no arrow "
            "leaving it. It is the only dead end in the picture, and "
            "how small it is tells you how well the whole circle works."
        ),
        plain=(
            "A product lifecycle drawn as a loop instead of a line. "
            "Materials — roughly a third of them already recovered from "
            "earlier products — feed manufacture; manufacture feeds "
            "deployment; the service loop on the right keeps devices in "
            "use through repairs, which is the largest lever in the "
            "whole diagram, because manufacture is where most of a "
            "device's lifetime energy and emissions are spent and every "
            "repair defers repeating it. At take-back, recovery forks "
            "three ways: refurbished devices return to deployment (the "
            "short loop, preferred), reclaimed materials return to the "
            "materials pool (the long loop), and a measured remainder "
            "goes to loss — the one region with no exit, drawn "
            "deliberately, because a lifecycle map showing only the "
            "virtuous paths would be marketing. The trace keeps the "
            "books: reused plus reclaimed plus lost equals the mass "
            "that went in, exactly."
        ),
        standard=(
            "Dell's circular design, drawn as the loop it claims to be: "
            "materials (about a third recovered content on the first "
            "pass — recycled cobalt, copper, steel, and plastics) feed "
            "manufacture, manufacture feeds deployment, and the service "
            "loop returns repaired devices to use — the largest lever "
            "in the arithmetic, since manufacture dominates lifetime "
            "footprint and each repair defers an entire manufacturing "
            "cycle. Recovery forks three ways: refurbish rejoins "
            "deployment at the inner radius (reuse is strictly better "
            "than recycling), reclaim rejoins materials at the outer "
            "radius, and loss — the only region with no outgoing edge — "
            "takes the fraction that does not come back. The geometry "
            "is pinned by the tests: following the flow arrows from "
            "recovery must reach both materials and deployment, and "
            "only loss may be a terminus. This twin's sibling is "
            "DellIR7000 — its heat balance applied to matter: from "
            "recovery onward, reused + reclaimed + lost equals the "
            "cohort's mass exactly, and the nonzero loss is the honest "
            "measure of how circular the design actually is. The "
            "layout is a stylized mental model."
        ),
        technical=(
            "Material-flow graph for a device cohort: materials → "
            "manufacture → deployment, service loop for repair-driven "
            "life extension (the dominant term — embodied carbon "
            "concentrates in manufacture), recovery forking to "
            "refurbish (inner return, to deployment), reclaim (outer "
            "return, to materials), and loss (no outgoing edge — the "
            "only permitted terminus). Conservation invariant from "
            "recovery onward: reused + reclaimed + lost == input mass, "
            "no tolerance — the IR7000 heat balance applied to matter. "
            "Recycled input share is nonzero at step one and strictly "
            "higher on the second pass; the loss fraction, not the "
            "recycling rate, is the figure of merit."
        ),
        expert=(
            "Cohort mass-flow loop: materials→manufacture→deployment; "
            "service loop defers refresh (dominant lever); recovery "
            "forks refurbish→deployment, reclaim→materials, loss "
            "(sole terminus, no egress). Invariant: "
            "reused+reclaimed+lost == mass, exact, from recovery on. "
            "Recycled input >0 at t0, strictly higher on pass two. "
            "Figure of merit: the loss fraction."
        ),
    ),
    regions=[
        LifecycleRegion(
            id="materials", kind="materials", label="Materials pool",
            x=4, y=26, w=16, h=12,
            flows_to=["manufacture"],
            description=L(
                standard=(
                    "Where every cycle starts and where the outer return "
                    "delivers: aluminium, steel, copper, cobalt, lithium, "
                    "and plastics, part virgin and part recovered. Dell "
                    "reports more than 95 million pounds of recycled and "
                    "renewable material in its fiscal-2024 products (and 52 "
                    "million kilograms, about 17% of product content, on the "
                    "wider fiscal-2025 measure that also counts reduced-"
                    "carbon material) — a "
                    "real number worth stating precisely: recycled content "
                    "is easiest in steel and plastics, where recovery "
                    "chains are decades old, and hardest in the rare "
                    "elements that matter most. Recycled cobalt exists in "
                    "the pool because battery packs came back through the "
                    "reclaim path; it is the difficult, expensive fraction, "
                    "and it is the one the loop is really being judged on."
                ),
                novice=(
                    "This is where every trip round the loop begins, and where the "
                    "long way back ends. It is the stock of raw material that "
                    "devices are made from: aluminium, steel, copper, cobalt, "
                    "lithium and plastics. Part of it is new, dug or pumped out of "
                    "the ground, and part has been recovered from older products. "
                    "Dell reports more than 95 million pounds of recycled and "
                    "renewable material in the products it made in fiscal 2024. On "
                    "a wider measure for fiscal 2025, which also counts material "
                    "made with lower carbon emissions, the figure is 52 million "
                    "kilograms, about 17% of what its products contain. Read those "
                    "numbers with care. Recycled content is easiest to reach in "
                    "steel and plastics, which have been recycled for decades, and "
                    "hardest in the scarce elements that matter most. There is "
                    "recycled cobalt in this stock only because old batteries came "
                    "back through the reclaim path. Cobalt is the difficult and "
                    "costly part, and it is the part the loop should be judged on."
                ),
                expert=(
                    "Origin and terminus of the outer return: aluminium, steel, "
                    "copper, cobalt, lithium and plastics, part virgin, part "
                    "recovered. Dell reports 95M+ lb recycled and renewable content "
                    "in FY24 products (52M kg, about 17% of content, on the wider "
                    "FY25 measure). Easy in steel and plastics; recycled cobalt, "
                    "from reclaimed packs, is the fraction the loop is judged on."
                ),
            ),
        ),
        LifecycleRegion(
            id="manufacture", kind="manufacture", label="Manufacture",
            x=26, y=14, w=18, h=12,
            flows_to=["deployment"],
            description=L(
                standard=(
                    "Fabrication and assembly — and the expensive step, "
                    "which the trace marks with the longest dwell in the "
                    "loop. Most of a device's lifetime energy, water, and "
                    "emissions are committed here, before it computes "
                    "anything; the term for that is embodied carbon. This "
                    "region is why the service loop matters more than the "
                    "recycling paths: a repair that keeps a device in use "
                    "defers repeating this step entirely, while even "
                    "perfect reclamation only feeds it cheaper inputs. "
                    "Design decisions made here — screws instead of glue, "
                    "a battery that lifts out, simplified cabling — decide "
                    "what the recovery fork can do seven years later."
                ),
                novice=(
                    "This is the factory stage, where parts are made and put "
                    "together into finished devices. It is the costly step, and the "
                    "trace shows that by staying here longer than anywhere else in "
                    "the loop. Most of the energy, water and emissions a device "
                    "will ever be responsible for are spent here, before it has "
                    "done any work. That spending is called embodied carbon. It is "
                    "the reason the repair loop matters more than the recycling "
                    "paths. A repair that keeps a device in use means this step "
                    "does not have to happen again at all. Even perfect recycling "
                    "only gives this step cheaper material to start from. Choices "
                    "made here also decide what can be done with the device seven "
                    "years later: screws in place of glue, a battery that lifts "
                    "out, and simpler cabling."
                ),
                expert=(
                    "Fabrication and assembly, the longest dwell in the trace. "
                    "Embodied carbon is committed here. A repair defers this step "
                    "outright; perfect reclamation only feeds it cheaper inputs. "
                    "Screws over glue, a lift-out battery and simplified cabling "
                    "decide what the recovery fork can do seven years on."
                ),
            ),
        ),
        LifecycleRegion(
            id="packaging", kind="packaging", label="Packaging",
            x=26, y=2, w=16, h=9,
            flows_to=["manufacture", "deployment"],
            description=L(
                standard=(
                    "The solved corner: Dell reports about 97% of its "
                    "packaging (97.6%, its own analysis, June 2026) comes "
                    "from recycled or renewable material — cardboard, "
                    "moulded fibre, ocean-bound plastics. It feeds both "
                    "manufacture and the shipment out to deployment, and it "
                    "deserves its win stated at honest scale: packaging is "
                    "grams against a device's kilograms, and it is also the "
                    "easiest material class on Earth to recycle. Celebrate "
                    "it, and keep reading — the hard problems are all "
                    "inside the box, in the battery chemistry and the "
                    "board-level metals."
                ),
                novice=(
                    "Packaging is the part of the problem that is already solved. "
                    "Dell reports that about 97% of its packaging is made from "
                    "recycled or renewable material (97.6% by its own analysis, "
                    "June 2026). That means cardboard, moulded fibre, which is "
                    "pressed paper pulp shaped to hold the product, and plastic "
                    "collected before it can reach the sea. Packaging goes to the "
                    "factory and also travels out with the device to the customer. "
                    "The win is real, but keep it in proportion. Packaging weighs "
                    "grams and the device weighs kilograms, and cardboard is the "
                    "easiest material there is to recycle. The hard problems are "
                    "all inside the box, in the chemistry of the battery and the "
                    "metals on the circuit board."
                ),
                expert=(
                    "About 97% recycled or renewable (97.6%, Dell's own analysis, "
                    "June 2026): cardboard, moulded fibre, ocean-bound plastics. "
                    "Feeds manufacture and outbound shipment. Grams against the "
                    "device's kilograms, in the easiest material class to recycle; "
                    "the hard problems are battery chemistry and board-level "
                    "metals."
                ),
            ),
        ),
        LifecycleRegion(
            id="deployment", kind="deployment", label="Deployment",
            x=58, y=14, w=18, h=12,
            flows_to=["service", "recovery"],
            description=L(
                standard=(
                    "Devices in users' hands, doing the work they were "
                    "built for — the phase every other twin in this repo "
                    "treats as the destination. The client devices whose "
                    "afterlife this map traces are this repo's "
                    "DellProMaxPlus and DellAlienware twins; both of their "
                    "traces end with the machine running, and this map is "
                    "what their final states are the middle of. Two edges "
                    "leave here: down into the service loop (repair, and "
                    "back), and — eventually, for every device ever built — "
                    "into recovery. There is no edge labelled 'forever'."
                ),
                novice=(
                    "This is the time a device spends in someone's hands, doing the "
                    "work it was built for. Every other twin in this collection "
                    "treats this stage as the end of the story. The laptops and "
                    "desktops whose later life this map follows are the ones in the "
                    "DellProMaxPlus and DellAlienware twins. Both of those twins "
                    "finish with the machine up and running, and this map shows "
                    "what comes before and after that moment. Two arrows leave this "
                    "box. One goes down to the repair loop and comes back. The "
                    "other goes to recovery, and sooner or later every device ever "
                    "built takes it. There is no arrow marked 'forever'."
                ),
                expert=(
                    "Devices in service, the terminal state of every other twin; "
                    "the DellProMaxPlus and DellAlienware traces end in the middle "
                    "of this map. Two edges leave: the service loop and back, and "
                    "eventually recovery."
                ),
            ),
        ),
        LifecycleRegion(
            id="service", kind="service", label="Service & repair",
            x=80, y=30, w=16, h=12,
            flows_to=["deployment", "recovery"],
            description=L(
                standard=(
                    "The repair loop, and the largest lever in the diagram. "
                    "Customer-replaceable batteries, spare parts kept "
                    "available, repair tutorials and an AR (augmented "
                    "reality) repair assistant — none of it sentimental: a "
                    "300-gram battery swap defers replacing a two-kilogram "
                    "device, which defers another pass through manufacture, "
                    "the step that dominates the footprint. Service-life "
                    "extension beats recycling in the arithmetic every "
                    "time, and it is also the path that competes hardest "
                    "with the commercial incentive to sell new units — a "
                    "tension worth naming rather than smoothing over. "
                    "Devices that can no longer be economically repaired "
                    "exit downward, to recovery."
                ),
                novice=(
                    "This is the repair loop, and it does more good than anything "
                    "else in the picture. It includes batteries the owner can "
                    "change, spare parts that stay on sale, repair guides, and a "
                    "phone app that uses augmented reality (AR) to show the repair "
                    "steps on top of the real machine. The reason is plain "
                    "arithmetic. Changing a 300-gram battery saves replacing a "
                    "two-kilogram device, and that saves building a new one, which "
                    "is the step that causes most of the environmental cost. "
                    "Keeping a device in use longer beats recycling it every time. "
                    "It is also the path that works hardest against a supplier's "
                    "wish to sell new devices, and that conflict is better named "
                    "than hidden. A device that costs too much to repair leaves "
                    "through the bottom of this box and goes to recovery."
                ),
                expert=(
                    "The repair loop and the largest lever: customer-replaceable "
                    "batteries, held spares, tutorials and an AR assistant. A 300 g "
                    "battery swap defers a 2 kg device and a pass through "
                    "manufacture. Extension beats recycling and competes hardest "
                    "with new-unit sales. Uneconomic repairs exit to recovery."
                ),
            ),
        ),
        LifecycleRegion(
            id="recovery", kind="recovery", label="Asset recovery",
            x=58, y=48, w=18, h=12,
            flows_to=["refurbish", "reclaim", "loss"],
            description=L(
                standard=(
                    "Take-back: collection, inventory, and certified data "
                    "sanitization — a wipe certificate per drive, which is "
                    "the feature that makes enterprises hand hardware back "
                    "at all instead of shelving it in a store-room as a "
                    "data-breach precaution. Then triage, and the fork that "
                    "defines the whole map: refurbish for what can live "
                    "again (assessed first, deliberately), reclaim for what "
                    "can only be material, and loss for what neither path "
                    "can hold. Three edges leave this box, and the trace's "
                    "conservation invariant opens here: from this point on, "
                    "every kilogram is on exactly one of them."
                ),
                novice=(
                    "This is take-back. Old devices are collected and counted, and "
                    "every drive is wiped with a certificate to prove it. That "
                    "certificate is what persuades a company to hand its hardware "
                    "back at all. Without it, old laptops are locked in a "
                    "store-room in case the data on them leaks. After the wipe, "
                    "each device is checked and sent one of three ways, and this "
                    "three-way split is the centre of the whole map. Devices that "
                    "can work again go to refurbish, and that is always checked "
                    "first. Devices that are only worth their materials go to "
                    "reclaim. What neither path can keep goes to loss. From this "
                    "box onward the trace applies its main rule: every kilogram is "
                    "on exactly one of those three arrows."
                ),
                expert=(
                    "Take-back: collection, inventory, certified sanitization with "
                    "a certificate per drive, the feature that gets hardware "
                    "returned and not shelved. Then triage and the three-way fork: "
                    "refurbish (assessed first), reclaim, loss. The conservation "
                    "invariant opens here; every kilogram is on exactly one edge."
                ),
            ),
        ),
        LifecycleRegion(
            id="refurbish", kind="refurbish", label="Refurbish",
            x=48, y=30, w=14, h=10,
            flows_to=["deployment"],
            description=L(
                standard=(
                    "The inner return: devices retested, re-batteried, "
                    "regraded, and sold or redeployed whole. Drawn at the "
                    "shorter radius on purpose — reuse and recycling are "
                    "not the same thing, and reuse is strictly better, "
                    "because a refurbished device defers an entire "
                    "manufacturing cycle while shredded material only "
                    "discounts one. A device broken down for materials "
                    "that could have been refurbished is a loss even "
                    "though the mass balances, and the trace is tested to "
                    "attempt this path before the reclaim path. In this "
                    "cohort it carries the majority of the mass: 6,200 kg "
                    "of the ten tonnes goes back to work. That split is "
                    "illustrative, and it is the well-run case: across "
                    "everything Dell collected in fiscal 2025, the company "
                    "reports 89% recycled and 11% reused or resold."
                ),
                novice=(
                    "This is the short way back. Devices are tested again, given a "
                    "new battery, graded, and sold or put back to work whole. The "
                    "arrow is drawn shorter on purpose. Reusing a device and "
                    "recycling it are different things, and reuse is always better. "
                    "A refurbished device means a whole new device does not have to "
                    "be built. Shredded material only makes the next new device a "
                    "little cheaper to build. If a device that could have been "
                    "refurbished is broken down for its materials, something has "
                    "been lost even though the weights still add up, so the trace "
                    "is tested to try this path before the reclaim path. In this "
                    "batch most of the weight goes this way: 6,200 kg of the ten "
                    "tonnes goes back to work. That share is an example of a "
                    "well-run case. Across everything Dell collected in fiscal "
                    "2025, the company reports that 89% was recycled and 11% was "
                    "reused or resold."
                ),
                expert=(
                    "The inner return: retested, re-batteried, regraded, resold or "
                    "redeployed whole. Reuse defers a manufacturing cycle; shredded "
                    "material only discounts one, so the trace attempts this path "
                    "before reclaim. Here 6,200 kg of 10,000 (illustrative, the "
                    "well-run case); Dell's FY25 collection was 89% recycled, 11% "
                    "reused or resold."
                ),
            ),
        ),
        LifecycleRegion(
            id="reclaim", kind="reclaim", label="Reclaim",
            x=26, y=48, w=18, h=12,
            flows_to=["materials"],
            description=L(
                standard=(
                    "The outer return: shredding, magnetic and eddy-current "
                    "separation, precious-metal recovery from boards, and "
                    "hydrometallurgy — chemical leaching — to pull cobalt "
                    "and lithium back out of battery packs. It ends where "
                    "the map began, at the materials pool, which is what "
                    "makes the loop a loop. Honest yields vary wildly by "
                    "material: steel and aluminium come back at high "
                    "purity almost indefinitely, plastics downgrade a "
                    "little each pass, and the rare elements are recovered "
                    "at real cost in energy and chemistry. Reclamation is "
                    "the loop's safety net, not its engine — the engine is "
                    "the service loop above."
                ),
                novice=(
                    "This is the long way back. Devices that cannot be reused are "
                    "shredded. Magnets and a machine called an eddy-current "
                    "separator sort the metals, the precious metals are recovered "
                    "from the circuit boards, and the cobalt and lithium are "
                    "dissolved out of the batteries with chemicals, a process "
                    "called hydrometallurgy. The path ends where the map began, at "
                    "the materials pool, and that is what makes the picture a loop. "
                    "How much comes back depends heavily on the material. Steel and "
                    "aluminium come back clean almost without limit. Plastic gets a "
                    "little worse each time round. The scarce elements cost real "
                    "energy and chemicals to recover. Reclaiming materials is the "
                    "loop's safety net. The repair loop above is what does most of "
                    "the work."
                ),
                expert=(
                    "The outer return: shredding, magnetic and eddy-current "
                    "separation, precious-metal recovery from boards, "
                    "hydrometallurgy for cobalt and lithium, back to the materials "
                    "pool. Steel and aluminium return at high purity, plastics "
                    "downgrade, rare elements cost energy and chemistry. A safety "
                    "net; the service loop is the engine."
                ),
            ),
        ),
        LifecycleRegion(
            id="loss", kind="loss", label="Loss",
            x=4, y=52, w=14, h=10,
            flows_to=[],
            description=L(
                standard=(
                    "The leak, drawn at full size and given no exit — the "
                    "only region in this map with no outgoing edge, because "
                    "that is what a leak is. Shredder fines too small to "
                    "sort, mixed-plastic fractions no process wants, cobalt "
                    "left dissolved in slag, and everything in the cohort "
                    "that never came back at all. In this trace it is 450 "
                    "kg of 10,000 — 4.5% — and the number is the point: a "
                    "lifecycle map that omits this box is marketing, and a "
                    "vendor claiming zero here is not describing a supply "
                    "chain that exists. The loss fraction, not the "
                    "recycling rate, is the honest measure of how circular "
                    "the design actually is. The DellIR7000 twin meters "
                    "its heat for exactly the same reason."
                ),
                novice=(
                    "This is the leak. It is drawn at full size, and it is the only "
                    "box on the map with no arrow leaving it, because what leaks "
                    "out does not come back. It holds shredder dust too fine to "
                    "sort, mixed plastic that no process can use, cobalt left "
                    "behind in furnace waste, and every device from the batch that "
                    "was never handed back at all. In this trace the loss is 450 kg "
                    "out of 10,000 kg, or 4.5%, and that number is the point. A "
                    "lifecycle picture with no loss box is advertising. A supplier "
                    "that claims zero loss is not describing anything that really "
                    "exists. The share that is lost, and not the share that is "
                    "recycled, is the honest measure of how well the circle works. "
                    "The DellIR7000 twin measures its heat for the same reason."
                ),
                expert=(
                    "The sole terminus: shredder fines, unwanted mixed-plastic "
                    "fractions, cobalt left in slag, and unreturned units. 450 kg "
                    "of 10,000 (4.5%) in this trace. The loss fraction, not the "
                    "recycling rate, is the figure of merit, as heat is for the "
                    "DellIR7000 twin."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Shape", value="A loop with two returns and one measured leak"),
        Stat(label="Recycled & renewable input", value="95M+ lbs into FY24 products (Dell-reported)"),
        Stat(label="Packaging", value="~97% recycled or renewable material (Dell-reported)"),
        Stat(label="Largest lever", value="Service-life extension, not recycling"),
        Stat(label="Preferred return", value="Refurbish — reuse beats reclamation"),
        Stat(label="This cohort's leak", value="450 kg of 10,000 (4.5%) — stated, not hidden"),
        Stat(label="Conservation", value="Reused + reclaimed + lost = mass in, exactly"),
        Stat(label="Second-pass input", value="46% recovered vs 34% on the first pass"),
    ],
    photo=None,
    sources=[
        SourceLink(
            label="Dell — circular economy",
            url="https://www.dell.com/en-us/lp/dt/circular-economy",
        ),
        SourceLink(
            label="Dell blog — circular economy in action: leading the fight against e-waste",
            url="https://www.dell.com/en-us/blog/circular-economy-in-action-leading-the-fight-against-e-waste/",
        ),
        SourceLink(
            label="Dell blog — from vision to reality: circular design & AI PCs",
            url="https://www.dell.com/en-us/blog/from-vision-to-reality-circular-design-ai-pcs/",
        ),
        SourceLink(
            label="Dell — sustainable devices",
            url="https://www.dell.com/en-us/lp/dt/sustainable-devices",
        ),
        SourceLink(
            label="Dell blog — circular design gives e-waste a second life",
            url="https://www.dell.com/en-us/blog/circular-design-gives-e-waste-a-second-life/",
        ),
        SourceLink(
            label="Dell — FY25 impact by the numbers (sustainable materials, collection and reuse rates)",
            url="https://www.delltechnologies.com/asset/en-ie/solutions/business-solutions/briefs-summaries/dell-technologies-fy25-impact-by-the-numbers.pdf",
        ),
    ],
)
