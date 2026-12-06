from pathlib import Path
import sqlite3
import pandas as pd
from core.database import initialize_database, query_competitors, read_sources
from core.config import DATA_DIR


def test_local_database_initialize_and_repeated_import(tmp_path):
    path=tmp_path / "mock_competitors.db"
    assert initialize_database(path,DATA_DIR / "competitors.csv")==6
    assert path.exists()
    assert initialize_database(path,DATA_DIR / "competitors.csv")==6
    df=query_competitors(db_path=path)
    assert len(df)==6
    assert set(df["brand"])=={"Narwal","Ecovacs","Roborock"}
    assert df["currency"].eq("PLN").all()
    assert df["source_url"].str.startswith("https://").all()
    assert df["reference_price"].notna().all()
    assert len(set(df["model"]))==6


def test_sql_filters_are_parameterized_no_injection(tmp_path):
    path=tmp_path / "sample.db"
    initialize_database(path,DATA_DIR / "competitors.csv")
    assert len(query_competitors(db_path=path,brands=["Ecovacs"]))==2
    assert query_competitors(db_path=path,brands=[]).empty
    assert query_competitors(db_path=path,brands=["Narwal' OR 1=1 --"]).empty
    assert len(query_competitors(db_path=path))==6


def test_market_price_stats_are_only_sample_stats(tmp_path):
    path=tmp_path / "sample.db"
    initialize_database(path,DATA_DIR / "competitors.csv")
    df=query_competitors(db_path=path)
    assert df["reference_price"].median()==1999
    assert df["reference_price"].mean()==2099
    assert df["reference_price"].min()==1499
    assert df["reference_price"].max()==2699


def test_sources_have_real_links_and_date():
    sources=read_sources()
    assert len(sources)>=7
    assert sources["source_url"].astype(str).str.startswith("https://").all()
    assert sources["checked_on"].astype(str).eq("2026-12-06").all()
    assert (sources["kind"]=="官方税务").any()
