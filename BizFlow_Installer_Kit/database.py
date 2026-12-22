import os
import re
import shutil
import sqlite3
import sys
from pathlib import Path

class SQLiteCursor:
    def __init__(self, cursor): self._cursor = cursor
    def execute(self, query, params=None):
        query = re.sub(r"\bNOW\s*\(\)", "CURRENT_TIMESTAMP", query, flags=re.I)
        query = re.sub(r"\s+FOR\s+UPDATE\b", "", query, flags=re.I)
        query = query.replace("%s", "?")
        self._cursor.execute(query, params or ())
        return self
    def fetchone(self): return self._cursor.fetchone()
    def fetchall(self): return self._cursor.fetchall()
    @property
    def lastrowid(self): return self._cursor.lastrowid
    def close(self): self._cursor.close()

class SQLiteConnection:
    def __init__(self, path):
        self._conn = sqlite3.connect(path, timeout=30)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.execute("PRAGMA busy_timeout=30000")
    def cursor(self, dictionary=False): return SQLiteCursor(self._conn.cursor())
    def commit(self): self._conn.commit()
    def rollback(self): self._conn.rollback()
    def close(self): self._conn.close()
    def is_connected(self): return True

def resource_path(*parts):
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base.joinpath(*parts)

class Database:
    def __init__(self):
        base = Path(os.getenv("LOCALAPPDATA") or Path.home()) / "BizFlow"
        base.mkdir(parents=True, exist_ok=True)
        self.path = base / "bizflow.db"
        if not self.path.exists():
            bundled = resource_path("data", "bizflow.db")
            if bundled.exists():
                shutil.copy2(bundled, self.path)
            else: self._create_empty_database()
    def _create_empty_database(self):
        bundled = resource_path("data", "bizflow.db")
        if bundled.exists(): shutil.copy2(bundled, self.path)
        else: sqlite3.connect(self.path).close()
    def get_connection(self): return SQLiteConnection(str(self.path))
    def test_connection(self):
        try:
            with sqlite3.connect(self.path) as conn: conn.execute("SELECT 1")
            return True
        except sqlite3.Error as error:
            print(f"Koneksi database gagal: {error}")
            return False
    def fetch_all(self, query, params=None):
        conn=self.get_connection(); cur=conn.cursor(dictionary=True)
        try: cur.execute(query,params); return [dict(row) for row in cur.fetchall()]
        finally: cur.close(); conn.close()
    def fetch_one(self, query, params=None):
        conn=self.get_connection(); cur=conn.cursor(dictionary=True)
        try:
            cur.execute(query,params); row=cur.fetchone(); return dict(row) if row else None
        finally: cur.close(); conn.close()
    def execute(self, query, params=None):
        conn=self.get_connection(); cur=conn.cursor()
        try: cur.execute(query,params); conn.commit(); return cur.lastrowid
        except sqlite3.Error: conn.rollback(); raise
        finally: cur.close(); conn.close()

db=Database()
Error=sqlite3.Error
IntegrityError=sqlite3.IntegrityError
