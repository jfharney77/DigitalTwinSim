"""Catalog: the parts of NVIDIA Omniverse and OpenUSD as they stand in
late 2026, as backend data.

Written for a technically skilled reader new to the product: layer,
opinion, stage, sublayer, reference, composition arc, Kit, Nucleus and
blueprint are spelled out on first use. Categories map to the map regions
in ``anatomy.py`` via ``region_ids``, and ``tests/test_catalog.py``
enforces that every id resolves.

The ordering makes the argument. The scene description and its composition
rules come first, because they are the part that does not change when
NVIDIA reorganizes the product around it, and the last category lists what
has been renamed or retired. Statements about status are NVIDIA's own, as
read in November 2026; the README and VERIFICATION.md list which pages
were opened and how. Library versions are those on GitHub on 27 November
2026.
"""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="scene-description",
        name="Scene description: OpenUSD",
        blurb=(
            "The open format everything else reads. Not an NVIDIA product, "
            "and the reason the rest can be swapped."
        ),
        limits="Layers in .usda (text), .usdc (binary) or .usdz (package)",
        region_ids=["stage", "layer-root", "layer-asset"],
        options=[
            CatalogOption(
                id="usd-layers",
                name="Layers, prims and opinions",
                summary=(
                    "A scene is many files; each file states values; the "
                    "scene is what you get when they are combined."
                ),
                details=(
                    "A layer is one file. It contains prims, the named "
                    "objects of a scene arranged in a tree of paths such as "
                    "/Cell/Robot, and for each prim it may state attribute "
                    "values. A stated value is an opinion. A stage is the "
                    "scene obtained by opening one layer, the root layer, "
                    "and following everything it lists and references. "
                    "Nothing in this description is specific to NVIDIA: "
                    "OpenUSD was written at Pixar for film production and "
                    "released as open source in 2016."
                ),
            ),
            CatalogOption(
                id="usd-formats",
                name="File formats: usda, usdc, usdz",
                summary=(
                    "Human-readable text, compact binary, and a single-file "
                    "package, all holding the same data model."
                ),
                details=(
                    "A .usda file is text and can be read and compared line "
                    "by line. A .usdc file is binary and loads faster. A "
                    ".usdz file is an uncompressed archive bundling layers "
                    "and textures for delivery. A .usd extension may be "
                    "either text or binary. The three are encodings of one "
                    "data model, so a layer stack can mix them freely, and "
                    "a tool that reads one reads all. That is why this "
                    "twin's conversion counter treats them as one format."
                ),
            ),
            CatalogOption(
                id="aousd-spec",
                name="AOUSD Core Specification 1.0 and 1.1",
                summary=(
                    "The written standard for OpenUSD's data model and "
                    "composition, announced 17 December 2025; version 1.1.0 "
                    "followed on 13 August 2026."
                ),
                details=(
                    "The Alliance for OpenUSD (AOUSD) is a Linux Foundation "
                    "body whose members include Pixar, Adobe, Apple, "
                    "Autodesk and NVIDIA. Until its Core Specification "
                    "1.0, OpenUSD was defined by Pixar's source code. The "
                    "specification gives independent implementations "
                    "something to conform to. The document published for "
                    "the 1.0 announcement is numbered 1.0.1 and dated 12 "
                    "December 2025; version 1.1.0, dated 13 August 2026, is "
                    "the current one and says it correlates with OpenUSD "
                    "v25.08. Its composition chapter gives the strength "
                    "order as LIVERPS and states that local opinions are "
                    "stronger than those arriving across an arc, and that "
                    "of two arcs of one type the one authored deeper in "
                    "namespace is stronger. This twin's resolver was "
                    "checked against that text. The specification does not "
                    "define layer muting."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="composition",
        name="Composition arcs",
        blurb=(
            "The ways one layer brings another in, and the fixed order "
            "that settles disagreements between them."
        ),
        limits=(
            "LIVERPS: Local, Inherits, Variant sets, rElocates, References, "
            "Payloads, Specializes"
        ),
        region_ids=["resolver", "layer-review", "layer-sim", "layer-layout", "layer-asset"],
        options=[
            CatalogOption(
                id="sublayers",
                name="Sublayers (the L in LIVERPS)",
                summary=(
                    "A root layer lists other layers; together they are one "
                    "stack, and earlier in the list is stronger."
                ),
                details=(
                    "Sublayering stacks whole files over the same "
                    "namespace: /Cell/Robot in one sublayer is the same "
                    "prim as /Cell/Robot in another. NVIDIA's Learn OpenUSD "
                    "material describes the list as gathered depth-first, "
                    "the root layer strongest. Every opinion in the stack "
                    "is 'local', the strongest class. It is the arc for "
                    "several departments working on one scene, and the one "
                    "this twin's trace turns on. Modelled in the engine."
                ),
            ),
            CatalogOption(
                id="references",
                name="References (the R)",
                summary=(
                    "A prim points at a prim in another layer and is "
                    "composed from it, with paths translated."
                ),
                details=(
                    "Referencing brings one asset into a scene, possibly "
                    "many times, without copying it. The target's paths "
                    "are rewritten into the referencing prim's namespace, "
                    "and its opinions are weaker than every local one, so "
                    "the scene can override the asset and the asset cannot "
                    "override the scene. A reference written on a prim "
                    "itself is stronger than one inherited from a parent "
                    "prim; the OpenUSD glossary and the AOUSD "
                    "specification both say so, and the engine follows "
                    "them. Modelled in the engine, with one "
                    "simplification stated there: reference lists are "
                    "explicit lists, without OpenUSD's prepend, append "
                    "and delete operations, so a stronger layer's list "
                    "replaces a weaker layer's."
                ),
            ),
            CatalogOption(
                id="other-arcs",
                name="Inherits, variant sets, relocates, payloads, specializes",
                summary=(
                    "The rest of the ordering. Real, widely used, and not "
                    "modelled by this twin."
                ),
                details=(
                    "Inherits lets many prims take opinions from a shared "
                    "class prim. Variant sets hold named alternatives, such "
                    "as three grippers, of which one is selected. Payloads "
                    "are references that can be left unloaded to keep a "
                    "large scene openable. Specializes is a weaker, "
                    "fallback form of inheritance. Relocates, a newer arc "
                    "that moves a prim to a different path, is why the "
                    "acronym is now LIVERPS where older material says "
                    "LIVRPS. This twin's resolver "
                    "implements none of these and says so; the factory "
                    "cell in the trace uses none of them."
                ),
            ),
            CatalogOption(
                id="muting",
                name="Layer muting",
                summary=(
                    "A stage is told to compose as if one layer were "
                    "absent; the file is untouched."
                ),
                details=(
                    "Muting is not a composition arc. It is a call on an "
                    "open stage. OpenUSD's API documentation says muted "
                    "layers 'are ignored by the stage; they do not "
                    "participate in value resolution or composition', and "
                    "that the root layer cannot be muted. NVIDIA's Learn "
                    "OpenUSD adds that muting 'is not recorded in any "
                    "layer, it is not saved'. Because it "
                    "changes no file, it is the cleanest demonstration that "
                    "an overridden value was never destroyed. Modelled in "
                    "the engine. One difference matters in Omniverse "
                    "itself: Kit's layer extension documents a 'global' "
                    "muteness scope in which mute states are saved in the "
                    "root layer's customLayerData and synchronized in a "
                    "live session. With that scope on, muting writes the "
                    "root layer's file. The twin's trace models the "
                    "unsaved, 'local' kind. The AOUSD Core Specification "
                    "does not define muting; it is a feature of the "
                    "OpenUSD software."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="authoring",
        name="Getting data into USD",
        blurb=(
            "The one place a conversion does happen: on the way in, from "
            "a tool's own format."
        ),
        limits="Native USD export from the application, or an NVIDIA connector",
        region_ids=["tool-cad", "tool-layout", "tool-sim", "tool-review"],
        options=[
            CatalogOption(
                id="native-export",
                name="Native USD export",
                summary=(
                    "The authoring application writes USD itself. NVIDIA's "
                    "current recommendation."
                ),
                details=(
                    "Many design, CAD and content tools now read and write "
                    "USD directly. NVIDIA's legacy-tools page recommends "
                    "using the USD support that application publishers "
                    "ship. The export is still a conversion from the "
                    "tool's native model, and it is lossy in the ways any "
                    "such export is: CAD surfaces usually become triangle "
                    "meshes, and features without a USD equivalent are "
                    "dropped or carried as custom data. That description "
                    "is this twin's, not a quotation; NVIDIA's developer "
                    "page now lists a BReps project for carrying exact CAD "
                    "geometry in OpenUSD. This twin counts that export "
                    "once per write and does not count it as zero."
                ),
            ),
            CatalogOption(
                id="nvidia-connectors",
                name="NVIDIA-built connectors",
                summary=(
                    "Plug-ins NVIDIA wrote for third-party applications; "
                    "many are now in maintenance mode."
                ),
                details=(
                    "Connectors were NVIDIA's original bridge from tools "
                    "such as 3ds Max, Maya, Revit, Rhino, Creo, SketchUp "
                    "and Unreal Engine into Omniverse. NVIDIA's "
                    "legacy-tools page says many are in maintenance mode "
                    "and distributes the NVIDIA-developed ones through its "
                    "NGC catalog. Third-party extensions are no longer "
                    "supported by NVIDIA and come from their own vendors."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="app-framework",
        name="Application framework: Omniverse Kit",
        blurb=(
            "The SDK for building a complete OpenUSD application with a "
            "viewport and a user interface."
        ),
        limits="Kit SDK plus templates; distributed on GitHub and NGC",
        region_ids=["runtime", "tool-layout", "tool-review"],
        options=[
            CatalogOption(
                id="kit-sdk",
                name="Omniverse Kit SDK",
                summary=(
                    "A framework of extensions for building USD "
                    "applications; still the route for a new full "
                    "application."
                ),
                details=(
                    "Kit is the toolkit the Omniverse applications "
                    "themselves are built from: a small core plus "
                    "extensions for rendering, physics, user interface and "
                    "USD editing. NVIDIA's April 2026 post positions it for "
                    "developers building new, feature-rich applications "
                    "that need interactive viewports and windowing, and "
                    "positions the libraries for adding capabilities to "
                    "applications that already exist. Since the Launcher "
                    "was deprecated, Kit is obtained from GitHub or NGC."
                ),
            ),
            CatalogOption(
                id="kit-app-template",
                name="Kit App Template: USD Composer and USD Explorer",
                summary=(
                    "Source templates from which the former ready-made "
                    "applications are now built."
                ),
                details=(
                    "USD Composer, for assembling and editing scenes, and "
                    "USD Explorer, for reviewing large ones, used to be "
                    "installed as finished applications from the Omniverse "
                    "Launcher. NVIDIA's legacy-tools page says both remain "
                    "available as templates in the Kit App Template "
                    "repository, to be built by the user. The layout tool "
                    "and the review tool in this twin's story are "
                    "applications of that kind."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="libraries",
        name="Omniverse libraries",
        blurb=(
            "The runtime's pieces, published separately so an existing "
            "application can adopt one without adopting Kit."
        ),
        limits=(
            "C APIs with Python bindings; all still 0.x pre-releases on "
            "27 November 2026"
        ),
        region_ids=["runtime", "stage"],
        options=[
            CatalogOption(
                id="ovrtx",
                name="ovrtx",
                summary=(
                    "RTX rendering and sensor simulation as a library, "
                    "usable without a user interface."
                ),
                details=(
                    "NVIDIA describes ovrtx as high-fidelity RTX rendering, "
                    "including path tracing and simulated sensors such as "
                    "cameras and lidar, for use inside existing "
                    "applications and on headless servers. NVIDIA's 8 "
                    "April 2026 post lists it as early access on GitHub, "
                    "warns that early-access interfaces may change between "
                    "releases, and says a production release is planned for "
                    "later in 2026. That had not happened by 27 November "
                    "2026: the newest release on GitHub is 0.7.0 (14 "
                    "November 2026), marked pre-release, and the "
                    "repository's README says ovrtx 'is currently "
                    "pre-release software'. The library is under NVIDIA's "
                    "proprietary software licence, not an open-source one."
                ),
            ),
            CatalogOption(
                id="ovphysx",
                name="ovphysx",
                summary=(
                    "Physics simulation that reads USD directly, built on "
                    "the PhysX SDK."
                ),
                details=(
                    "NVIDIA describes ovphysx as lightweight, hardware-"
                    "accelerated, USD-native physics for robot training and "
                    "real-time control loops, and its developer page calls "
                    "it open source. It is the kind of consumer the "
                    "simulation layer in this twin's trace is written for. "
                    "Early access in April 2026, by NVIDIA's account. On 27 "
                    "November 2026 the newest release is 0.8.0 (13 November "
                    "2026) and its README still says 'ovphysx is a "
                    "pre-release software and not yet mature'. The source "
                    "is Apache 2.0 inside NVIDIA's PhysX repository; the "
                    "pre-built packages carry NVIDIA's Omniverse licence."
                ),
            ),
            CatalogOption(
                id="ovstage",
                name="ovstage",
                summary=(
                    "A shared scene data layer at run time, which NVIDIA "
                    "describes as GPU-capable."
                ),
                details=(
                    "Listed on NVIDIA's Omniverse developer page as a "
                    "shared, GPU-capable scene data layer. It is the "
                    "run-time form of what this twin calls the composed "
                    "stage: the place a renderer and a physics engine both "
                    "read from. NVIDIA's page gives no status label for "
                    "it. Its GitHub repository, created in July 2026, "
                    "shows 0.4.0 (13 November 2026) marked pre-release, "
                    "under NVIDIA's proprietary licence. The ovrtx README "
                    "says ovrtx loads its scene through ovstage."
                ),
            ),
            CatalogOption(
                id="other-libraries",
                name="ovnewton, ovui, ovstream",
                summary=(
                    "Further libraries NVIDIA lists: Newton physics from "
                    "USD, a Python UI library, and frame streaming."
                ),
                details=(
                    "NVIDIA's developer page lists ovnewton, an open-source "
                    "wrapper that builds a Newton physics model from USD; "
                    "ovui, a Python library for tool and review "
                    "interfaces; and ovstream, which streams rendered "
                    "frames, audio and input to remote clients. The page "
                    "gives no status or version for them. On GitHub on 27 "
                    "November 2026 they stand at ovnewton 0.3.0, ovui 0.3.1 "
                    "and ovstream 0.5.7."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage and collaboration",
        blurb=(
            "Where the layer files live. Composition does not care, "
            "which is why this layer of the product could change."
        ),
        limits="A Nucleus server, object storage through ovstorage, or plain files",
        region_ids=["storage"],
        options=[
            CatalogOption(
                id="nucleus-enterprise",
                name="Enterprise Nucleus Server",
                summary=(
                    "NVIDIA's USD file server with change notification; "
                    "the surviving edition of Nucleus."
                ),
                details=(
                    "Nucleus stores USD files and notifies connected "
                    "applications when one changes, which is what makes "
                    "live editing between applications work. NVIDIA's "
                    "legacy-tools page says Enterprise Nucleus Server is "
                    "available from the NGC catalog, free for testing and "
                    "development and requiring an enterprise license for "
                    "production, and that Omniverse Live Sync runs through "
                    "it. NVIDIA has not, in the pages this twin read, "
                    "stated a long-term plan for Nucleus; a developer-forum "
                    "question asking for one is a user's question, not an "
                    "answer."
                ),
            ),
            CatalogOption(
                id="ovstorage",
                name="ovstorage",
                summary=(
                    "A library that reaches layers in existing stores "
                    "through one interface."
                ),
                details=(
                    "NVIDIA's April 2026 post describes ovstorage as a "
                    "storage layer connecting existing storage and "
                    "product-data-management systems to Omniverse through "
                    "an API, with the stated goal of 'avoiding costly "
                    "manual data migrations', and names S3 and Azure as "
                    "back ends. Early access on NGC at that date. It has "
                    "since been published on GitHub, where release 0.4.0 "
                    "(15 October 2026) describes itself as a preview whose "
                    "interfaces may change before 1.0, and includes a "
                    "plug-in that lets ordinary OpenUSD calls open and save "
                    "stages in remote stores. The April post "
                    "does not mention Nucleus, and this twin does not "
                    "claim that ovstorage replaces it."
                ),
            ),
            CatalogOption(
                id="plain-files",
                name="Plain files",
                summary=(
                    "A shared folder or a version-control repository. "
                    "Enough for composition; no live notification."
                ),
                details=(
                    "Nothing about composition needs a server. The five "
                    "layers in this twin's trace could sit in a folder or "
                    "a git repository, each with its own history and its "
                    "own write permissions. Per-file ownership is what "
                    "makes the 'nobody edits anybody's file' counter "
                    "enforceable by an ordinary access-control list. What "
                    "is lost without a server is being told when someone "
                    "else's layer changes."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cloud",
        name="Cloud delivery",
        blurb=(
            "Running the runtime somewhere else and streaming the result."
        ),
        limits=(
            "Omniverse on DGX Cloud (documentation last updated March 2026); "
            "the 2024 Cloud APIs' status is unverified"
        ),
        region_ids=["runtime"],
        options=[
            CatalogOption(
                id="dgx-cloud",
                name="Omniverse on DGX Cloud",
                summary=(
                    "NVIDIA's hosted way to run and stream Kit applications."
                ),
                details=(
                    "An editor's note on an NVIDIA blog post says that 'as "
                    "of July 24, 2025, NVIDIA Omniverse on cloud is being "
                    "offered as a part of NVIDIA DGX Cloud'. NVIDIA's "
                    "documentation describes Omniverse on DGX Cloud as 'a "
                    "fully managed platform' for streaming Kit "
                    "applications to a browser, first released in August "
                    "2025. Its status in late 2026 is unclear: the newest "
                    "release note is February 2026, the pages read were "
                    "last updated on 4 March 2026, and on 27 November 2026 "
                    "NVIDIA's product page for it redirects to the general "
                    "Omniverse page. NVIDIA has published no retirement "
                    "notice that this twin found. Separately, a January "
                    "2026 press report citing The Information says NVIDIA "
                    "ended the earlier 'Omniverse Cloud' service in August "
                    "2025; NVIDIA has not confirmed that in anything read "
                    "here."
                ),
            ),
            CatalogOption(
                id="cloud-apis",
                name="Omniverse Cloud APIs (announced March 2024)",
                summary=(
                    "Five hosted APIs for rendering, writing, querying and "
                    "watching USD. Current status not verified."
                ),
                details=(
                    "On 18 March 2024, at its GTC conference, NVIDIA "
                    "announced five Omniverse Cloud APIs: USD Render, USD "
                    "Write, USD Query, USD Notify and Omniverse Channel, "
                    "'available first on Microsoft Azure'. NVIDIA's "
                    "current Omniverse developer page does not mention "
                    "them, the address of the old Omniverse Cloud page now "
                    "leads to DGX Cloud, and this twin found no NVIDIA "
                    "statement that they were renamed or withdrawn. Treat "
                    "their status as unknown "
                    "and check with NVIDIA before planning around them."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="blueprints",
        name="Blueprints",
        blurb=(
            "Reference workflows NVIDIA publishes: a worked example of "
            "the parts assembled for one job."
        ),
        limits="Reference implementations, not products",
        region_ids=["stage", "runtime"],
        options=[
            CatalogOption(
                id="mega",
                name="Mega: multi-robot fleet simulation",
                summary=(
                    "A reference workflow for testing fleets of robots in "
                    "a facility's digital twin."
                ),
                details=(
                    "Listed on NVIDIA's Omniverse developer page as 'Mega "
                    "Multi-Robot Fleet Simulation'. The idea is to run "
                    "many robots' software against one simulated facility "
                    "before deploying to the real one. The facility is a "
                    "composed stage of the kind this twin draws, at a much "
                    "larger scale."
                ),
            ),
            CatalogOption(
                id="dsx",
                name="DSX: gigawatt-scale AI factories",
                summary=(
                    "A reference workflow for designing and operating very "
                    "large AI data centres as digital twins."
                ),
                details=(
                    "Listed on NVIDIA's developer page as 'DSX "
                    "Gigawatt-Scale AI Factories', and named in NVIDIA's "
                    "April 2026 post as a user of the Omniverse libraries. "
                    "This repository's PhysicsAIFactory and compose/ apps "
                    "approach the same subject from the physics side."
                ),
            ),
            CatalogOption(
                id="other-blueprints",
                name="GR00T-Mimic and interactive fluid simulation",
                summary=(
                    "Two more listed blueprints: synthetic robot "
                    "manipulation data, and a real-time fluid digital twin."
                ),
                details=(
                    "NVIDIA's page lists 'GR00T-Mimic Synthetic Robot "
                    "Manipulation', which generates training motions for "
                    "robots, and 'Digital Twin for Interactive Fluid "
                    "Simulation'. Both are reference code to adapt, as all "
                    "blueprints are."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="robotics",
        name="Simulation applications",
        blurb=(
            "The best-known application built on the stack, and the "
            "direction it is moving."
        ),
        limits="Isaac Sim and Isaac Lab",
        region_ids=["tool-sim", "runtime"],
        options=[
            CatalogOption(
                id="isaac-sim",
                name="NVIDIA Isaac Sim",
                summary=(
                    "A robot simulator built on Kit, which NVIDIA lists as "
                    "open source."
                ),
                details=(
                    "Isaac Sim simulates robots, their sensors and their "
                    "surroundings from USD scenes. NVIDIA's legacy-tools "
                    "page lists it as open source and still available "
                    "after the Launcher's deprecation. A simulation tool "
                    "of this kind is what writes the sim.usda layer in "
                    "this twin's trace."
                ),
            ),
            CatalogOption(
                id="isaac-lab",
                name="Isaac Lab",
                summary=(
                    "A robot-learning framework that NVIDIA says is moving "
                    "from Kit to the libraries."
                ),
                details=(
                    "NVIDIA's April 2026 post says Isaac Lab is "
                    "transitioning from the Kit framework to a modular "
                    "architecture built on ovphysx and ovrtx. It is the "
                    "clearest sign of the product's direction: the scene "
                    "description stays, and the runtime above it is being "
                    "cut into smaller pieces."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="retired",
        name="Renamed or retired",
        blurb=(
            "What older Omniverse material refers to that you can no "
            "longer install."
        ),
        limits="Deprecated 1 October 2025, per NVIDIA's legacy-tools page",
        region_ids=["storage", "runtime"],
        options=[
            CatalogOption(
                id="launcher",
                name="Omniverse Launcher",
                summary=(
                    "The desktop installer and app store. Deprecated 1 "
                    "October 2025."
                ),
                details=(
                    "The Launcher was how most people first met Omniverse: "
                    "one program that installed the applications, "
                    "connectors and a local Nucleus. NVIDIA's legacy-tools "
                    "page says it was deprecated on 1 October 2025, that "
                    "its installers can no longer be downloaded, and that "
                    "the same applies to the IT-managed enterprise "
                    "edition. The page also states that "
                    "Omniverse is not going away."
                ),
            ),
            CatalogOption(
                id="nucleus-workstation",
                name="Nucleus Workstation, Cache and Navigator",
                summary=(
                    "The single-user Nucleus and its helpers. Deprecated "
                    "or end-of-life."
                ),
                details=(
                    "Nucleus Workstation shipped inside the Launcher and "
                    "was deprecated with it; an existing installation "
                    "keeps running and cannot be reinstalled. NVIDIA "
                    "describes no direct migration and points to "
                    "Enterprise Nucleus Server. Nucleus Cache and Nucleus "
                    "Navigator are listed as end-of-life."
                ),
            ),
            CatalogOption(
                id="eol-apps",
                name="End-of-life applications",
                summary=(
                    "Create XR, Code, USD Presenter, Machinima and others "
                    "are no longer supported."
                ),
                details=(
                    "NVIDIA's page lists as end-of-life Omniverse Create "
                    "XR, Code, Kaolin, Machinima, Marbles RTX, Showroom, "
                    "USD Presenter and Drive, among others. USD files "
                    "written by any of them still open anywhere USD does, "
                    "which is the practical value of the application "
                    "layer being separable from the scene description."
                ),
            ),
        ],
    ),
]
