"""Third-party photographs are local, locked, allow-listed and credited.

Offline, in the root suite. The pipeline is docs/IMAGE_PIPELINE.md:
scripts/fetch_images.py writes ``photos.lock.json`` beside each ``images.json``
and scripts/audit_images.py re-validates the locks and renders
``IMAGE_CREDITS.md``. These tests hold three things together:

* every lock entry passes the offline audit and matches its manifest;
* every image a component's ``anatomy``, ``tour`` or ``media`` data points at is
  a local file that exists, and a raster one has a lock entry whose credit is
  exactly the credit the data renders;
* nothing that looks like a photograph ships from a ``public/`` folder without
  either a lock entry or a named place on the exemption list below.
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import pathlib
import shutil
import sys

import pytest

from twinkit import images as lib

ROOT = pathlib.Path(__file__).resolve().parents[2]


def _script(name: str):
    scripts = str(ROOT / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    return importlib.import_module(name)


fetch_images = _script("fetch_images")
audit_images = _script("audit_images")


#: Local photographs that shipped before the pipeline existed and whose source
#: page and licence the repo never recorded. They are NOT cleared by being
#: here: each is a Dell image carried with a credit line and nothing else
#: (RESEARCH_ASSETS.md says "Cleared" without saying by whom or on what terms).
#: An entry leaves this list by gaining an images.json entry with a real
#: source and an allow-listed licence, or by being removed from the twin.
#: Nothing new may be added: a new photograph goes through fetch_images.py.
_DELL = ("local photo, provenance unrecorded: credited to Dell, no source page "
         "or licence on record")
PROVENANCE_UNRECORDED: dict[str, str] = {
    "DellPowerStore/frontend/public/powerstore1.webp": _DELL,
    "DellPowerStore/frontend/public/powerstore2.webp": _DELL,
    "DellPowerStore/frontend/public/powerstore3.webp": _DELL,
    "DellPowerStore/frontend/public/powerstore4.webp": _DELL,
    "DellAlienware/frontend/public/alienware-interior.jpg": _DELL,
    "DellPowerEdgeR760/frontend/public/r760-interior.webp": _DELL,
    "PhysicsClient/frontend/public/alienware-interior.jpg": _DELL + " (copy of DellAlienware's)",
    "PhysicsStorage/frontend/public/powerstore1.webp": _DELL + " (copy of DellPowerStore's)",
    "PhysicsStorage/frontend/public/powerstore2.webp": _DELL + " (copy of DellPowerStore's)",
}

IMAGE_SUFFIXES = lib.RASTER_SUFFIXES | {".svg"}
#: Modules of a backend whose data may point at an image.
DATA_MODULES = ("anatomy", "tour", "media")


# --- the allow-list -----------------------------------------------------------


@pytest.mark.parametrize("name,code,family", [
    ("CC0", "cc0", "cc0"),
    ("Public domain", "pd", "pd"),
    ("PD-USGov", None, "pd"),
    ("PD-USGov-NASA", None, "pd"),
    ("CC BY 2.0", "cc-by-2.0", "cc-by"),
    ("CC BY 3.0", "cc-by-3.0", "cc-by"),
    ("CC BY 4.0", None, "cc-by"),
    ("CC BY-SA 3.0", "cc-by-sa-3.0", "cc-by-sa"),
    ("CC BY-SA 4.0", "cc-by-sa-4.0", "cc-by-sa"),
    ("CC BY-SA 2.0 de", "cc-by-sa-2.0-de", "cc-by-sa"),
    ("Creative Commons Attribution-Share Alike 4.0", None, "cc-by-sa"),
])
def test_the_allow_list_accepts_open_licences(name, code, family):
    assert lib.classify_licence(name, code).family == family


def test_the_allow_list_refuses_a_non_commercial_licence():
    for name in ("CC BY-NC 4.0", "CC BY-NC-SA 4.0", "cc-by-nc-sa-3.0",
                 "Creative Commons Attribution-NonCommercial 4.0"):
        with pytest.raises(lib.LicenceRefused, match="non-commercial"):
            lib.classify_licence(name)


def test_the_allow_list_refuses_a_no_derivatives_licence():
    for name in ("CC BY-ND 4.0", "cc-by-nd-2.0", "CC BY-NC-ND 4.0",
                 "Creative Commons Attribution-NoDerivs 3.0"):
        with pytest.raises(lib.LicenceRefused):
            lib.classify_licence(name)
    with pytest.raises(lib.LicenceRefused, match="derivative"):
        lib.classify_licence("CC BY-ND 4.0")


@pytest.mark.parametrize("name", ["", None, "GFDL", "All rights reserved", "Copyrighted free use",
                                  "Editorial use only", "Fair use", "© Dell"])
def test_the_allow_list_refuses_everything_else(name):
    with pytest.raises(lib.LicenceRefused):
        lib.classify_licence(name)


def test_disagreeing_licence_fields_are_refused():
    with pytest.raises(lib.LicenceRefused):
        lib.classify_licence("CC BY 4.0", "cc-by-sa-4.0")
    with pytest.raises(lib.LicenceRefused):
        lib.classify_licence("CC BY 4.0", "cc-by-nc-4.0")


def test_share_alike_and_attribution_are_read_from_the_family():
    assert lib.classify_licence("CC BY-SA 4.0").share_alike
    assert not lib.classify_licence("CC BY 4.0").share_alike
    assert lib.classify_licence("CC BY 4.0").attribution_required
    assert not lib.classify_licence("CC0").attribution_required


# --- the locks ----------------------------------------------------------------


def test_something_is_actually_locked():
    assert lib.lock_entries(ROOT), "no photos.lock.json anywhere: the audit would check nothing"


def test_every_lock_file_passes_the_offline_audit():
    problems = lib.validate_all(ROOT)
    assert not problems, "\n".join(problems)


def test_every_manifest_is_fetched_and_agrees_with_its_lock():
    problems = [p for lay in lib.discover(ROOT) for p in fetch_images.check(lay)]
    assert not problems, "run python3 scripts/fetch_images.py:\n" + "\n".join(problems)


def test_share_alike_images_carry_the_same_licence_note():
    for lay, e in lib.lock_entries(ROOT):
        if e["licence"]["share_alike"]:
            assert e["licence"]["name"] in e["derived_licence_note"], f"{lay.name}: {e['id']}"


def test_image_credits_md_is_current():
    assert audit_images.credits_problems(ROOT, write=False) == []
    text = (ROOT / lib.CREDITS_NAME).read_text(encoding="utf-8")
    for lay, e in lib.lock_entries(ROOT):
        assert e["credit"] in text, f"{lay.name}: {e['id']} is missing from {lib.CREDITS_NAME}"


# --- a corrupted lock is reported (spec 06) -----------------------------------


@pytest.fixture()
def fixture_repo(tmp_path):
    """A one-image repo in a temp directory, built from a real locked image."""
    # A component with a frontend: its photos live under frontend/public/photos,
    # which is the layout the fixture directory "Twin" is given. (A
    # CustomerSetup folder keeps them in photos/, and sorts first.)
    lay, entry = next(
        (lay, e) for lay, e in lib.lock_entries(ROOT)
        if all(f["path"].startswith("frontend/") for f in e["files"])
    )
    target = tmp_path / "Twin"
    (target / "frontend" / "public" / "photos").mkdir(parents=True)
    for f in entry["files"]:
        shutil.copy(lay.directory / f["path"], target / f["path"])
    lock = {"version": lib.LOCK_VERSION, "directory": "Twin", "images": [entry]}
    (target / lib.LOCK_NAME).write_text(lib.dump_json(lock), encoding="utf-8")
    return tmp_path, target, lock


def _rewrite(target, lock):
    (target / lib.LOCK_NAME).write_text(lib.dump_json(lock), encoding="utf-8")


def test_an_intact_fixture_passes(fixture_repo):
    root, _target, _lock = fixture_repo
    assert lib.validate_all(root) == []


def test_a_changed_file_is_reported(fixture_repo):
    root, target, lock = fixture_repo
    path = target / lock["images"][0]["files"][0]["path"]
    path.write_bytes(path.read_bytes() + b"\0")
    assert any("hash differs" in p for p in lib.validate_all(root))


def test_a_corrupted_hash_in_the_lock_is_reported(fixture_repo):
    root, target, lock = fixture_repo
    lock["images"][0]["files"][0]["sha256"] = "0" * 64
    _rewrite(target, lock)
    assert any("hash differs" in p for p in lib.validate_all(root))
    assert audit_images.main(["--check", "--root", str(root)]) == 1


def test_a_missing_file_is_reported(fixture_repo):
    root, target, lock = fixture_repo
    (target / lock["images"][0]["files"][0]["path"]).unlink()
    assert any("has no file" in p for p in lib.validate_all(root))


def test_a_file_with_no_lock_entry_is_reported(fixture_repo):
    root, target, _lock = fixture_repo
    (target / "frontend" / "public" / "photos" / "stray.webp").write_bytes(b"x")
    assert any("stray.webp on disk has no lock entry" in p for p in lib.validate_all(root))


def test_a_lock_entry_relicensed_non_commercial_is_reported(fixture_repo):
    root, target, lock = fixture_repo
    lock["images"][0]["licence"].update(name="CC BY-NC 4.0", code="cc-by-nc-4.0")
    _rewrite(target, lock)
    assert any("non-commercial" in p for p in lib.validate_all(root))


def test_an_empty_credit_is_reported(fixture_repo):
    root, target, lock = fixture_repo
    lock["images"][0]["credit"] = "  "
    _rewrite(target, lock)
    assert any("empty credit" in p for p in lib.validate_all(root))


def test_an_unfetched_manifest_entry_is_reported(fixture_repo):
    root, target, lock = fixture_repo
    e = lock["images"][0]
    manifest = {"images": [
        {"id": e["id"], "commons": e["source"]["commons_title"],
         "illustrates": e["illustrates"], "caption": e["caption"]},
        {"id": "not-fetched", "commons": "File:Example.jpg", "illustrates": "nothing"},
    ]} if e["source"]["kind"] == "commons" else {"images": [
        {"id": "not-fetched", "commons": "File:Example.jpg", "illustrates": "nothing"}]}
    (target / lib.MANIFEST_NAME).write_text(json.dumps(manifest), encoding="utf-8")
    problems = fetch_images.check(lib.layout(root, "Twin"))
    assert any("not-fetched: in the manifest but not fetched" in p for p in problems)


def test_a_commons_manifest_entry_may_not_type_its_own_licence(fixture_repo):
    root, target, _lock = fixture_repo
    (target / lib.MANIFEST_NAME).write_text(json.dumps({"images": [
        {"id": "x", "commons": "File:Example.jpg", "illustrates": "y", "licence": "CC0"}]}))
    _, _, problems = fetch_images.read_manifest(lib.layout(root, "Twin"))
    assert any("takes its rights from the API" in p for p in problems)


def test_a_non_commons_manifest_entry_must_state_its_rights(fixture_repo):
    root, target, _lock = fixture_repo
    (target / lib.MANIFEST_NAME).write_text(json.dumps({"images": [
        {"id": "x", "source_page": "https://example.org/p", "file_url": "https://example.org/p.jpg",
         "illustrates": "y"}]}))
    _, _, problems = fetch_images.read_manifest(lib.layout(root, "Twin"))
    assert any("licence_page" in p and "credit" in p for p in problems)


# --- the data: every referenced image is local, present, locked and credited ---


def _components_with_image_data() -> list[str]:
    """Backends whose data modules mention an image file at all."""
    out = []
    for app in sorted(ROOT.glob("*/backend/app")):
        for mod in DATA_MODULES:
            path = app / f"{mod}.py"
            if path.exists():
                text = path.read_text(encoding="utf-8")
                if any(s + '"' in text or s + "'" in text for s in IMAGE_SUFFIXES):
                    out.append(app.parent.parent.name)
                    break
    return out


def _load(component: str):
    """Import a backend's data modules under a private package name.

    Every backend package is called ``app``; this never touches that name, so
    it cannot disturb the component suites' turn-taking (compose/loader.py
    does the same for engines).
    """
    app_dir = ROOT / component / "backend" / "app"
    package = "_imgscan_" + "".join(c if c.isalnum() else "_" for c in component)
    if package not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            package, app_dir / "__init__.py", submodule_search_locations=[str(app_dir)])
        module = importlib.util.module_from_spec(spec)
        sys.modules[package] = module
        spec.loader.exec_module(module)
    return [importlib.import_module(f"{package}.{m}") for m in DATA_MODULES
            if (app_dir / f"{m}.py").exists()]


def _is_image_ref(value: object) -> bool:
    if not isinstance(value, str) or " " in value or "\n" in value:
        return False
    return pathlib.PurePosixPath(value.split("?")[0]).suffix.lower() in IMAGE_SUFFIXES


def _walk(obj, seen: set[int], found: list[tuple[str, str | None]]) -> None:
    """Collect (image reference, credit beside it or None) from plain data."""
    if id(obj) in seen:
        return
    seen.add(id(obj))
    if isinstance(obj, dict):
        items, values = obj, list(obj.values())
    elif isinstance(obj, (list, tuple, set, frozenset)):
        items, values = None, list(obj)
    elif hasattr(type(obj), "model_fields"):                 # a pydantic model
        if getattr(obj, "live", None) is True:
            return      # a live picture is remote on purpose: test_live_pictures.py holds its rules
        items = {name: getattr(obj, name, None) for name in type(obj).model_fields}
        values = list(items.values())
    else:
        return
    if items is not None and "label" not in items:          # a SourceLink is a citation, not an image
        credit = items.get("credit") if isinstance(items.get("credit"), str) else None
        for key, value in items.items():
            if _is_image_ref(value):
                found.append((value, credit))
    for value in values:
        _walk(value, seen, found)


def _image_refs(component: str) -> list[tuple[str, str | None]]:
    found: list[tuple[str, str | None]] = []
    seen: set[int] = set()
    for module in _load(component):
        for name, value in vars(module).items():
            if not name.startswith("__") and not isinstance(value, type) and not callable(value):
                _walk(value, seen, found)
    return sorted(set(found), key=lambda r: (r[0], r[1] or ""))


def _credit_by_file() -> dict[str, str]:
    return {f"{lay.name}/{f['path']}": e["credit"]
            for lay, e in lib.lock_entries(ROOT) for f in e["files"]}


COMPONENTS = _components_with_image_data()


def test_the_scan_finds_the_twins_known_to_show_photographs():
    assert {"GPU", "DellPowerStore", "DellAlienware"} <= set(COMPONENTS)
    assert _image_refs("GPU"), "GPU's anatomy shows photographs; the scan found none"


@pytest.mark.parametrize("component", COMPONENTS)
def test_every_image_the_data_references_is_local_locked_and_credited(component):
    locked = _credit_by_file()
    public = ROOT / component / "frontend" / "public"
    problems = []
    for url, credit in _image_refs(component):
        if not url.startswith("/") or url.startswith("//"):
            problems.append(f"{url!r} is not a local file — nothing is hotlinked at runtime")
            continue
        path = public / url.lstrip("/")
        rel = path.relative_to(ROOT).as_posix()
        if not path.is_file():
            problems.append(f"{url!r}: {rel} does not exist")
            continue
        if credit is not None and not credit.strip():
            problems.append(f"{url!r} is shown with an empty credit")
        if path.suffix.lower() not in lib.RASTER_SUFFIXES:
            continue                    # an .svg drawn for this repo: credited in the data, no lock
        if rel in locked:
            if credit is not None and credit != locked[rel]:
                problems.append(
                    f"{url!r} renders credit {credit!r}; the lock says {locked[rel]!r}")
        elif rel not in PROVENANCE_UNRECORDED:
            problems.append(f"{url!r}: {rel} has no lock entry (add it to images.json and fetch it)")
    assert not problems, f"{component}:\n" + "\n".join(problems)


def test_no_photograph_ships_from_a_public_folder_unlocked():
    locked = _credit_by_file()
    stray = []
    for public in sorted(ROOT.glob("*/frontend/public")):
        for p in sorted(public.rglob("*")):
            rel = p.relative_to(ROOT).as_posix()
            if p.is_file() and p.suffix.lower() in lib.RASTER_SUFFIXES \
                    and rel not in locked and rel not in PROVENANCE_UNRECORDED:
                stray.append(rel)
    assert not stray, "photographs with no lock entry and no recorded exemption:\n" + "\n".join(stray)


def test_the_exemption_list_names_only_files_that_exist_and_are_not_locked():
    locked = _credit_by_file()
    for rel, reason in PROVENANCE_UNRECORDED.items():
        assert (ROOT / rel).is_file(), f"{rel} is exempted but gone; remove it from the list"
        assert rel not in locked, f"{rel} is locked now; remove it from the list"
        assert "provenance unrecorded" in reason
