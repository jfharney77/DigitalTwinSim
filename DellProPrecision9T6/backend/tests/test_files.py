"""README, sources.json, the smoke manifest and the page title repeat the backend's data."""

from pathlib import Path

from twinkit.oneidea_files import assert_files_current


def test_the_written_files_still_say_what_the_backend_says():
    assert_files_current(Path(__file__).resolve().parents[2])
