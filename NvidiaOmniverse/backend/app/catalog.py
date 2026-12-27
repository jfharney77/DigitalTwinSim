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

from twinkit.glossary import term

from .leveling import L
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
                details=L(
                    standard=(
                        "A layer is one file. It contains prims, the named objects "
                        "of a scene arranged in a tree of paths such as "
                        "/Cell/Robot, and for each prim it may state attribute "
                        "values. A stated value is an opinion. A stage is "
                        + term(
                            "stage (OpenUSD)",
                            "the scene obtained by opening one layer, the root "
                            "layer, and following everything it lists and "
                            "references"
                        )
                        + ". Nothing in this description is specific to NVIDIA: "
                        "OpenUSD was written at Pixar for film production and "
                        "released as open source in 2016."
                    ),
                    novice=(
                        "A 3D scene in OpenUSD is not kept in one file. It is "
                        "built from several files called layers. A layer holds "
                        "the scene's named objects, which are called prims and "
                        "are arranged in a tree with addresses such as "
                        "/Cell/Robot. For any prim, a layer may state values for "
                        "its properties, such as its position or its speed limit. "
                        "A value stated in a layer is called an opinion, because "
                        "another layer may state a different one. A stage is the "
                        "finished scene you get by opening one layer, the root "
                        "layer, and following everything it lists and points to. "
                        "None of this belongs to NVIDIA. OpenUSD was written at "
                        "the film studio Pixar for making films, and was released "
                        "for anyone to use in 2016."
                    ),
                    expert=(
                        "A layer is a file of prims (a path tree such as "
                        "/Cell/Robot) and attribute opinions. A stage is what "
                        "composing from a root layer yields. Not NVIDIA's: "
                        "OpenUSD came from Pixar, open source since 2016."
                    ),
                ),
            ),
            CatalogOption(
                id="usd-formats",
                name="File formats: usda, usdc, usdz",
                summary=(
                    "Human-readable text, compact binary, and a single-file "
                    "package, all holding the same data model."
                ),
                details=L(
                    standard=(
                        "A .usda file is text and can be read and compared line "
                        "by line. A .usdc file is binary and loads faster. A "
                        ".usdz file is an uncompressed archive bundling layers "
                        "and textures for delivery. A .usd extension may be "
                        "either text or binary. The three are encodings of one "
                        "data model, so a layer stack can mix them freely, and "
                        "a tool that reads one reads all. That is why this "
                        "twin's conversion counter treats them as one format."
                    ),
                    novice=(
                        "OpenUSD files come in a few forms, told apart by the "
                        "ending of the file name. A .usda file is plain text. A "
                        "person can read it, and two versions can be compared "
                        "line by line. A .usdc file is in a compact form that "
                        "only programs can read, and it loads faster. A .usdz "
                        "file is a bundle that packs layers and their images into "
                        "one file for handing over to someone. A file ending in "
                        ".usd may be either the text kind or the compact kind. "
                        "All of them store the same kind of information in "
                        "different packaging. So a scene can mix them freely, and "
                        "a program that reads one reads them all. That is why "
                        "this twin's count of conversions treats them as one "
                        "format."
                    ),
                    expert=(
                        "usda is text, usdc binary, usdz an uncompressed package "
                        "of layers and textures, and .usd either text or binary. "
                        "One data model in three encodings, freely mixed in a "
                        "layer stack, which is why the conversion counter treats "
                        "them as one format."
                    ),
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
                details=L(
                    standard=(
                        "Sublayering stacks whole files over the same "
                        "namespace: /Cell/Robot in one sublayer is the same "
                        "prim as /Cell/Robot in another. NVIDIA's Learn OpenUSD "
                        "material describes the list as gathered depth-first, "
                        "the root layer strongest. Every opinion in the stack "
                        "is 'local', the strongest class. It is the arc for "
                        "several departments working on one scene, and the one "
                        "this twin's trace turns on. Modelled in the engine."
                    ),
                    novice=(
                        "The simplest way to combine layers is to stack them. One "
                        "layer, the root, carries a list of other layers. All of "
                        "them describe the same scene, so /Cell/Robot in one is "
                        "the same object as /Cell/Robot in another. When two "
                        "layers disagree about a value, the one earlier in the "
                        "list wins, and the root layer beats them all. NVIDIA's "
                        "Learn OpenUSD teaching material describes the list as "
                        "gathered depth-first with the root layer strongest. "
                        "Every value stated anywhere in the stack belongs to the "
                        "strongest class of opinion, called local. Stacking is "
                        "the method to use when several departments work on one "
                        "scene. It is the one this twin's trace depends on, and "
                        "the twin's engine models it."
                    ),
                    expert=(
                        "Sublayers stack whole files over one namespace; earlier "
                        "in the list is stronger and the root strongest (gathered "
                        "depth-first, per NVIDIA's Learn OpenUSD). Every opinion "
                        "in the stack is local, the strongest class. The "
                        "multi-department arc, the one the trace turns on. "
                        "Modelled."
                    ),
                ),
            ),
            CatalogOption(
                id="references",
                name="References (the R)",
                summary=(
                    "A prim points at a prim in another layer and is "
                    "composed from it, with paths translated."
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "A reference lets a scene use an object that is kept in "
                        "another file, such as a robot, without copying it. The "
                        "same file can be used many times over. The object's "
                        "addresses are rewritten to fit the place it is brought "
                        "into. Values that arrive through a reference are weaker "
                        "than any value stated in the scene's own stack of "
                        "layers. So the scene can change things about the robot, "
                        "and the robot's file cannot change things about the "
                        "scene. One finer rule: a reference written on an object "
                        "itself is stronger than one that comes down to it from "
                        "the object that contains it. The OpenUSD glossary and "
                        "the AOUSD specification both say so, and the twin's "
                        "engine follows them. The engine models references with "
                        "one simplification, which it states. Its lists of "
                        "references are plain lists, without OpenUSD's operations "
                        "for adding to the front or back of a list or deleting "
                        "from it. A stronger layer's list therefore replaces a "
                        "weaker layer's."
                    ),
                    expert=(
                        "A reference composes a prim from another layer without "
                        "copying, with path translation, and its opinions are "
                        "weaker than every local one. A reference on the prim "
                        "itself beats one inherited from a parent (OpenUSD "
                        "glossary, AOUSD specification). Modelled, with one "
                        "stated simplification: explicit reference lists without "
                        "prepend, append or delete, so a stronger list replaces a "
                        "weaker one."
                    ),
                ),
            ),
            CatalogOption(
                id="variants-payloads",
                name="Variant sets and payloads (the V and the P)",
                summary=(
                    "Named alternatives with one selected, and references "
                    "that can be left unloaded."
                ),
                details=L(
                    standard=(
                        "A variant set holds named alternatives on a prim, "
                        "such as a standard and a collaborative mode, and the "
                        "selection is itself an opinion, settled by strength. "
                        "A variant is weaker than every local opinion of the "
                        "layer stack that authored the set, so selecting one "
                        "does not override a value stated directly. A payload "
                        "is a reference, weaker than references, that a stage "
                        "may leave unloaded. Unloading removes its prims and "
                        "their opinions and writes no file. Both are modelled "
                        "in the engine and shown in the variants-and-payloads "
                        "scenario. Not modelled: arcs or selections authored "
                        "inside a variant."
                    ),
                    novice=(
                        "A variant set is a list of named choices kept on an "
                        "object, such as a fast mode and a careful mode for a "
                        "robot, of which one is picked. The pick is a "
                        "statement like any other, and the stronger file's "
                        "pick wins. Picking a mode does not beat a value that "
                        "the same file states directly on the object. A "
                        "payload is a link to more of the scene that can be "
                        "left unopened, to keep a large scene quick. Leaving "
                        "it unopened removes what only it said, and changes no "
                        "file. The twin's variants-and-payloads scenario shows "
                        "both."
                    ),
                    expert=(
                        "V: named variants, selection resolved "
                        "strongest-first; weaker than the authoring stack's "
                        "local opinions. P: deferrable reference, weaker than "
                        "R; unload is stage state. Both modelled; arcs and "
                        "selections inside variants are not."
                    ),
                ),
            ),
            CatalogOption(
                id="other-arcs",
                name="Inherits, relocates, specializes",
                summary=(
                    "The rest of the ordering. Inherits and specializes are "
                    "modelled and have a scenario; relocates is not."
                ),
                details=L(
                    standard=(
                        "Inherits lets many prims take opinions from a shared "
                        "class prim: weaker than a prim's own local opinions, "
                        "stronger than anything a reference brings, and "
                        "applied again in every layer stack that references "
                        "the asset. Specializes reaches as far and is the "
                        "weakest arc of all, a default that shows only where "
                        "nothing else has an opinion. Both are modelled in "
                        "the engine and shown in the "
                        "inherits-and-specializes scenario. Relocates, a "
                        "newer arc that moves a prim to a different path, is "
                        "why the acronym is now LIVERPS where older material "
                        "says LIVRPS. This twin's resolver does not implement "
                        "it."
                    ),
                    novice=(
                        "OpenUSD has three more ways of combining layers. "
                        "Inherits lets many objects take values from one "
                        "shared pattern, so that one statement about the "
                        "pattern reaches all of them. A statement made "
                        "directly about one object still beats it. "
                        "Specializes is the fall-back form: the pattern's "
                        "value is used only where nobody else has said "
                        "anything. The twin's scenario called One rule for "
                        "every robot shows both. Relocates is a newer one "
                        "that moves an object to a different address. It is "
                        "the reason the memory aid for the order of strength "
                        "is now spelled LIVERPS, where older material says "
                        "LIVRPS. This twin's engine does not carry out "
                        "relocates, and says so."
                    ),
                    expert=(
                        "Modelled: inherits (L > I > R, implied across "
                        "references) and specializes (globally weakest). Not "
                        "modelled: relocates, the newer arc behind LIVERPS "
                        "replacing LIVRPS."
                    ),
                ),
            ),
            CatalogOption(
                id="muting",
                name="Layer muting",
                summary=(
                    term(
                        "layer muting (OpenUSD)",
                        "A stage is told to compose as if one layer were absent; "
                        "the file is untouched."
                    )
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "Muting means telling an open scene to behave as if one "
                        "of its layers were not there. The file itself is not "
                        "touched. It is not one of the ways of combining layers. "
                        "It is an instruction given to a scene that is already "
                        "open. OpenUSD's documentation for programmers says muted "
                        "layers 'are ignored by the stage; they do not "
                        "participate in value resolution or composition', and "
                        "that the root layer cannot be muted. NVIDIA's Learn "
                        "OpenUSD adds that muting 'is not recorded in any layer, "
                        "it is not saved'. Because it changes no file, it is the "
                        "cleanest way to show that a value which was overridden "
                        "was never destroyed. The twin's engine models it. One "
                        "difference matters in Omniverse itself. The Kit software "
                        "can be set to a 'global' mode, in which which layers are "
                        "muted is saved inside the root layer's file and shared "
                        "among people working together live. With that mode on, "
                        "muting does write to the root layer's file. The trace "
                        "models the unsaved, 'local' kind. The written AOUSD "
                        "standard does not define muting. It is a feature of the "
                        "OpenUSD software."
                    ),
                    expert=(
                        "A call on an open stage, not an arc. Muted layers 'are "
                        "ignored by the stage; they do not participate in value "
                        "resolution or composition'; the root cannot be muted, "
                        "and muting 'is not recorded in any layer, it is not "
                        "saved'. Modelled. Kit's 'global' muteness scope saves "
                        "mute state in the root layer's customLayerData and syncs "
                        "it in a live session, so muting then writes the root "
                        "file; the trace models the 'local' kind. Not defined by "
                        "the AOUSD Core Specification."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "Many programs for design, engineering drawing and making "
                        "3D content can now open and save OpenUSD files "
                        "themselves. NVIDIA's page on its older tools recommends "
                        "using that built-in support. Saving to OpenUSD is still "
                        "a conversion from the program's own way of storing "
                        "things, and something is lost, as in any such "
                        "conversion. The smooth, exact surfaces of an engineering "
                        "model usually become meshes of small triangles. Features "
                        "with no equivalent in OpenUSD are dropped, or carried "
                        "along as extra data other programs may not understand. "
                        "That description is this twin's own and is not quoted "
                        "from NVIDIA. NVIDIA's developer page now lists a project "
                        "called BReps for carrying exact engineering shapes in "
                        "OpenUSD. This twin counts that export once for each time "
                        "a file is written. It does not pretend the count is "
                        "zero."
                    ),
                    expert=(
                        "Tools write USD natively, which NVIDIA's legacy-tools "
                        "page recommends. The export is still a lossy conversion "
                        "from the native model: CAD surfaces usually tessellate "
                        "and features without a USD equivalent are dropped or "
                        "carried as custom data (the twin's description, not a "
                        "quotation; NVIDIA lists a BReps project for exact CAD "
                        "geometry). Counted once per write, not as zero."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "Kit is the set of building blocks that NVIDIA's own "
                        "Omniverse programs are made from. It has a small core, "
                        "and add-on pieces called extensions for drawing images, "
                        "simulating physics, showing windows and buttons, and "
                        "editing OpenUSD scenes. A post by NVIDIA in April 2026 "
                        "says who it is for: developers building a new, "
                        "full-featured program that needs a live 3D view and its "
                        "own windows. The same post says the separate libraries "
                        "are for adding abilities to programs that already exist. "
                        "NVIDIA's Launcher program, which used to install these "
                        "things, has been retired. Kit is now downloaded from "
                        "GitHub or from NVIDIA's NGC catalogue."
                    ),
                    expert=(
                        "A small core plus extensions for rendering, physics, UI "
                        "and USD editing. NVIDIA's April 2026 post positions Kit "
                        "for new feature-rich applications with viewports and "
                        "windowing, and the libraries for existing applications. "
                        "Obtained from GitHub or NGC since the Launcher's "
                        "deprecation."
                    ),
                ),
            ),
            CatalogOption(
                id="kit-app-template",
                name="Kit App Template: USD Composer and USD Explorer",
                summary=(
                    "Source templates from which the former ready-made "
                    "applications are now built."
                ),
                details=L(
                    standard=(
                        "USD Composer, for assembling and editing scenes, and "
                        "USD Explorer, for reviewing large ones, used to be "
                        "installed as finished applications from the Omniverse "
                        "Launcher. NVIDIA's legacy-tools page says both remain "
                        "available as templates in the Kit App Template "
                        "repository, to be built by the user. The layout tool "
                        "and the review tool in this twin's story are "
                        "applications of that kind."
                    ),
                    novice=(
                        "Two of NVIDIA's programs used to be installed ready to "
                        "run from the Omniverse Launcher. USD Composer was for "
                        "putting scenes together and editing them. USD Explorer "
                        "was for looking through large ones. NVIDIA's page on its "
                        "older tools says both are still available, in a "
                        "different form. They are now templates, starting points "
                        "in source code, kept in a collection called the Kit App "
                        "Template, and users build the programs from them "
                        "themselves. The layout tool and the review tool in this "
                        "twin's story are programs of that kind."
                    ),
                    expert=(
                        "USD Composer (assemble and edit) and USD Explorer "
                        "(review large scenes) were Launcher installs; per "
                        "NVIDIA's legacy-tools page they remain as templates in "
                        "the Kit App Template repository, built by the user. The "
                        "story's layout and review tools are of that kind."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "ovrtx is a library, a piece of software meant to be "
                        "built into other programs. It produces realistic images "
                        "of a scene, and it can imitate what sensors such as "
                        "cameras and laser scanners would see. NVIDIA describes "
                        "it as for use inside existing programs and on servers "
                        "that have no screen. NVIDIA's post of 8 April 2026 lists "
                        "it as early access on GitHub. The post warns that the "
                        "way programs talk to it may change from one release to "
                        "the next, and says a finished release is planned for "
                        "later in 2026. By 27 November 2026 that had not "
                        "happened. The newest release on GitHub is 0.7.0, dated "
                        "14 November 2026 and marked pre-release, and the "
                        "project's own description says ovrtx 'is currently "
                        "pre-release software'. The library comes under NVIDIA's "
                        "own licence and is not open source."
                    ),
                    expert=(
                        "RTX rendering, including path tracing and simulated "
                        "cameras and lidar, as a library for existing "
                        "applications and headless servers. Early access on "
                        "GitHub per NVIDIA's 8 April 2026 post, production "
                        "planned for later in 2026; not out by 27 November 2026 "
                        "(0.7.0, 14 November 2026, pre-release; README: 'is "
                        "currently pre-release software'). NVIDIA proprietary "
                        "licence."
                    ),
                ),
            ),
            CatalogOption(
                id="ovphysx",
                name="ovphysx",
                summary=(
                    "Physics simulation that reads USD directly, built on "
                    "the PhysX SDK."
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "ovphysx is a library that works out how objects move and "
                        "collide, the physics of a scene. NVIDIA describes it as "
                        "lightweight, speeded up by hardware, and able to read "
                        "OpenUSD scenes directly, for training robots and for "
                        "controlling them in real time. NVIDIA's developer page "
                        "calls it open source. It is the kind of software the "
                        "simulation layer in this twin's trace is written for. By "
                        "NVIDIA's account it was early access in April 2026. On "
                        "27 November 2026 the newest release is 0.8.0, dated 13 "
                        "November 2026, and its description still says 'ovphysx "
                        "is a pre-release software and not yet mature'. Its "
                        "source code is under the Apache 2.0 licence inside "
                        "NVIDIA's PhysX project. The ready-built packages carry "
                        "NVIDIA's Omniverse licence."
                    ),
                    expert=(
                        "Lightweight, hardware-accelerated, USD-native physics "
                        "for robot training and real-time control; open source "
                        "per NVIDIA's developer page. The consumer the trace's "
                        "simulation layer is written for. Early access in April "
                        "2026; 0.8.0 (13 November 2026) still 'a pre-release "
                        "software and not yet mature'. Source Apache 2.0 in the "
                        "PhysX repository; pre-built packages under NVIDIA's "
                        "Omniverse licence."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "Nucleus is NVIDIA's server for OpenUSD files. It stores "
                        "them, and it tells every connected program when one of "
                        "them changes. That second job is what makes it possible "
                        "for several programs to edit a scene together and see "
                        "each other's changes as they happen. NVIDIA's page on "
                        "its older tools says the Enterprise edition is available "
                        "from its NGC catalogue. It is free for testing and "
                        "development and needs an enterprise licence for real "
                        "use. Omniverse's live sharing feature, Live Sync, runs "
                        "through it. In the pages this twin read, NVIDIA has not "
                        "said what its long-term plan for Nucleus is. A question "
                        "on NVIDIA's developer forum asking for one is a user's "
                        "question and not an answer."
                    ),
                    expert=(
                        "Stores USD files and notifies connected applications of "
                        "changes, which is what enables live editing. Per "
                        "NVIDIA's legacy-tools page, Enterprise Nucleus Server is "
                        "on NGC, free for test and development and licensed for "
                        "production, and Live Sync runs through it. No long-term "
                        "plan stated in the pages read; a forum question asking "
                        "for one is not an answer."
                    ),
                ),
            ),
            CatalogOption(
                id="ovstorage",
                name="ovstorage",
                summary=(
                    "A library that reaches layers in existing stores "
                    "through one interface."
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "ovstorage is a library that lets Omniverse reach files "
                        "where a company already keeps them. NVIDIA's April 2026 "
                        "post describes it as connecting existing storage, and "
                        "the systems companies use to manage their product data, "
                        "to Omniverse. The stated goal is 'avoiding costly manual "
                        "data migrations', and the post names two cloud storage "
                        "services, S3 and Azure, as places it can reach. At that "
                        "date it was early access on NVIDIA's NGC catalogue. It "
                        "has since been published on GitHub. Release 0.4.0, dated "
                        "15 October 2026, describes itself as a preview whose way "
                        "of being used may change before version 1.0. It includes "
                        "an add-on that lets ordinary OpenUSD commands open and "
                        "save scenes in remote storage. The April post does not "
                        "mention Nucleus, and this twin does not claim that "
                        "ovstorage replaces it."
                    ),
                    expert=(
                        "A storage layer connecting existing storage and PDM "
                        "systems to Omniverse through an API, 'avoiding costly "
                        "manual data migrations', with S3 and Azure back ends "
                        "(NVIDIA, April 2026; early access on NGC then). Now on "
                        "GitHub: 0.4.0 (15 October 2026), a preview before 1.0, "
                        "with a plug-in for ordinary OpenUSD open and save "
                        "against remote stores. The post does not mention Nucleus "
                        "and no replacement is claimed."
                    ),
                ),
            ),
            CatalogOption(
                id="plain-files",
                name="Plain files",
                summary=(
                    "A shared folder or a version-control repository. "
                    "Enough for composition; no live notification."
                ),
                details=L(
                    standard=(
                        "Nothing about composition needs a server. The five "
                        "layers in this twin's trace could sit in a folder or "
                        "a git repository, each with its own history and its "
                        "own write permissions. Per-file ownership is what "
                        "makes the 'nobody edits anybody's file' counter "
                        "enforceable by an ordinary access-control list. What "
                        "is lost without a server is being told when someone "
                        "else's layer changes."
                    ),
                    novice=(
                        "Combining layers into a scene does not need a server at "
                        "all. The five layer files in this twin's trace could sit "
                        "in an ordinary shared folder, or in a system that "
                        "records the history of files, such as git. Each file "
                        "would have its own history and its own rule about who "
                        "may change it. Giving each file one owner is what makes "
                        "the trace's counter of 'nobody edits anybody's file' "
                        "something an ordinary permissions list can enforce. What "
                        "you lose without a server is being told when someone "
                        "else's layer changes."
                    ),
                    expert=(
                        "Composition needs no server: the trace's five layers "
                        "could sit in a folder or a git repository with per-file "
                        "history and permissions, which makes the 'nobody edits "
                        "anybody's file' counter enforceable by an ordinary ACL. "
                        "Lost: change notification."
                    ),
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
                details=L(
                    standard=(
                        "NVIDIA's April 2026 post says Isaac Lab is "
                        "transitioning from the Kit framework to a modular "
                        "architecture built on ovphysx and ovrtx. It is the "
                        "clearest sign of the product's direction: the scene "
                        "description stays, and the runtime above it is being "
                        "cut into smaller pieces."
                    ),
                    novice=(
                        "Isaac Lab is NVIDIA's software for teaching robots by "
                        "practice in simulation. NVIDIA's April 2026 post says it "
                        "is being moved off the Kit toolkit and rebuilt from "
                        "separate pieces, on top of the ovphysx and ovrtx "
                        "libraries. It is the clearest sign of where the whole "
                        "product is heading. The way scenes are described stays "
                        "the same. The software that runs above it is being cut "
                        "into smaller parts."
                    ),
                    expert=(
                        "Per NVIDIA's April 2026 post, Isaac Lab is moving from "
                        "Kit to a modular architecture on ovphysx and ovrtx: the "
                        "scene description stays and the runtime above it is "
                        "being cut into smaller pieces."
                    ),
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
                details=L(
                    standard=(
                        "The Launcher was how most people first met Omniverse: "
                        "one program that installed the applications, "
                        "connectors and a local Nucleus. NVIDIA's legacy-tools "
                        "page says it was deprecated on 1 October 2025, that "
                        "its installers can no longer be downloaded, and that "
                        "the same applies to the IT-managed enterprise "
                        "edition. The page also states that "
                        "Omniverse is not going away."
                    ),
                    novice=(
                        "The Launcher was how most people first came across "
                        "Omniverse. It was a single program that installed the "
                        "Omniverse applications, the add-ons for other companies' "
                        "software, and a copy of the Nucleus file server on your "
                        "own computer. NVIDIA's page on its older tools says it "
                        "was retired on 1 October 2025, and that its installers "
                        "can no longer be downloaded. The same goes for the "
                        "edition that company IT departments managed. The page "
                        "also states that Omniverse itself is not going away."
                    ),
                    expert=(
                        "One program that installed the applications, connectors "
                        "and a local Nucleus. Deprecated 1 October 2025 per "
                        "NVIDIA's legacy-tools page, installers withdrawn, "
                        "IT-managed edition included. The page states Omniverse "
                        "is not going away."
                    ),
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
