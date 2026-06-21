import sqlite3
from typing import Dict, Any, List
from app.core.vcs import SchemaVersionControl
from app.core.inspector import DatabaseInspector
from app.core.diff import SchemaDiffEngine
from app.core.compiler import SQLDDLCompiler

def run_automated_migration_loop(db_path: str, storage_dir: str = "sschema_history") -> Dict[str, Any]:
    vcs = SchemaVersionControl(storage_dir=storage_dir)
    history = vcs.get_history()

    if not history:
        return {"status": "ignored", "detail": "No version control history found."}

    latest_commit = history[0]
    target_schema = latest_commit.get("schema", {})

    inspector = DatabaseInspector(db_path=db_path)
    live_schema = inspector.extract_full_schema()

    diff_engine = SchmeaDiffEngine()
    delta = diff_engine.compare_schemas(
        current_schema=live_schema,
        target_schema=target_schema
    )

    compiler = SQLDDLCompiler()
    migration_statements = compiler.generate_migration_script(
        diff=delta,
        live_schema=live_schema
    )

    if not migration_statements:
        return {"status": "synchronized", "detail": "Database structure is already up to date."}

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys = OFF;")
        script = "\n".join(migration_statements)
        cursor.executescript(script)
        conn.commit()
        return {
            "status": "success",
            "commit_id": latest_commit.get("id"),
            "applied_statements": len(migration_statements)
        }
    except sqlitw3.Error as e:
        conn.rollback()
        raise e
    finally:
        conn.close()
