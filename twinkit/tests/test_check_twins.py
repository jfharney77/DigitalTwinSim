"""tools/check_twins.py passes on this repo and still sees what it is for (IMP-1208)."""

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_twins", ROOT / "tools" / "check_twins.py")
check_twins = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_twins)


def test_every_twin_conforms(capsys):
    assert check_twins.main() == 0, capsys.readouterr().out


def _hub(tmp_path, page, names):
    (tmp_path / "index.html").write_text(page)
    (tmp_path / "components.json").write_text(json.dumps({"components": [{"name": n} for n in names]}))
    problems = []
    check_twins.check_hub(tmp_path, {"A": {}, "B": {}}, problems)
    return problems


def test_the_hub_must_read_the_registry_and_the_registry_must_hold_every_twin(tmp_path):
    page = 'fetch("components.json", {})'
    assert _hub(tmp_path, page, ["A", "B"]) == []
    assert len(_hub(tmp_path, page, ["A"])) == 1
    assert len(_hub(tmp_path, "<p>A list typed by hand: A, B</p>", ["A", "B"])) == 1


def test_a_wrong_vite_port_is_seen():
    problems = []
    check_twins.check_twin("PhysicsFabric", {"frontend": 1, "backend": 8034}, problems)
    assert problems == ["PhysicsFabric: vite port 5207 != registry 1"]
