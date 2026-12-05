"""scripts/new_twin.py, run against a small repository built in ``tmp_path``.

The generator is never run against this checkout here: every call passes
``--repo`` (or ``repo=``) pointing at the fixture, and one test proves the
checkout's own registries are not what it reads.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys
import textwrap

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "new_twin.py"

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="the port lock is fcntl")


def _load():
    spec = importlib.util.spec_from_file_location("new_twin_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


new_twin = _load()


# ---------------------------------------------------------------------------
# the fixture repository
# ---------------------------------------------------------------------------

GEN_COMPONENTS = '''\
"""A stand-in for scripts/gen_components.py with the same EDITORIAL shape."""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

EDITORIAL: dict[str, tuple[str, str, str]] = {
    "ToyTwin": ("server", "built",
            "A toy twin: one counter that only goes up."),
    "Other": ("storage", "built",
            "Another toy."),
}


def main() -> int:
    if (ROOT / "FAIL_GENERATOR").exists():
        raise SystemExit("told to fail")
    ports = json.loads((ROOT / "ports.json").read_text())["twins"]
    components = []
    for entry in sorted(ROOT.iterdir()):
        if not (entry / "backend").is_dir() or entry.name.startswith("."):
            continue
        family, status, description = EDITORIAL[entry.name]
        components.append({
            "name": entry.name, "directory": entry.name, "family": family, "status": status,
            "description": description, "backendPort": ports.get(entry.name, {}).get("backend"),
            "frontendPort": ports.get(entry.name, {}).get("frontend"), "aliases": [],
        })
    (ROOT / "components.json").write_text(json.dumps({"components": components}, indent=2) + "\\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

FILES = {
    "ports.json": json.dumps({
        "_comment": "fixture",
        "twins": {
            "ToyTwin": {"frontend": 5601, "proxyDefault": 8601, "backend": 8601},
            "Other": {"frontend": 5602, "proxyDefault": 8602, "backend": 8602},
        },
        "knownCollisions": {},
        # The next frontend port after 5602 is reserved, so it must be skipped.
        "reserved": {"somePages": 5603},
    }, indent=1) + "\n",
    "scripts/gen_components.py": GEN_COMPONENTS,
    "packages/twin-ui/test/fixtures/ledger-ToyTwin.json": '{"twin": "ToyTwin", "rows": [1, 2]}\n',
    # A workspace that already holds the name the generator would pick first.
    "Other/frontend/package.json": '{"name": "taken-name-frontend", "private": true}\n',
    "Other/backend/app/__init__.py": "",

    # --- the template ---------------------------------------------------------
    "ToyTwin/README.md": "# ToyTwin\n\nThe toy counts to three. Source: https://example.com/toy\n",
    "ToyTwin/VERIFICATION.md": "Verified against the toy's own documentation.\n",
    "ToyTwin/sources.json": '[{"url": "https://example.com/toy", "howRead": "opened"}]\n',
    "ToyTwin/images.json": '{"images": [{"id": "toy-board"}]}\n',
    "ToyTwin/photos.lock.json": json.dumps({"images": [{
        "id": "toy-board", "credit": "A. Photographer · CC BY 4.0",
        "files": [{"path": "frontend/public/photos/toy-board-640.webp", "width": 640}],
    }]}) + "\n",
    "ToyTwin/scripts/start_backend.sh": "#!/usr/bin/env bash\nexec uvicorn app.main:app --port 8601\n",
    "ToyTwin/scripts/stop_all.sh": '#!/usr/bin/env bash\nkill_port 8601 "uvicorn"\nkill_port 5601 "vite"\n',
    "ToyTwin/backend/pytest.ini": "[pytest]\ntestpaths = tests\npythonpath = .\n",
    "ToyTwin/backend/.venv/pyvenv.cfg": "home = /nowhere\n",
    "ToyTwin/backend/__pycache__/x.cpython-312.pyc": "",
    "ToyTwin/backend/app/__init__.py": "",
    "ToyTwin/backend/app/models.py": textwrap.dedent('''\
        class Record(dict):
            def __init__(self, **kw):
                super().__init__(**kw)
                self.__dict__ = self
        Photo = TourPhoto = TourStep = Region = Record
        '''),
    "ToyTwin/backend/app/main.py": textwrap.dedent('''\
        """The ToyTwin API (title and frontend port only; the fixture serves nothing)."""
        TITLE = "Toy Twin Inside"
        FRONTEND_PORT = 5601
        ORIGINS = ["http://localhost:5601"]
        '''),
    "ToyTwin/backend/app/engine.py": textwrap.dedent('''\
        """The toy's engine. HEAT_W happens to equal the template's backend port."""
        HEAT_W = 8601
        NOTE = "see http://localhost:8601/api/count"

        def simulate():
            return [{"step": i, "label": label} for i, label in enumerate(["idle", "count", "done"])]
        '''),
    "ToyTwin/backend/app/anatomy.py": textwrap.dedent('''\
        from .models import Photo, Region

        HERO = Photo(url="/hero.png", caption="The toy, photographed.", credit="B. Sömeone · CC BY 4.0")
        MAP = Photo(url="/map.svg", caption="The toy, drawn.", credit="drawn for the twin")
        REGIONS = [
            Region(id="counter", photo=Photo(url="/photos/toy-board-640.webp", caption="c", credit="A")),
            Region(id="display", photo=None),
        ]
        '''),
    "ToyTwin/backend/app/tour.py": textwrap.dedent('''\
        """The toy's tour. The signature beat is ``counts-only-up``."""
        from .models import TourPhoto, TourStep

        SIGNATURE_STEP_ID = "counts-only-up"

        PHOTOS = [
            TourPhoto(
                id="toy-board",
                url="/photos/toy-board-640.webp",
                caption="The toy's board — 极客 took it.",
                credit="A. Photographer · CC BY 4.0",
            ),
        ]

        PHOTO_REGIONS: dict[str, list[str]] = {
            "toy-board": ["counter"],
        }

        STEPS = [
            TourStep(id="open", region_ids=["display"], photo_id=None),
            TourStep(id="counts-only-up", region_ids=["counter"], photo_id="toy-board"),
        ]
        '''),
    "ToyTwin/backend/tests/__init__.py": "",
    "ToyTwin/backend/tests/test_engine.py": textwrap.dedent('''\
        import json
        from pathlib import Path

        from app.engine import HEAT_W, simulate

        FIXTURE = Path(__file__).resolve().parents[3] / "packages/twin-ui/test/fixtures/ledger-ToyTwin.json"


        def test_steps_count_from_zero():
            assert [s["step"] for s in simulate()] == [0, 1, 2]


        def test_the_heat_is_the_engines_own_number():
            assert HEAT_W == 8601


        def test_the_fixture_is_this_twins():
            assert json.loads(FIXTURE.read_text())["twin"] == "ToyTwin"
        '''),
    "ToyTwin/backend/tests/test_tour.py": textwrap.dedent('''\
        from app.anatomy import MAP, REGIONS
        from app.tour import PHOTO_REGIONS, SIGNATURE_STEP_ID, STEPS


        def check_tour(steps, signature, photo_regions):
            assert signature in [s.id for s in steps]
            for pid in photo_regions:
                assert any(s.photo_id == pid for s in steps), pid


        def test_tour_invariants():
            check_tour(STEPS, SIGNATURE_STEP_ID, photo_regions=PHOTO_REGIONS)


        def test_the_map_is_drawn():
            assert MAP.url.endswith(".svg") and len(REGIONS) == 2


        def test_a_step_shows_a_photo_only_of_a_region_it_lights():
            """Every photo the tour carries is shown by a step."""
            shown = {s.photo_id for s in STEPS if s.photo_id}
            assert shown and shown == set(PHOTO_REGIONS)
        '''),
    "ToyTwin/frontend/package.json": json.dumps({
        "name": "toy-visualizer-frontend", "private": True, "scripts": {"build": "tsc && vite build"},
    }, indent=2) + "\n",
    "ToyTwin/frontend/package-lock.json": '{"name": "toy-visualizer-frontend", "lockfileVersion": 3}\n',
    "ToyTwin/frontend/node_modules/react/index.js": "",
    "ToyTwin/frontend/dist/index.html": "<html></html>",
    "ToyTwin/frontend/dist-static/index.html": "<html></html>",
    "ToyTwin/frontend/vite.config.ts": textwrap.dedent('''\
        // API_TARGET overrides the backend address, e.g. when :8601 is taken.
        export default {
          server: { port: 5601, proxy: { "/api": { target: process.env.API_TARGET ?? "http://localhost:8601" } } },
        };
        '''),
    "ToyTwin/frontend/index.html": textwrap.dedent('''\
        <html><head>
        <title>Toy Twin Inside</title>
        <meta property="og:title" content="ToyTwin: a digital twin" />
        <meta property="og:description" content="A toy twin: one counter that only goes up." />
        </head></html>
        '''),
    "ToyTwin/frontend/smoke.json": json.dumps({"routes": [
        {"hash": "", "name": "count"}, {"hash": "#tour", "name": "tour"},
        {"hash": "#tour/counts-only-up", "name": "tour-signature"},
    ]}, indent=2) + "\n",
    "ToyTwin/frontend/src/App.tsx": 'export const App = () => <h1>Toy Twin Inside</h1>;\n',
    "ToyTwin/frontend/public/thumb.svg": "<svg><title>ToyTwin anatomy map</title></svg>\n",
    "ToyTwin/frontend/public/map.svg": "<svg></svg>\n",
}
BINARY = {
    "ToyTwin/frontend/public/photos/toy-board-640.webp": b"RIFF\x00\x00\x00\x00WEBP",
    "ToyTwin/frontend/public/hero.png": b"\x89PNG\r\n\x1a\n\x00",
}


@pytest.fixture()
def repo(tmp_path: pathlib.Path) -> pathlib.Path:
    root = tmp_path / "repo"
    for rel, text in FILES.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for rel, data in BINARY.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    subprocess.run([sys.executable, str(root / "scripts/gen_components.py")], check=True, cwd=root)
    return root


def snapshot(root: pathlib.Path, under: str = "") -> dict[str, str]:
    base = root / under
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(base.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    }


def run_cli(repo: pathlib.Path, *args: str, hold: float = 0.0) -> subprocess.Popen:
    env = dict(os.environ, NEW_TWIN_HOLD_SECONDS=str(hold), PYTHONDONTWRITEBYTECODE="1")
    return subprocess.Popen(
        [sys.executable, str(SCRIPT), *args, "--repo", str(repo)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env,
    )


def quiet(*_a, **_k) -> None:
    pass


def ports(repo: pathlib.Path) -> dict:
    return json.loads((repo / "ports.json").read_text())["twins"]


def components(repo: pathlib.Path) -> dict:
    return {c["name"]: c for c in json.loads((repo / "components.json").read_text())["components"]}


# ---------------------------------------------------------------------------
# renames, drops, registration
# ---------------------------------------------------------------------------

def test_a_generated_twin_is_renamed_registered_and_stripped(repo):
    template_before = snapshot(repo, "ToyTwin")
    plan = new_twin.create(repo, "TakenName", "ToyTwin", out=quiet)
    new = repo / "TakenName"

    # Ports: one above the highest registered, skipping the reserved 5603.
    assert (plan.backend_port, plan.frontend_port) == (8603, 5604)
    assert ports(repo)["TakenName"] == {"frontend": 5604, "proxyDefault": 8603, "backend": 8603}
    assert ports(repo)["ToyTwin"] == {"frontend": 5601, "proxyDefault": 8601, "backend": 8601}

    # Every file that carried a port carries the new one, and none the old.
    vite = (new / "frontend/vite.config.ts").read_text()
    assert "port: 5604" in vite and "localhost:8603" in vite and ":8603 is taken" in vite
    assert "--port 8603" in (new / "scripts/start_backend.sh").read_text()
    stop = (new / "scripts/stop_all.sh").read_text()
    assert "kill_port 8603" in stop and "kill_port 5604" in stop
    main = (new / "backend/app/main.py").read_text()
    assert "FRONTEND_PORT = 5604" in main and "localhost:5604" in main
    for path in (p for p in new.rglob("*") if p.is_file() and p.suffix in {".ts", ".sh", ".json", ".html"}):
        assert not re.search(r"\b(8601|5601)\b", path.read_text()), path
    assert os.access(new / "scripts/start_backend.sh", os.X_OK) == os.access(
        repo / "ToyTwin/scripts/start_backend.sh", os.X_OK)

    # A number that only happens to equal a port is the engine's, and stays;
    # the same number written as a port in the same file moves.
    engine = (new / "backend/app/engine.py").read_text()
    assert "HEAT_W = 8601" in engine and "localhost:8603/api/count" in engine
    assert any("engine.py" in w and "8601" in w for w in plan.warnings)

    # Names: the workspace (its first choice is taken by Other), directory, title.
    assert json.loads((new / "frontend/package.json").read_text())["name"] == "taken-name-2-frontend"
    assert plan.package_name == "taken-name-2-frontend"
    assert "<title>Taken Name</title>" in (new / "frontend/index.html").read_text()
    assert 'TITLE = "Taken Name"' in main
    assert "<h1>Taken Name</h1>" in (new / "frontend/src/App.tsx").read_text()
    for path in (p for p in new.rglob("*") if p.is_file() and p.name != "README.md"
                 and p.name != new_twin.PLACEHOLDER_TEST and p.suffix != ".svg"):
        # The stub description and the placeholder messages say where the copy
        # came from; nothing else may.
        text = "\n".join(line for line in path.read_text().splitlines()
                         if "og:description" not in line and "PLACEHOLDER" not in line)
        assert "ToyTwin" not in text and "toy-visualizer-frontend" not in text, path
    assert "og:description" in (new / "frontend/index.html").read_text()
    assert "only goes up" not in (new / "frontend/index.html").read_text()

    # Left out: environments, build output, lockfiles, photographs and their
    # lock, generated files, and the template's prose about itself.
    for gone in ("backend/.venv", "backend/__pycache__", "frontend/node_modules", "frontend/dist",
                 "frontend/dist-static", "frontend/package-lock.json", "frontend/public/photos",
                 "frontend/public/hero.png", "frontend/public/thumb.svg", "photos.lock.json",
                 "images.json", "sources.json", "VERIFICATION.md"):
        assert not (new / gone).exists(), gone
    assert (new / "frontend/public/map.svg").exists(), "a drawn schematic is not a photograph"

    # The signature id is gone from the code, the tests and the smoke manifest.
    for path in new.rglob("*"):
        if path.is_file():
            assert "counts-only-up" not in path.read_text(), path
    assert plan.signature_placeholder == "placeholder-taken-name-signature-step"
    assert f'SIGNATURE_STEP_ID = "{plan.signature_placeholder}"' in (new / "backend/app/tour.py").read_text()
    assert f"#tour/{plan.signature_placeholder}" in (new / "frontend/smoke.json").read_text()

    # Photograph references are stripped, and the modules still import.
    probe = (
        "import json, app.anatomy as a, app.tour as t; print(json.dumps({"
        "'photos': t.PHOTOS, 'regions': t.PHOTO_REGIONS, 'ids': [s.photo_id for s in t.STEPS], "
        "'hero': a.HERO, 'map': a.MAP.url, 'region_photos': [r.photo for r in a.REGIONS]}))"
    )
    seen = json.loads(subprocess.run(
        [sys.executable, "-c", probe], cwd=new / "backend", check=True, capture_output=True, text=True,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
    ).stdout)
    assert seen == {"photos": [], "regions": {}, "ids": [None, None], "hero": None, "map": "/map.svg",
                    "region_photos": [None, None]}

    # The README is a stub that satisfies the lifecycle rule for `partial`.
    readme = (new / "README.md").read_text().splitlines()
    assert "## What's missing" in readme[:6] and new_twin.README_MARKER in readme
    assert "example.com" not in "\n".join(readme)

    # Registered: an EDITORIAL row, and components.json by the repo's generator.
    table = (repo / "scripts/gen_components.py").read_text()
    assert '"TakenName": ("server", "partial",' in table
    entry = components(repo)["TakenName"]
    assert (entry["status"], entry["family"], entry["backendPort"], entry["frontendPort"]) == \
        ("partial", "server", 8603, 5604)
    assert entry["description"].startswith(new_twin.DESCRIPTION_PREFIX)

    # A fixture outside the twin that its tests name is copied under the new name.
    assert json.loads((repo / "packages/twin-ui/test/fixtures/ledger-TakenName.json").read_text())["twin"] == "TakenName"

    # And the template is exactly as it was.
    assert snapshot(repo, "ToyTwin") == template_before
    assert not [p.name for p in repo.iterdir() if p.name.startswith(".new_twin")]


def test_the_generated_tests_fail_only_on_the_placeholders(repo):
    plan = new_twin.create(repo, "NewToy", "ToyTwin", out=quiet)
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rf", "--no-header"],
        cwd=repo / "NewToy/backend", capture_output=True, text=True,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
    )
    failed = re.findall(r"^FAILED (\S+)", proc.stdout, flags=re.M)
    assert failed, proc.stdout + proc.stderr
    assert all("::test_placeholder" in f for f in failed), failed
    names = {f.split("::", 1)[1] for f in failed}
    assert names == {
        "test_placeholder_module_still_makes_the_templates_claims[anatomy.py]",
        "test_placeholder_module_still_makes_the_templates_claims[engine.py]",
        "test_placeholder_module_still_makes_the_templates_claims[tour.py]",
        "test_placeholder_signature_tour_step_has_no_name_yet",
        "test_placeholder_readme_is_the_generator_stub",
        "test_placeholder_description_is_still_todo",
        "test_placeholder_photos__a_step_shows_a_photo_only_of_a_region_it_lights",
    }
    assert plan.photo_placeholders == ["test_tour.py::test_a_step_shows_a_photo_only_of_a_region_it_lights"]
    # The template's own tests came across and pass under the new name.
    assert re.search(r"7 failed, 5 passed", proc.stdout), proc.stdout
    assert "PLACEHOLDER" in proc.stdout

    # Doing the work clears a placeholder: it is not a test that can only fail.
    engine = repo / "NewToy/backend/app/engine.py"
    engine.write_text(engine.read_text() + "\n# NewToy's own engine now.\n")
    again = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rf", "--no-header",
         "-k", "claims and engine"],
        cwd=repo / "NewToy/backend", capture_output=True, text=True,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
    )
    assert again.returncode == 0, again.stdout


# ---------------------------------------------------------------------------
# the port lock
# ---------------------------------------------------------------------------

def test_two_concurrent_runs_get_distinct_ports_and_package_names(repo):
    # Each run holds the lock for a moment after allocating, so the two are
    # certain to overlap: without the lock both would read the same ports.json.
    a = run_cli(repo, "RaceOne", "--template", "ToyTwin", hold=0.4)
    b = run_cli(repo, "RaceTwo", "--template", "ToyTwin", hold=0.4)
    out_a, err_a = a.communicate(timeout=60)
    out_b, err_b = b.communicate(timeout=60)
    assert a.returncode == 0, err_a
    assert b.returncode == 0, err_b

    registry = ports(repo)
    one, two = registry["RaceOne"], registry["RaceTwo"]
    assert {one["backend"], two["backend"]} == {8603, 8604}
    assert {one["frontend"], two["frontend"]} == {5604, 5605}
    used = [v for entry in registry.values() for v in (entry["backend"], entry["frontend"])]
    assert len(used) == len(set(used)), registry

    names = {
        json.loads((repo / n / "frontend/package.json").read_text())["name"] for n in ("RaceOne", "RaceTwo")
    }
    assert names == {"race-one-frontend", "race-two-frontend"}
    for n in ("RaceOne", "RaceTwo"):
        vite = (repo / n / "frontend/vite.config.ts").read_text()
        assert f"port: {registry[n]['frontend']}" in vite and f"localhost:{registry[n]['backend']}" in vite
    # Neither run lost the other's registration.
    assert {"RaceOne", "RaceTwo"} <= set(components(repo))
    table = (repo / "scripts/gen_components.py").read_text()
    assert '"RaceOne"' in table and '"RaceTwo"' in table


def test_two_concurrent_runs_for_one_name_make_one_twin(repo):
    a = run_cli(repo, "SameName", "--template", "ToyTwin", hold=0.3)
    b = run_cli(repo, "SameName", "--template", "ToyTwin", hold=0.3)
    a.communicate(timeout=60)
    _, err_b = b.communicate(timeout=60)
    assert sorted([a.returncode, b.returncode]) == [0, 1]
    assert list(ports(repo)).count("SameName") == 1
    assert (repo / "scripts/gen_components.py").read_text().count('"SameName"') == 1
    assert not [p.name for p in repo.iterdir() if p.name.startswith(".new_twin")]


def test_the_allocator_skips_everything_already_held():
    registry = {
        "twins": {
            "A": {"frontend": 5000, "proxyDefault": 8000, "backend": 8000},
            # A historical collision and a frontend port inside the backend range.
            "B": {"frontend": 8002, "proxyDefault": 8001, "backend": 8001},
            "C": {"frontend": 5000, "proxyDefault": 8000, "backend": 8000},
        },
        "reserved": {"pages": 8003},
    }
    assert new_twin.allocate_ports(registry) == (8004, 8005)


# ---------------------------------------------------------------------------
# dry run, refusals, rollback
# ---------------------------------------------------------------------------

def test_a_dry_run_writes_nothing(repo):
    before = snapshot(repo)
    lines: list[str] = []
    plan = new_twin.create(repo, "DryToy", "ToyTwin", dry_run=True, out=lines.append)
    assert snapshot(repo) == before
    assert sorted(p.name for p in repo.iterdir()) == sorted({k.split("/")[0] for k in before})
    text = "\n".join(lines)
    assert "8603" in text and "5604" in text and "dry-toy-frontend" in text and "nothing was written" in text
    assert (plan.backend_port, plan.frontend_port) == (8603, 5604)


@pytest.mark.parametrize("name, template, why", [
    ("ToyTwin", "ToyTwin", "already exists"),
    ("Other", "ToyTwin", "already exists"),
    ("lowercase", "ToyTwin", "not a component name"),
    ("Has-Dash", "ToyTwin", "not a component name"),
    ("NewOne", "Missing", "is not a twin"),
])
def test_refusals_change_nothing(repo, name, template, why):
    before = snapshot(repo)
    with pytest.raises(new_twin.NewTwinError, match=why):
        new_twin.create(repo, name, template, out=quiet)
    assert snapshot(repo) == before


def test_a_failed_registration_is_rolled_back(repo):
    before = snapshot(repo)
    (repo / "FAIL_GENERATOR").write_text("")
    with pytest.raises(new_twin.NewTwinError, match="gen_components.py failed"):
        new_twin.create(repo, "Doomed", "ToyTwin", out=quiet)
    (repo / "FAIL_GENERATOR").unlink()
    assert snapshot(repo) == before
    assert not (repo / "Doomed").exists()
    assert not [p.name for p in repo.iterdir() if p.name.startswith(".new_twin")]
    # The ports it had allocated are free again.
    assert new_twin.create(repo, "Second", "ToyTwin", dry_run=True, out=quiet).backend_port == 8603


def test_the_cli_defaults_to_its_own_repo_and_repo_overrides_it(repo):
    assert new_twin.DEFAULT_REPO == ROOT
    real_ports = (ROOT / "ports.json").read_text()
    proc = run_cli(repo, "CliToy", "--template", "ToyTwin", "--dry-run")
    out, err = proc.communicate(timeout=60)
    assert proc.returncode == 0, err
    assert str(repo) in out and "8603" in out
    assert (ROOT / "ports.json").read_text() == real_ports
    assert not (ROOT / "CliToy").exists()


# ---------------------------------------------------------------------------
# the pieces that edit source
# ---------------------------------------------------------------------------

def test_the_editorial_row_lands_in_the_real_table():
    """The fixture's gen_components.py is a stand-in; the row must also go into
    the real one, as valid Python, without disturbing any other row."""
    text = (ROOT / "scripts/gen_components.py").read_text()
    updated = new_twin.insert_editorial(
        text, "ZzGenerated", "platform", "partial", 'TODO: a "quoted" description.', "GPU")
    before, after = {}, {}
    exec(compile(text, "gen_components.py", "exec"), {"__file__": str(ROOT / "scripts/gen_components.py"), "__name__": "x"}, before)
    exec(compile(updated, "gen_components.py", "exec"), {"__file__": str(ROOT / "scripts/gen_components.py"), "__name__": "x"}, after)
    assert after["EDITORIAL"]["ZzGenerated"] == ("platform", "partial", 'TODO: a "quoted" description.')
    assert {k: v for k, v in after["EDITORIAL"].items() if k != "ZzGenerated"} == before["EDITORIAL"]
    assert list(after["EDITORIAL"])[-1] == "ZzGenerated"
    assert new_twin.editorial_names(updated) == set(after["EDITORIAL"])
    with pytest.raises(new_twin.NewTwinError, match="already has an EDITORIAL row"):
        new_twin.insert_editorial(updated, "ZzGenerated", "platform", "partial", "x", "GPU")


def test_photo_stripping_handles_non_ascii_source_and_keeps_what_it_should():
    source = textwrap.dedent('''\
        NOTE = "极客湾 — a credit before the photos, so byte and character offsets differ"
        P_A = Photo(url="/photos/a.webp", credit="极客湾")
        P_SVG = Photo(url="/drawn.svg", credit="drawn")
        PHOTOS = [TourPhoto(id="a", url="/photos/a.webp"), TourPhoto(id="b", url="/kept.svg")]
        BY_ID = {"a": ["r1"], "b": ["r2"]}
        PAIR = (TourPhoto(id="c", url="/x.jpg"), 1)
        _DIR = "/photos"
        P_F = Photo(url=f"{_DIR}/f.webp", credit="an f-string url")
        STEPS = [Step(id="s1", photo_id="a"), Step(id="s2", photo_id="b"), Step(id="s3", photo_id="c")]
        ''').encode()
    out, removed = new_twin.strip_photos_source(source, frozenset({"/x.jpg"}))
    text = out.decode()
    assert removed == {"a", "c"}
    assert 'NOTE = "极客湾 — a credit before the photos' in text
    assert "P_A = None" in text and 'P_SVG = Photo(url="/drawn.svg", credit="drawn")' in text
    assert 'PHOTOS = [TourPhoto(id="b", url="/kept.svg")]' in text
    assert 'BY_ID = {"b": ["r2"]}' in text
    assert "PAIR = (1,)" in text
    assert "P_F = None" in text
    assert 'photo_id=None), Step(id="s2", photo_id="b"), Step(id="s3", photo_id=None)' in text
    assert new_twin.photo_literals(out, frozenset({"/x.jpg"})) == []


def test_a_test_that_only_passes_the_photo_table_along_is_not_a_photo_test():
    source = textwrap.dedent('''\
        def test_tour_invariants():
            check(TOUR, photo_regions=app.tour.PHOTO_REGIONS)


        def test_photos_are_credited():
            """Every picture has a credit."""
            assert all(p.credit for p in TOUR.photos)
        ''')
    out, names = new_twin.placeholder_photo_tests(source, set(), "ToyTwin")
    assert names == ["test_photos_are_credited"]
    assert "def test_tour_invariants():" in out
    assert "def test_placeholder_photos__photos_are_credited():" in out
    # The failure comes after the docstring, and the old body is kept below it.
    body = out.split("def test_placeholder_photos__photos_are_credited():")[1]
    assert body.index('"""Every picture') < body.index("raise AssertionError") < body.index("assert all(")


def test_names_become_package_names_and_titles():
    assert new_twin.kebab("DellPowerEdgeXE9712") == "dell-power-edge-xe9712"
    assert new_twin.kebab("NvidiaGeForceRTX5090") == "nvidia-ge-force-rtx5090"
    assert new_twin.spaced("DellPowerStoreElite") == "Dell Power Store Elite"
