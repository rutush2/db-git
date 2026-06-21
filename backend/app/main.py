import os
import sys

CURRENT_FILE_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(CURRENT_FILE_DIR)

sys.path.insert(0, CURRENT_FILE_DIR)
sys.path.insert(0, BACKEND_DIR)

from app.api.routes import router
from app.core.inspector import DatabaseInspector
from app.core.vcs import SchemaVersionControl
from app.core.diff import SchemaDiffEngine
from app.core.compiler import SQLDDLCompiler

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Enforce a unified absolute path to eliminate data folder drift
    DB_PATH = os.path.abspath(os.path.join(CURRENT_FILE_DIR, "target_db.sqlite"))
    VCS_DIR = os.path.abspath(os.path.join(CURRENT_FILE_DIR, ".dbgit"))

    app.state.inspector = DatabaseInspector(DB_PATH)
    app.state.vcs = SchemaVersionControl(VCS_DIR)
    app.state.diff_engine = SchemaDiffEngine()
    app.state.ddl_compiler = SQLDDLCompiler()
    yield


app = FastAPI(title="db-git backend engine", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

frontend_dir = r"C:\Users\rutus\PycharmProjects\db-git\frontend"

if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

    @app.get("/")
    async def serve_dashboard():
        response = FileResponse(os.path.join(frontend_dir, "index.html"))
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

