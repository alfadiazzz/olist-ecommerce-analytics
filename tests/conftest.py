from pathlib import Path

import duckdb
import pytest

from scripts.build_db import build_db

FIXTURE_RAW = Path(__file__).parent / "fixtures" / "raw"


@pytest.fixture
def con(tmp_path):
    db = tmp_path / "fixture.duckdb"
    build_db(FIXTURE_RAW, db)
    c = duckdb.connect(str(db), read_only=True)
    yield c
    c.close()
