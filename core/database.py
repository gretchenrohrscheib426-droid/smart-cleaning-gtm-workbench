"""SQLite 可重复初始化 + 基于参数化 SQL 的离线竞品查询。"""
import csv
import sqlite3
from pathlib import Path
import pandas as pd
from .config import DB_PATH, DATA_DIR

CSV_FIELDS = [
    "id", "brand", "model", "core_features", "tier", "full_station", "listed_price",
    "promo_price", "currency", "vat_status", "availability", "data_kind", "observed_on",
    "promotion_period", "source_url", "source_id", "source_note",
]


def connect(db_path: Path = DB_PATH):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(str(db_path))


def initialize_database(db_path: Path = DB_PATH, csv_path: Path = DATA_DIR / "competitors.csv") -> int:
    with connect(db_path) as con:
        return _populate_database(con, csv_path)


def _populate_database(con, csv_path: Path) -> int:
    """Initialize only an explicitly owned database or an in-memory fallback."""
    con.execute("""CREATE TABLE IF NOT EXISTS competitors (
        id TEXT PRIMARY KEY, brand TEXT NOT NULL, model TEXT NOT NULL, core_features TEXT,
        tier TEXT, full_station TEXT, listed_price REAL, promo_price REAL, currency TEXT,
        vat_status TEXT, availability TEXT, data_kind TEXT, observed_on TEXT,
        promotion_period TEXT, source_url TEXT NOT NULL, source_id TEXT, source_note TEXT
    )""")
    con.execute("CREATE INDEX IF NOT EXISTS idx_competitors_brand ON competitors(brand)")
    with open(csv_path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows or set(CSV_FIELDS) - set(rows[0]):
        raise ValueError("公开竞品 CSV 缺少必要列")
    con.execute("DELETE FROM competitors")
    for row in rows:
        values = [row[key] if row.get(key) not in ("", None) else None for key in CSV_FIELDS]
        for key in ("listed_price", "promo_price"):
            idx = CSV_FIELDS.index(key)
            if values[idx] is not None:
                values[idx] = float(values[idx])
        con.execute(f"INSERT INTO competitors ({','.join(CSV_FIELDS)}) VALUES ({','.join('?' for _ in CSV_FIELDS)})", values)
    return len(rows)


def query_competitors(*, db_path: Path = DB_PATH, brands: list[str] | None = None,
                      tiers: list[str] | None = None, models: list[str] | None = None,
                      availability: list[str] | None = None) -> pd.DataFrame:
    query = "SELECT * FROM competitors WHERE 1=1"
    parameters: list[str] = []
    for col, allowed in (("brand", brands), ("tier", tiers), ("model", models), ("availability", availability)):
        if allowed is not None:
            if not allowed:
                return pd.DataFrame(columns=CSV_FIELDS + ["reference_price"])
            query += f" AND {col} IN ({','.join('?' for _ in allowed)})"
            parameters.extend(allowed)
    query += " ORDER BY COALESCE(promo_price, listed_price), brand, model"
    # Public queries never create or modify files shared by app visitors.
    if db_path.exists():
        con = sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)
    else:
        con = sqlite3.connect(":memory:")
        _populate_database(con, DATA_DIR / "competitors.csv")
    try:
        df = pd.read_sql_query(query, con, params=parameters)
    finally:
        con.close()
    if not df.empty:
        df["reference_price"] = df["promo_price"].fillna(df["listed_price"])
    else:
        df["reference_price"] = pd.Series(dtype=float)
    return df


def read_sources() -> pd.DataFrame:
    """原始来源簿保留不变，动态加上独立核验状态供页面/Excel同步使用。"""
    from .verification import read_verifications, PENDING
    sources = pd.read_csv(DATA_DIR / "source_register.csv", encoding="utf-8-sig").fillna("")
    checks = read_verifications()[["source_id", "verification_status", "verified_on", "verification_note"]]
    result = sources.merge(checks, on="source_id", how="left", validate="one_to_one")
    result["verification_status"] = result["verification_status"].fillna("非报价来源")
    result["verified_on"] = result["verified_on"].fillna("")
    result["verification_note"] = result["verification_note"].fillna("")
    audit_path = DATA_DIR / "source_audit_20261206.csv"
    if audit_path.exists():
        audit = pd.read_csv(audit_path, encoding="utf-8-sig").drop(columns=["id"])
        result = result.merge(audit, on="source_id", how="left", validate="one_to_one").fillna("")
    return result
