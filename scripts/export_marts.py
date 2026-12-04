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


def export_marts(db_path: Path, out_dir: Path) -> list[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    with duckdb.connect(str(db_path), read_only=True) as con:
        for sql in sorted(SQL_DIR.glob("[0-9][0-9]_*.sql")):
            if sql.name.startswith("00_"):  # view definitions, not marts
                continue
            out = out_dir / f"{sql.stem[3:]}.parquet"
            run_sql(con, sql).to_parquet(out, index=False)
            written.append(out)
    return written


if __name__ == "__main__":
    for p in export_marts(ROOT / "olist.duckdb", ROOT / "app" / "data"):
        print(f"wrote {p.relative_to(ROOT)}")
