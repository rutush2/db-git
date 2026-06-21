import sqlite3
from typing import Dict, Any
from app.core.vcs import SchemaVersionControl
from app.core.inspector import DatabaseInspector
from app.core.diff import SchemaDiffEngine
from app.core.compiler import SQLDDLCompiler

def execute_rollback(target_commit_id: str, db_path: str, storage_dir: str = "schema_history") -> None:
    vcs = SchemaVersionControl(storage_dir=storage_dir)
    target_schema = vcs.get_rollback_target_schema(target_commit_id)

    inspector = DatabaseInspector(db_path=db_path)
    live_schema = inspector.extract_full_schema()

    diff_engine = SchemaDiffEngine()
    reverse_diff = diff_engine.compare_schemas(
        current_schema=live_schema,
        target_schema=target_schema
    )

    compiler = SQLDDLCompiler()
    rollback_sql_statements = compiler.generate_migration_script(
        diff=reverse_diff,
        live_schema=live_schema
    )

    if rollback_sql_statements:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys = OFF;")
            for statement in rollback_sql_statements:
                cursor.execute(statement)
            conn.commit()
        except sqlite3.Error as e:
            conn.rollback()
            raise e
        finally:
            conn.close()