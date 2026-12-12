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
