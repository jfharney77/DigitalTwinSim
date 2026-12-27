"""Random small layer stacks with variant sets and payloads, for the property
tests and the OpenUSD parity test."""

from __future__ import annotations

import random

from app.engine import ASSET, GEOM, LAYOUT, ROOT, SIM, Disk, Layer, PrimSpec, VariantSet

ATTRS = ("factory:a", "factory:b", "factory:c")
VARIANTS = ("one", "two")


def _attrs(rng: random.Random, chance: float = 0.35):
    return tuple((a, float(rng.randint(1, 99))) for a in ATTRS if rng.random() < chance)


def _selection(rng: random.Random, chance: float):
    return (("mode", rng.choice(VARIANTS)),) if rng.random() < chance else ()


def _variant_set(rng: random.Random, owner: str) -> VariantSet:
    return VariantSet(
        name="mode",
        variants=tuple(
            (
                v,
                (
                    PrimSpec(path=owner, attrs=_attrs(rng)),
                    PrimSpec(path=f"{owner}/Child", attrs=_attrs(rng, 0.2)),
                ),
            )
            for v in VARIANTS
        ),
    )


def random_disk(seed: int) -> Disk:
    rng = random.Random(seed)

    def layer(lid: str, prims, **kw) -> Layer:
        return Layer(id=lid, file=f"{lid}.usda", owner="t", usda_text=True, prims=prims, **kw)

    def local(lid: str, extra=()):
        sets = (_variant_set(rng, "/Cell/Robot"),) if rng.random() < 0.15 else ()
        return layer(
            lid,
            (
                PrimSpec(
                    path="/Cell/Robot",
                    attrs=_attrs(rng, 0.2),
                    variant_selection=_selection(rng, 0.25),
                    variant_sets=sets,
                ),
                PrimSpec(path="/Cell/Robot/Child", attrs=_attrs(rng, 0.15)),
                *extra,
            ),
        )

    root = layer(
        ROOT,
        (
            PrimSpec(path="/Cell", specifier="def"),
            PrimSpec(path="/Cell/Robot", specifier="def", references=((ASSET, "/Robot"),)),
        ),
        sublayers=(SIM, LAYOUT),
    )
    asset = layer(
        ASSET,
        (
            PrimSpec(
                path="/Robot",
                specifier="def",
                attrs=_attrs(rng),
                variant_sets=(_variant_set(rng, "/Robot"),) if rng.random() < 0.8 else (),
                variant_selection=_selection(rng, 0.7),
                payloads=((GEOM, "/Geom"),),
            ),
            PrimSpec(path="/Robot/Child", specifier="def", attrs=_attrs(rng)),
        ),
    )
    geom = layer(
        GEOM,
        (
            PrimSpec(path="/Geom", specifier="def", attrs=_attrs(rng)),
            PrimSpec(path="/Geom/Child", specifier="def", attrs=_attrs(rng)),
            PrimSpec(path="/Geom/Mesh", specifier="def", attrs=_attrs(rng)),
        ),
    )
    return {
        ROOT: root,
        SIM: local(SIM),
        LAYOUT: local(LAYOUT),
        ASSET: asset,
        GEOM: geom,
    }


def random_class_disk(seed: int) -> Disk:
    """Small stacks with inherits and specializes (DCI-399): two robots that
    reference one asset, classes at the asset's root, the same class paths
    overridden in the cell's own layers, a class of a class, a base that is
    itself specialized, an inherit authored in the cell beside the implied
    ones, and a payload whose prim inherits too (implied through two arcs)."""
    rng = random.Random(seed)

    def layer(lid: str, prims, **kw) -> Layer:
        return Layer(id=lid, file=f"{lid}.usda", owner="t", usda_text=True, prims=prims, **kw)

    def maybe(chance: float, *paths: str) -> tuple[str, ...]:
        return tuple(p for p in paths if rng.random() < chance)

    def local(lid: str) -> Layer:
        prims = [
            PrimSpec(path="/Cell/Robot", attrs=_attrs(rng, 0.2)),
            PrimSpec(path="/Cell/Robot/Child", attrs=_attrs(rng, 0.15)),
            PrimSpec(
                path="/Cell/Robot2",
                attrs=_attrs(rng, 0.1),
                inherits=maybe(0.2, "/_local"),
                specializes=maybe(0.15, "/_local"),
            ),
        ]
        for path in ("/_class_Robot", "/_base", "/_spec_Child", "/_spec_Robot", "/_class_Geom"):
            if rng.random() < 0.4:
                prims.append(PrimSpec(path=path, specifier="class", attrs=_attrs(rng, 0.5)))
        if rng.random() < 0.3:
            prims.append(PrimSpec(path="/_class_Robot", specifier="class"))
            prims.append(PrimSpec(path="/_class_Robot/Child", attrs=_attrs(rng, 0.5)))
        return layer(lid, tuple(dict((p.path, p) for p in prims).values()))

    root = layer(
        ROOT,
        (
            PrimSpec(path="/Cell", specifier="def"),
            PrimSpec(path="/Cell/Robot", specifier="def", references=((ASSET, "/Robot"),)),
            PrimSpec(path="/Cell/Robot2", specifier="def", references=((ASSET, "/Robot"),)),
            # Always there, so an inherit authored in the cell has a target.
            PrimSpec(path="/_local", specifier="class", attrs=_attrs(rng, 0.5)),
        ),
        sublayers=(SIM, LAYOUT),
    )
    asset = layer(
        ASSET,
        (
            PrimSpec(path="/_base", specifier="class", attrs=_attrs(rng, 0.5)),
            PrimSpec(
                path="/_class_Robot",
                specifier="class",
                attrs=_attrs(rng),
                inherits=maybe(0.3, "/_base"),
            ),
            PrimSpec(path="/_class_Robot/Child", attrs=_attrs(rng, 0.3)),
            PrimSpec(
                path="/_spec_Robot",
                specifier="class",
                attrs=_attrs(rng),
                specializes=maybe(0.3, "/_base"),
            ),
            PrimSpec(
                path="/_spec_Child",
                specifier="class",
                attrs=_attrs(rng, 0.6),
                inherits=maybe(0.2, "/_base"),
            ),
            PrimSpec(
                path="/Robot",
                specifier="def",
                attrs=_attrs(rng),
                inherits=maybe(0.7, "/_class_Robot"),
                specializes=maybe(0.4, "/_spec_Robot"),
                payloads=((GEOM, "/Geom"),) if rng.random() < 0.5 else (),
            ),
            PrimSpec(
                path="/Robot/Child",
                specifier="def",
                attrs=_attrs(rng),
                specializes=maybe(0.6, "/_spec_Child"),
            ),
        ),
    )
    geom = layer(
        GEOM,
        (
            PrimSpec(path="/_class_Geom", specifier="class", attrs=_attrs(rng)),
            PrimSpec(
                path="/Geom",
                specifier="def",
                attrs=_attrs(rng),
                inherits=maybe(0.6, "/_class_Geom"),
            ),
            PrimSpec(path="/Geom/Child", specifier="def", attrs=_attrs(rng)),
        ),
    )
    return {ROOT: root, SIM: local(SIM), LAYOUT: local(LAYOUT), ASSET: asset, GEOM: geom}
