"""Load the raw Olist CSVs into a local DuckDB file and create the base views."""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
BASE_SQL = ROOT / "sql" / "00_base.sql"


def table_name(csv: Path) -> str:
    return csv.stem.removeprefix("olist_").removesuffix("_dataset")


def build_db(raw_dir: Path, db_path: Path) -> None:
    csvs = sorted(Path(raw_dir).glob("*.csv"))
    if not csvs:
        raise FileNotFoundError(f"No CSV files in {raw_dir}. Download the Olist dataset from Kaggle first.")
    db_path = Path(db_path)
    db_path.unlink(missing_ok=True)
    with duckdb.connect(str(db_path)) as con:
        for csv in csvs:
            name = table_name(csv)
            con.execute(f"CREATE TABLE {name} AS SELECT * FROM read_csv_auto(?, header=true)", [str(csv)])
            # The real translation CSV starts with a UTF-8 BOM that can leak into the first column name.
            first = con.execute(f"SELECT column_name FROM (DESCRIBE {name}) LIMIT 1").fetchone()[0]
            if first.startswith("﻿"):
                con.execute(f'ALTER TABLE {name} RENAME COLUMN "{first}" TO "{first.lstrip(chr(0xFEFF))}"')
        con.execute(BASE_SQL.read_text())


if __name__ == "__main__":
    build_db(ROOT / "data" / "raw", ROOT / "olist.duckdb")
    print("Built olist.duckdb")
