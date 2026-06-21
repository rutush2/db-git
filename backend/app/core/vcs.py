import json
import os
import time
from typing import Dict, List, Any


class SchemaVersionControl:
    def __init__(self, storage_dir: str = "schema_history"):
        self.storage_dir = storage_dir
        self._init_storage()

    def _init_storage(self):
        if not os.path.exists(self.storage_dir):
            os.makedirs(self.storage_dir)

        refs_path = os.path.join(self.storage_dir, "refs.json")
        if not os.path.exists(refs_path):
            initial_refs = {
                "branches": {"main": None},
                "active_branch": "main"
            }
            with open(refs_path, "w") as f:
                json.dump(initial_refs, f, indent=4)

    def _load_refs(self) -> Dict[str, Any]:
        with open(os.path.join(self.storage_dir, "refs.json"), "r") as f:
            return json.load(f)

    def _save_refs(self, refs: Dict[str, Any]):
        with open(os.path.join(self.storage_dir, "refs.json"), "w") as f:
            json.dump(refs, f, indent=4)

    def commit(self, schema_data: Dict[str, Any], message: str) -> str:
        refs = self._load_refs()
        active_branch = refs["active_branch"]
        parent_commit = refs["branches"].get(active_branch)

        commit_id = f"commit_{int(time.time())}"

        commit_object = {
            "id": commit_id,
            "parent": parent_commit,
            "timestamp": time.time(),
            "message": message,
            "schema": schema_data
        }

        commit_path = os.path.join(self.storage_dir, f"{commit_id}.json")
        with open(commit_path, "w") as f:
            json.dump(commit_object, f, indent=4)

        refs["branches"][active_branch] = commit_id
        self._save_refs(refs)
        return commit_id

    def get_history(self) -> List[Dict[str, Any]]:
        refs = self._load_refs()
        active_branch = refs["active_branch"]
        current_id = refs["branches"].get(active_branch)

        history = []
        while current_id:
            commit_path = os.path.join(self.storage_dir, f"{current_id}.json")
            if not os.path.exists(commit_path):
                break
            with open(commit_path, "r") as f:
                commit_data = json.load(f)
            history.append({
                "id": commit_data["id"],
                "message": commit_data["message"],
                "timestamp": commit_data["timestamp"],
                "parent": commit_data["parent"]
            })
            current_id = commit_data["parent"]
        return history

    def get_rollback_target_schema(self, target_commit_id: str) -> Dict[str, Any]:
        commit_path = os.path.join(self.storage_dir, f"{target_commit_id}.json")

        if not os.path.exists(commit_path):
            raise FileNotFoundError(f"Commit {target_commit_id} not found in history.")

        with open(commit_path, "r") as f:
            commit_data = json.load(f)

        refs = self._load_refs()
        active_branch = refs["active_branch"]
        refs["branches"][active_branch] = target_commit_id
        self._save_refs(refs)

        return commit_data["schema"]