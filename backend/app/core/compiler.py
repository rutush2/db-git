from typing import Dict, List, Any


class SQLDDLCompiler:
    def __init__(self):
        pass

    def generate_migration_script(self, diff: Dict[str, Any], live_schema: Dict[str, Any]) -> List[str]:

        sql_statements = []

        for table_name, table_data in diff.get("added_tables", {}).items():
            column_defs = []
            for col_name, col_info in table_data.get("columns", {}).items():
                def_str = f"{col_name} {col_info['type']}"
                if col_info.get("pk"):
                    def_str += " PRIMARY KEY"
                if col_info.get("notnull"):
                    def_str += " NOT NULL"
                if col_info.get("default_value") is not None:
                    def_str += f" DEFAULT {col_info['default_value']}"
                column_defs.append(def_str)

            sql_statements.append(f"CREATE TABLE {table_name} (\n    {',\n    '.join(column_defs)}\n);")

        for table_name in diff.get("removed_tables", []):
            sql_statements.append(f"DROP TABLE {table_name};")

        for table_name, changes in diff.get("modified_tables", {}).items():
            for col_name, col_info in changes.get("added_columns", {}).items():
                def_str = f"{col_name} {col_info['type']}"
                if col_info.get("notnull"):
                    def_str += " NOT NULL"
                if col_info.get("default_value") is not None:
                    def_str += f" DEFAULT {col_info['default_value']}"
                sql_statements.append(f"ALTER TABLE {table_name} ADD COLUMN {def_str};")

            if changes.get("removed_columns"):
                statements = self._compile_sqlite_column_drop(table_name, live_schema[table_name],
                                                              changes["removed_columns"])
                sql_statements.extend(statements)

        return sql_statements

    def _compile_sqlite_column_drop(self, table_name: str, current_table_structure: Dict[str, Any],
                                    columns_to_drop: List[str]) -> List[str]:

        all_columns = current_table_structure.get("columns", {})
        remaining_columns = {name: info for name, info in all_columns.items() if name not in columns_to_drop}

        if not remaining_columns:
            return [f"DROP TABLE {table_name};"]

        temp_table = f"_new_{table_name}"
        statements = []

        column_defs = []
        for col_name, col_info in remaining_columns.items():
            def_str = f"{col_name} {col_info['type']}"
            if col_info.get("pk"):
                def_str += " PRIMARY KEY"
            if col_info.get("notnull"):
                def_str += " NOT NULL"
            if col_info.get("default_value") is not None:
                def_str += f" DEFAULT {col_info['default_value']}"
            column_defs.append(def_str)

        statements.append(f"CREATE TABLE {temp_table} (\n    {',\n    '.join(column_defs)}\n);")

        old_col_names = ", ".join(remaining_columns.keys())
        statements.append(f"INSERT INTO {temp_table} ({old_col_names}) SELECT {old_col_names} FROM {table_name};")

        statements.append(f"DROP TABLE {table_name};")

        statements.append(f"ALTER TABLE {temp_table} RENAME TO {table_name};")

        return statements