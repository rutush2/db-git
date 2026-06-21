from fastapi import APIRouter, HTTPException, Request, Depends
from datetime import datetime
from pydantic import BaseModel
from typing import Dict, List, Optional
import json
import traceback
import sys

router = APIRouter()


class ColumnModel(BaseModel):
    name: str
    type: str
    notnull: bool = False
    pk: bool = False


class TableModel(BaseModel):
    table_name: str
    columns: List[ColumnModel]


def get_inspector(request: Request):
    return request.app.state.inspector


def get_vcs(request: Request):
    return request.app.state.vcs


def get_diff_engine(request: Request):
    return request.app.state.diff_engine


def get_ddl_compiler(request: Request):
    return request.app.state.ddl_compiler


@router.get("/status")
async def get_status():
    return {"status": "healthy"}


@router.get("/inspect")
async def inspect_db(inspector=Depends(get_inspector)):
    try:
        schema = inspector.extract_full_schema()
        return {"schema": schema if isinstance(schema, dict) else {}}
    except Exception as e:
        print("!!! INSPECT CRASH !!!", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/create-table")
async def create_custom_table(payload: TableModel, inspector=Depends(get_inspector), vcs=Depends(get_vcs)):
    table_name = payload.table_name.strip().lower()
    if not table_name:
        raise HTTPException(status_code=400, detail="Table name attribute cannot be left blank.")
    if not payload.columns:
        raise HTTPException(status_code=400, detail="Table architecture requires at least one column tracking element.")

    column_clauses = []
    for col in payload.columns:
        col_name = col.name.strip().lower()
        if not col_name:
            continue
        clause = f"{col_name} {col.type.upper()}"
        if col.pk:
            clause += " PRIMARY KEY"
        if col.notnull and not col.pk:
            clause += " NOT NULL"
        column_clauses.append(clause)

    sql = f"CREATE TABLE {table_name} (\n    " + ",\n    ".join(column_clauses) + "\n);"

    try:
        if hasattr(inspector, "execute_ddl"):
            inspector.execute_ddl(sql)
        else:
            conn = inspector._get_connection()
            cursor = conn.cursor()
            cursor.execute(sql)
            conn.commit()
            conn.close()

        current_schema = inspector.extract_full_schema() or {}
        vcs.commit(current_schema, f"Added table {table_name} via Playground UI panel.")

        return {"status": "success", "generated_sql": sql}
    except Exception as e:
        print("!!! PLAYGROUND FABRICATION ENGINE CRASH !!!", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        raise HTTPException(status_code=500, detail=f"Database compiler compilation error: {str(e)}")


@router.post("/commit")
async def create_version_commit(request: Request, inspector=Depends(get_inspector), vcs=Depends(get_vcs)):
    try:
        body_bytes = await request.body()
        payload = json.loads(body_bytes.decode("utf-8")) if body_bytes else {}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON payload format: {str(e)}")

    message = payload.get("message", "").strip()
    if not message:
        message = f"Auto Commit {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

    try:
        current_schema = inspector.extract_full_schema() or {}
        commit_id = vcs.commit(current_schema, message)
        return {"status": "success", "commit_id": commit_id}
    except Exception as e:
        print("!!! VCS CORE ENGINE WRITE CRASH !!!", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        raise HTTPException(status_code=500, detail=f"Internal system tracking write error: {str(e)}")


@router.get("/history")
async def get_commit_history(vcs=Depends(get_vcs)):
    try:
        history = vcs.get_history()
        return {"history": history if isinstance(history, list) else []}
    except Exception as e:
        print("!!! HISTORY LOG RETRIEVAL CRASH !!!", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/diff/{commit_id}")
async def get_schema_diff(commit_id: str, inspector=Depends(get_inspector), vcs=Depends(get_vcs), diff_engine=Depends(get_diff_engine), compiler=Depends(get_ddl_compiler)):
    try:
        target_version = vcs.get_rollback_target_schema(commit_id)

        if not target_version:
            raise HTTPException(status_code=404, detail=f"Version tracking snapshot [{commit_id}] not found.")

        target_schema = target_version.get("schema", target_version) if isinstance(target_version, dict) else {}
        current_schema = inspector.extract_full_schema() or {}

        diffs = diff_engine.compare_schemas(current_schema, target_schema)
        sql_list = compiler.generate_migration_script(diffs, live_schema=current_schema)
        sql_script = "\n".join(sql_list) if isinstance(sql_list, list) else sql_list

        return {"commit_id": commit_id, "sql_script": sql_script or "-- Database architectures match perfectly."}
    except Exception as e:
        print("!!! DIFF ANALYSIS PIPELINE CRASH !!!", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        raise HTTPException(status_code=500, detail=f"Engine compilation trace dropped: {str(e)}")


@router.post("/execute-migration")
async def run_migration(request: Request, inspector=Depends(get_inspector)):
    try:
        body_bytes = await request.body()
        payload = json.loads(body_bytes.decode("utf-8")) if body_bytes else {}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON payload format: {str(e)}")

    sql = payload.get("sql", "").strip()
    if not sql or sql.startswith("--"):
        return {"status": "success", "detail": "No executable changes detected."}

    try:
        if hasattr(inspector, "execute_ddl"):
            inspector.execute_ddl(sql)
        else:
            conn = inspector._get_connection()
            cursor = conn.cursor()
            cursor.executescript(sql)
            conn.commit()
            conn.close()
        return {"status": "success"}
    except Exception as e:
        print("!!! DDL EXECUTION CRASH !!!", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        raise HTTPException(status_code=500, detail=f"Database compiler thrown error: {str(e)}")


@router.post("/rollback")
async def run_rollback(request: Request, inspector=Depends(get_inspector), vcs=Depends(get_vcs), diff_engine=Depends(get_diff_engine), compiler=Depends(get_ddl_compiler)):
    try:
        body_bytes = await request.body()
        payload = json.loads(body_bytes.decode("utf-8")) if body_bytes else {}
    except Exception:
        payload = {}

    commit_id = payload.get("commit_id")
    if not commit_id:
        try:
            history = vcs.get_history()
            if history and isinstance(history, list):
                first_node = history[0]
                commit_id = first_node.get("id") if isinstance(first_node, dict) else getattr(first_node, "id", None)
        except Exception:
            pass

    if not commit_id:
        raise HTTPException(status_code=400, detail="Required 'commit_id' parameter context missing from request body.")

    try:
        target_version = vcs.get_rollback_target_schema(commit_id)

        if not target_version:
            raise HTTPException(status_code=404, detail=f"Target tracking snapshot [{commit_id}] not found.")

        target_schema = target_version.get("schema", target_version) if isinstance(target_version, dict) else {}
        current_schema = inspector.extract_full_schema() or {}

        diffs = diff_engine.compare_schemas(current_schema, target_schema)
        sql_list = compiler.generate_migration_script(diffs, live_schema=current_schema)
        rollback_script = "\n".join(sql_list) if isinstance(sql_list, list) else sql_list

        if rollback_script and rollback_script.strip() and not rollback_script.startswith("--"):
            if hasattr(inspector, "execute_ddl"):
                inspector.execute_ddl(rollback_script)
            else:
                conn = inspector._get_connection()
                cursor = conn.cursor()
                cursor.executescript(rollback_script)
                conn.commit()
                conn.close()

        return {"status": "success", "rollback_target": commit_id}
    except Exception as e:
        print("!!! SYSTEM ROLLBACK CRASH !!!", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        raise HTTPException(status_code=500, detail=f"Rollback execution mapping failure: {str(e)}")