import sys
import os
import yaml
import argparse
import datetime

# --- Definitive Path Fix ---
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)
# -------------------------

from app.database import mssql_connection
from config.settings import VALID_ENVIRONMENTS, get_env_settings


def get_table_profile_from_script(full_table_name, env_config=None):
    """
    Reads the advanced SQL profiler from a file and executes it.
    
    Args:
        full_table_name: Table name in schema.table format (e.g., dbo.MyTable)
        env_config: Optional environment configuration dictionary for database connection.
                   If None, uses the current or default environment settings.
    """
    try:
        schema_name, table_name = full_table_name.split(".")
    except ValueError:
        print(f"--> ERROR: Invalid table name format '{full_table_name}'.")
        return None
    try:
        with open("get_table_profile.sql", "r") as f:
            sql_script = f.read()
        sql_script = sql_script.format(schema_name=schema_name, table_name=table_name)
        with mssql_connection(env_config) as conn:
            cursor = conn.cursor()
            cursor.execute(sql_script)
            profile_data = cursor.fetchall()
            if not profile_data:
                print(
                    f"--> WARNING: Profiler script returned no data for '{full_table_name}'."
                )
                return None
            return profile_data
    except FileNotFoundError:
        print("--> FATAL ERROR: 'get_table_profile.sql' not found.")
        return None
    except Exception as e:
        print(f"--> DATABASE ERROR while profiling '{full_table_name}': {e}")
        return None


def format_sample_for_yaml(value):
    """Formats the value for safe inclusion in the YAML file."""
    if value is None:
        return "NULL"
    return str(value).replace("'", "''")


def main():
    """Main function to drive the starter config generation."""

    # --- Simplified argparse for the new format ---
    parser = argparse.ArgumentParser(
        description="Generate a starter YAML config for a recon using the new standardized format.",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument("recon_name", help="The name of the new recon (e.g., BQ123).")
    parser.add_argument(
        "tables",
        nargs="+",
        help="A space-separated list of table names to include (e.g., dbo.Table1 dbo.Table2).",
    )
    parser.add_argument(
        "-v",
        "--volume",
        type=int,
        default=1000,
        help="Optional: The default volume for each table (default: 1000).",
    )
    parser.add_argument(
        "-e",
        "--env",
        choices=VALID_ENVIRONMENTS,
        help=f"Target environment: {', '.join(VALID_ENVIRONMENTS)}. Interactive prompt if not specified.",
    )

    args = parser.parse_args()

    # --- Environment Selection ---
    if args.env:
        selected_env = args.env
    else:
        # Interactive fallback
        print("\nSelect target environment:")
        for i, env in enumerate(VALID_ENVIRONMENTS, 1):
            print(f"  {i}. {env}")
        while True:
            try:
                choice = input("Enter number: ").strip()
                choice_idx = int(choice) - 1
                if 0 <= choice_idx < len(VALID_ENVIRONMENTS):
                    selected_env = VALID_ENVIRONMENTS[choice_idx]
                    break
                else:
                    print(f"Please enter a number between 1 and {len(VALID_ENVIRONMENTS)}")
            except ValueError:
                print("Invalid input. Please enter a number.")
    
    # Get environment configuration
    try:
        env_config = get_env_settings(selected_env)
        print(f"Using environment: {selected_env}")
    except ValueError as e:
        print(f"ERROR: {e}")
        sys.exit(1)

    recon_name = args.recon_name
    table_names = args.tables
    default_volume = args.volume
    output_filename = f"config/recons/{recon_name}.yaml"

    if os.path.exists(output_filename):
        if (
            input(
                f"WARNING: '{output_filename}' already exists. Overwrite? (y/n): "
            ).lower()
            != "y"
        ):
            print("Operation cancelled.")
            sys.exit(0)

    print(f"\nGenerating standardized config for recon '{recon_name}'...")
    final_yaml = {
        "recon_name": recon_name,
        "parameters": {
            "RULE_DESCRIPTION": "<some description>",
            "DUMP_DATE": "YYYY-MM-DD HH:mm:ss",
            "PARAMETER" : "<some parameter>",
            "CONTROL_NAME" : "<some control name>"
        },
        "tables": [],
    }

    for table_name in table_names:
        print(f"  Profiling table: {table_name}")
        profile_data = get_table_profile_from_script(table_name, env_config)

        if not profile_data:
            print(f"  --> Skipping table {table_name} due to profiling error.")
            continue

        table_config = {
            "table_name": table_name,
            "volume": default_volume,
            "delete_condition_column": "PLEASE_REPLACE_WITH_PRIMARY_KEY",
            "data_strategy": {
                "method": "stateful_pool",
                "composite_key_columns": ["PLEASE_REPLACE_WITH_KEY_COLUMN(S)"],
            },
            "columns": [],
        }

        for column_profile in profile_data:
            column_name = column_profile["ColumnName"]
            column_type = column_profile["ColumnType"]
            sample_value = column_profile["SampleValue"]

            comment = f" # Type: {column_type}, Nulls: {column_profile['NullCount']}"
            final_value_string = format_sample_for_yaml(sample_value)

            table_config["columns"].append(
                {
                    "column_name": column_name,
                    "value_format": f"static(\'{final_value_string}\')",
                }
            )

        final_yaml["tables"].append(table_config)

    if not final_yaml["tables"]:
        print("\nERROR: No valid tables were processed. No file will be created.")
        sys.exit(1)

    try:
        os.makedirs(os.path.dirname(output_filename), exist_ok=True)
        with open(output_filename, "w") as f:
            yaml_string = yaml.dump(
                final_yaml, sort_keys=False, default_flow_style=False, indent=2
            )
            yaml_string = yaml_string.replace("' #", "'  #")
            f.write(yaml_string)
        print(
            f"\nSUCCESS! New starter configuration file created at: {output_filename}"
        )
        print("\nIMPORTANT - MANUAL ACTIONS REQUIRED:")
        print(
            "  1. Update 'delete_condition_column' to be the table's actual Primary Key."
        )
        print(
            "  2. Update 'composite_key_columns' with the column(s) that define uniqueness."
        )
        print("  3. For complex data, add a 'variants' block.")
        print("  4. Change 'static()' values to 'pattern()', etc., as needed.")
    except Exception as e:
        print(f"\nERROR: Could not write to file '{output_filename}'. Error: {e}")


if __name__ == "__main__":
    main()
