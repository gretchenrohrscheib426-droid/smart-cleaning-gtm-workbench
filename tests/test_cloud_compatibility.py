from pathlib import Path
import hashlib
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from core.database import initialize_database, query_competitors
from core.config import DATA_DIR

def test_missing_database_queries_csv_in_memory_without_disk_write(tmp_path):
    path=tmp_path/'absent'/'競品 数据.sqlite3'
    assert len(query_competitors(db_path=path))==6
    assert not path.parent.exists()

def test_existing_database_public_queries_are_readonly(tmp_path):
    path=tmp_path/'競品 数据.sqlite3'
    initialize_database(path,DATA_DIR/'competitors.csv')
    before=hashlib.sha256(path.read_bytes()).hexdigest()
    with ThreadPoolExecutor(max_workers=4) as pool:
        sizes=list(pool.map(lambda _:len(query_competitors(db_path=path)),range(12)))
    assert sizes==[6]*12
    assert hashlib.sha256(path.read_bytes()).hexdigest()==before
    assert not list(tmp_path.glob('*-journal'))
