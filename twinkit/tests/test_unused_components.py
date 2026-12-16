"""DCI-340: tools/check_twins.py flags a component file nothing imports."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("check_twins", ROOT / "tools" / "check_twins.py")
check_twins = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_twins)


def _problems(root, allowed=None):
    problems = []
    check_twins.check_components(root, {"Toy"}, allowed or {}, problems)
    return problems


@pytest.fixture
def toy(tmp_path):
    comps = tmp_path / "Toy" / "frontend" / "src" / "components"
    comps.mkdir(parents=True)
    (comps / "Panel.tsx").write_text("export function Panel() { return null; }\n")
    return tmp_path


def _app(root, text, name="App.tsx"):
    (root / "Toy" / "frontend" / "src" / name).write_text(text + "\n")


@pytest.mark.parametrize("line", [
    'import { Panel } from "./components/Panel";',
    "import Panel from './components/Panel.tsx';",
    'import {\n  Panel,\n} from "./components/Panel";',
    'const Panel = lazy(() => import("./components/Panel"));',
])
def test_an_imported_component_passes(toy, line):
    _app(toy, line)
    assert _problems(toy) == []


@pytest.mark.parametrize("line", [
    "",
    '// import { Panel } from "./components/Panel";',
    'import { SidePanel } from "./components/SidePanel";',
    'import { PanelRow } from "./components/PanelRow";',
])
def test_a_dead_component_fails_naming_twin_and_file(toy, line):
    _app(toy, line)
    (problem,) = _problems(toy)
    assert problem.startswith("Toy: ") and "components/Panel.tsx" in problem


def test_an_import_from_its_own_test_does_not_count(toy):
    _app(toy, 'import { Panel } from "./components/Panel";', "Panel.test.tsx")
    assert len(_problems(toy)) == 1


def test_an_allow_listed_dead_component_passes(toy):
    assert _problems(toy, {"Toy/Panel": "kept for a reason"}) == []


def test_an_allow_list_entry_needs_a_reason(toy):
    (problem,) = _problems(toy, {"Toy/Panel": " "})
    assert "no reason" in problem


def test_an_allow_listed_component_that_is_imported_is_stale(toy):
    _app(toy, 'import { Panel } from "./components/Panel";')
    (problem,) = _problems(toy, {"Toy/Panel": "kept"})
    assert "Toy/Panel is stale, it is imported now" in problem


def test_an_allow_listed_component_that_is_deleted_is_stale(toy):
    (toy / "Toy/frontend/src/components/Panel.tsx").unlink()
    (problem,) = _problems(toy, {"Toy/Panel": "kept"})
    assert "Toy/Panel is stale, the file is gone" in problem


def test_the_repo_has_no_unlisted_or_stale_component():
    twins = json.loads((ROOT / "ports.json").read_text())["twins"]
    allowed = json.loads(check_twins.UNUSED_COMPONENTS.read_text())["allow"]
    problems = []
    check_twins.check_components(ROOT, twins, allowed, problems)
    assert problems == []
