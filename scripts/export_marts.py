"""Run the analysis SQL files and export their results."""
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql"


def run_sql(con: duckdb.DuckDBPyConnection, path: Path) -> pd.DataFrame:
    return con.execute(Path(path).read_text()).df()


def run_mart(con: duckdb.DuckDBPyConnection, name: str) -> pd.DataFrame:
    matches = [p for p in sorted(SQL_DIR.glob(f"[0-9][0-9]_{name}.sql")) if not p.name.startswith("00_")]
    if len(matches) != 1:
        raise FileNotFoundError(f"Expected one sql/NN_{name}.sql, found {len(matches)}")
    return run_sql(con, matches[0])
