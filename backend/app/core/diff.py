from typing import Dict, Any

class SchemaDiffEngine:
    def __init__(self):
        pass

    def compare_schemas(self, current_schema: Dict[str, Any], target_schema: Dict[str, Any]) -> Dict[str, Any]:

        diff = {
            "added_tables": {},
            "removed_tables": [],
            "modified_tables": {}
        }

        for table_name, table_data in target_schema.items():
            if table_name not in current_schema:
                diff["added_tables"][table_name] = table_data
            else:
                table_diff = self._compare_table_structures(current_schema[table_name], table_data)
                if table_diff["added_columns"] or table_diff["removed_columns"] or table_diff["modified_columns"]:
                    diff["modified_tables"][table_name] = table_diff

        for table_name in current_schema:
            if table_name not in target_schema:
                diff["removed_tables"].append(table_name)

        return diff

    def _compare_table_structures(self, current_table: Dict[str, Any], target_table: Dict[str, Any]) -> Dict[str, Any]:
        table_diff = {
            "added_columns": {},
            "removed_columns": [],
            "modified_columns": {}
        }

        current_cols = current_table.get("columns", {})
        target_cols = target_table.get("columns", {})

        for col_name, col_data in target_cols.items():
            if col_name not in current_cols:
                table_diff["added_columns"][col_name] = col_data
            else:
                if current_cols[col_name] != col_data:
                    table_diff["modified_columns"][col_name] = {
                        "from": current_cols[col_name],
                        "to": col_data
                    }

        for col_name in current_cols:
            if col_name not in target_cols:
                table_diff["removed_columns"].append(col_name)

        return table_diff