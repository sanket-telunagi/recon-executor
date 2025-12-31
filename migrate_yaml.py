import os
import sys
import yaml
from collections import defaultdict


def convert_to_new_format(input_filepath):
    """
    Reads a YAML file (in the last complex format) and converts it to the
    new standardized format with a 'variants' block.
    """
    print(f"--> Reading complex format from: {input_filepath}")
    with open(input_filepath, "r") as f:
        old_data = yaml.safe_load(f)

    new_data = {
        "recon_name": old_data.get("recon_name"),
        "parameters": old_data.get("parameters"),
        "recon_type": old_data.get("recon_type"),
        "tables": [],
    }

    for table in old_data.get("tables", []):
        table_name = table.get("table_name", "UNKNOWN_TABLE")
        print(f"  -> Processing table: {table_name}")

        composite_keys = table.get("data_strategy", {}).get("composite_key_columns", [])

        # --- Start building the new table configuration ---
        new_table_config = {
            "table_name": table_name,
            "delete_condition_column": table.get("delete_condition_column"),
            "data_strategy": table.get("data_strategy"),
        }

        record_definitions = table.get("record_definitions", [])
        if not record_definitions:
            new_data["tables"].append(new_table_config)
            continue

        # --- This is the core conversion logic ---

        # 1. Find the variant column and its values
        variant_col_name = None
        variant_values = set()

        # A column is a variant if it's a composite key and has different static values across definitions
        if len(composite_keys) > 1:
            for key_col in composite_keys:
                values = set()
                is_static_key = True
                for definition in record_definitions:
                    found = False
                    for col_conf in definition.get("columns", []):
                        if col_conf[
                            "column_name"
                        ] == key_col and "static" in col_conf.get("value_format", ""):
                            values.add(_get_static_value(col_conf["value_format"]))
                            found = True
                            break
                    if not found:
                        is_static_key = False
                        break
                if is_static_key and len(values) > 1:
                    variant_col_name = key_col
                    variant_values = values
                    break

        # 2. Build the new structure
        if variant_col_name:
            print(f"     - Detected variant column: '{variant_col_name}'")
            new_table_config["variants"] = [
                {
                    "column_name": variant_col_name,
                    "values": sorted(list(variant_values)),
                }
            ]
            # Use the first record_definition as the base for the single 'columns' list
            base_columns = record_definitions[0].get("columns", [])
            # Filter out the variant column itself
            new_table_config["columns"] = [
                c for c in base_columns if c["column_name"] != variant_col_name
            ]
            # Set the volume from the first definition
            new_table_config["volume"] = record_definitions[0].get("volume", 1000)
        else:
            # Simple serial case: just use the first definition
            print("     - Detected simple serial pool.")
            definition = record_definitions[0]
            new_table_config["volume"] = definition.get("volume", 1000)
            new_table_config["columns"] = definition.get("columns", [])

        new_data["tables"].append(new_table_config)

    return new_data


def _get_static_value(value_format):
    """Helper to extract the value from a static formatter."""
    content = value_format.strip()[7:-1]
    return eval(content, {"__builtins__": {}}, {})


def main():
    """Main function to drive the migration."""
    if len(sys.argv) < 2:
        print(
            "\nUsage: python migrate_yaml.py <path_to_old_file.yaml> [another_file.yaml] ..."
        )
        sys.exit(1)

    input_files = sys.argv[1:]

    for input_file in input_files:
        if not os.path.exists(input_file):
            print(f"\nERROR: File not found at '{input_file}'. Skipping.")
            continue

        try:
            new_yaml_data = convert_to_new_format(input_file)
            base, ext = os.path.splitext(input_file)
            output_file = f"{base}_new_std{ext}"  # Use a different suffix

            with open(output_file, "w") as f:
                yaml.dump(
                    new_yaml_data,
                    f,
                    sort_keys=False,
                    default_flow_style=False,
                    indent=2,
                )

            print(f"\nSUCCESS! Converted file saved to: {output_file}")
            print("=" * 60)
        except Exception as e:
            print(f"\nFATAL ERROR while processing '{input_file}': {e}")
            print("=" * 60)


if __name__ == "__main__":
    main()

