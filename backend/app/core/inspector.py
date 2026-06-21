import sqlite3
from typing import Dict, List, Any


class DatabaseInspector:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def _get_connection(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def get_table_names(self) -> List[str]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
            return [row[0] for row in cursor.fetchall()]

    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"PRAGMA table_info({table_name});")
            columns_raw = cursor.fetchall()

            cursor.execute(f"PRAGMA index_list({table_name});")
            indexes_raw = cursor.fetchall()

        columns = {}
        for col in columns_raw:
            columns[col[1]] = {
                "type": col[2],
                "notnull": bool(col[3]),
                "default_value": col[4],
                "pk": bool(col[5])
            }

        indexes = {}
        for idx in indexes_raw:
            indexes[idx[1]] = {
                "unique": bool(idx[2])
            }

        return {
            "columns": columns,
            "indexes": indexes
        }

    def extract_full_schema(self) -> Dict[str, Any]:
        tables = self.get_table_names()
        full_schema = {}
        for table in tables:
            full_schema[table] = self.get_table_schema(table)
        return full_schema