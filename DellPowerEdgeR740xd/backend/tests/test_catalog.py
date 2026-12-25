"""Options and build sheets resolve against each other and the map."""

from app.anatomy import ANATOMY
from app.catalog import CATALOG
from app.usecases import USE_CASES
from twinkit.poweredge_checks import assert_catalog


def test_catalog_and_build_sheets_resolve():
    assert_catalog(CATALOG, USE_CASES, ANATOMY)
