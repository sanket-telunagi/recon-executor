# ==============================================================================
# app/services/data_generator.py
#
# This is the definitive, stable version of the data generator.
# It is designed to work with the new "Standardized YAML Format".
# It correctly handles all previously identified bugs.
# ==============================================================================

import pandas as pd
from faker import Faker
import uuid
import re
import os
import json
import datetime
import numpy as np
import itertools
from app.database import mssql_connection

# --- SECTION 1: UTILITY FUNCTIONS ---

def json_serial(obj):
    """Handles serialization of special types like datetimes for JSON payloads."""
    if isinstance(obj, (datetime.datetime, datetime.date, pd.Timestamp)):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")

fake = Faker()
def _get_rule_no(recon_name):
    """Extracts the numeric part of a recon name (e.g., 'BQ123' -> '123')."""
    match = re.search(r'\d+', recon_name)
    return match.group(0) if match else ''

# --- SECTION 2: VALUE GENERATION ENGINE ---

def _generate_value(value_format, recon_name, index):
    """Generates a single Python value from a format string from the YAML."""
    if "sql_expression(" in value_format:
        return value_format.split('(', 1)[1].rsplit(')', 1)[0]
    if value_format.strip().startswith("static("):
        content = value_format.strip()[7:-1]
        try:
            return eval(content, {"__builtins__": {}}, {})
        except Exception as e:
            raise ValueError(f"Invalid static format content: {content}. Error: {e}")
    elif "pattern(" in value_format:
        pattern = value_format.split('(')[1].replace(')', '')
        rule_no = _get_rule_no(recon_name)
        return pattern.format(rule_no=rule_no, i=index)
    elif value_format == "uuid":
        return str(uuid.uuid4())
    elif "random_int" in value_format:
        min_val, max_val = eval(value_format.split('(')[1].replace(')', ''))
        return fake.random_int(min_val, max_val)
    elif value_format == "now()":
        return pd.Timestamp.now()
    return None

# --- SECTION 3: IN-MEMORY MANIFEST GENERATOR ---

def _generate_manifest(table_config, recon_name):
    """
    Generates a complete list of all expected records in memory based on the
    new standardized YAML format.
    """
    volume = table_config['volume']
    columns_config = table_config.get('columns', [])
    variants_config = table_config.get('variants', [])
    
    expected_records, all_columns_in_job = [], set()
    
    variant_combinations = []
    if not variants_config:
        variant_combinations.append({})
    else:
        variant_def = variants_config[0]
        variant_col = variant_def['column_name']
        for value in variant_def['values']:
            variant_combinations.append({variant_col: value})

    for i in range(1, volume + 1):
        for combo in variant_combinations:
            record = {}
            for col_conf in columns_config:
                col_name = col_conf['column_name']
                all_columns_in_job.add(col_name)
                
                if col_name in combo:
                    record[col_name] = combo[col_name]
                else:
                    record[col_name] = _generate_value(col_conf['value_format'], recon_name, i)
            expected_records.append(record)
            
    return expected_records, list(all_columns_in_job)

# --- SECTION 4: DATABASE INTERACTION ---

def _insert_dataframe_in_batches(cursor, table_name, dataframe, all_columns_config):
    """A generic, robust, and reusable batch inserter."""
    if dataframe.empty: return
    unique_cols_config = {c['column_name']: c for c in all_columns_config}.values()
    sql_expr_columns = {c['column_name'] for c in unique_cols_config if 'sql_expression' in c.get('value_format', '')}
    cols_str = ', '.join([f'[{c}]' for c in dataframe.columns])
    
    if not sql_expr_columns:
        vals_str = ', '.join(['%s' for _ in dataframe.columns])
        insert_query = f"INSERT INTO {table_name} ({cols_str}) VALUES ({vals_str})"
        cursor.executemany(insert_query, dataframe.values.tolist())
    else:
        batch_size = 500 # Using a safe, conservative batch size
        print(f"    -> Inserting {len(dataframe)} rows (SQL expression method with batch size {batch_size})...")
        for i in range(0, len(dataframe), batch_size):
            batch_df = dataframe.iloc[i:i + batch_size]
            if batch_df.empty: continue
            value_clauses, flat_params = [], []
            for index, row in batch_df.iterrows():
                value_strings_for_row = []
                for col_name in batch_df.columns:
                    if col_name in sql_expr_columns:
                        value_strings_for_row.append(str(row[col_name]))
                    else:
                        value_strings_for_row.append('%s')
                        flat_params.append(row[col_name])
                value_clauses.append(f"({', '.join(value_strings_for_row)})")
            insert_query = f"INSERT INTO {table_name} ({cols_str}) VALUES {', '.join(value_clauses)}"
            cursor.execute(insert_query, tuple(flat_params))
            print(f"      -> Inserted batch of {len(batch_df)} rows.")

def sync_stateful_pool_for_job(config, recon_name):
    """The main public function that orchestrates the entire sync process."""
    for table_config in config.get('tables', []):
        strategy_config = table_config.get('data_strategy', {})
        method = strategy_config.get('method')
        table_name = table_config['table_name']
        pk_col = table_config['delete_condition_column']
        
        print(f"  Synchronizing '{method}' pool for {table_name}...")
        expected_records, all_columns_in_job = _generate_manifest(table_config, recon_name)
        if not expected_records:
            print("    -> Manifest is empty. Nothing to do.")
            continue
            
        key_cols = strategy_config['composite_key_columns']

        with mssql_connection() as conn:
            cursor = conn.cursor()
            join_condition = ' AND '.join([f'T.[{col}] = J.[{col}]' for col in key_cols])
            
            print(f"    (1/3) Checking for missing records...")
            json_with_clause = ', '.join([f'[{col}] NVARCHAR(MAX)' for col in key_cols])
            check_sql = f"SELECT J.* FROM OPENJSON(%s) WITH ({json_with_clause}) AS J LEFT JOIN {table_name} AS T ON {join_condition} WHERE T.[{pk_col}] IS NULL;"
            keys_to_check = [{k: r[k] for k in key_cols} for r in expected_records]
            cursor.execute(check_sql, (json.dumps(keys_to_check, default=json_serial),))
            missing_records_keys = cursor.fetchall()

            if missing_records_keys:
                print(f"    -> Found {len(missing_records_keys)} missing records. Generating and inserting...")
                missing_records_to_insert, missing_keys_set = [], {tuple(str(v) for v in m.values()) for m in missing_records_keys}
                for expected_record in expected_records:
                    key_tuple = tuple(str(expected_record.get(k)) for k in key_cols)
                    if key_tuple in missing_keys_set:
                        if pk_col not in expected_record:
                            expected_record[pk_col] = str(uuid.uuid4())
                        missing_records_to_insert.append(expected_record)
                new_rows_df = pd.DataFrame(missing_records_to_insert).replace({np.nan: None})
                _insert_dataframe_in_batches(cursor, table_name, new_rows_df, table_config.get('columns', []))
            else:
                print(f"    -> All records are present. No inserts needed.")

            print(f"    (2/3) Applying data freshening rules...")
            unique_cols_config = {c['column_name']: c for c in table_config.get('columns', [])}.values()
            json_freshen_cols, sql_expr_freshen_cols = [], []
            for col_conf in unique_cols_config:
                col_name = col_conf['column_name']
                if col_name in key_cols or col_name == pk_col: continue
                if 'sql_expression' in col_conf.get('value_format', ''): sql_expr_freshen_cols.append(col_conf)
                else: json_freshen_cols.append(col_conf)

            if json_freshen_cols:
                print("      -> Applying updates for standard values via JSON...")
                json_col_names = [c['column_name'] for c in json_freshen_cols]
                all_manifest_cols = key_cols + json_col_names
                json_update_with_clause = ', '.join([f'[{col}] NVARCHAR(MAX)' for col in all_manifest_cols])
                set_clauses = ', '.join([f'T.[{col}] = J.[{col}]' for col in json_col_names])
                update_sql = f"UPDATE T SET {set_clauses} FROM {table_name} AS T JOIN OPENJSON(%s) WITH ({json_update_with_clause}) AS J ON {join_condition};"
                update_data = [{k:r.get(k) for k in all_manifest_cols} for r in expected_records]
                cursor.execute(update_sql, (json.dumps(update_data, default=json_serial),))
            
            if sql_expr_freshen_cols:
                print("      -> Applying updates for SQL expressions via JOIN...")
                expr_set_clauses = [f"T.[{c['column_name']}] = {_generate_value(c['value_format'], recon_name, 0)}" for c in sql_expr_freshen_cols]
                update_expr_sql = f"UPDATE T SET {', '.join(expr_set_clauses)} FROM {table_name} AS T JOIN OPENJSON(%s) WITH ({json_with_clause}) AS J ON {join_condition};"
                cursor.execute(update_expr_sql, (json.dumps(keys_to_check, default=json_serial),))
            
            print(f"    (3/3) Synchronization complete for {table_name}.")
            conn.commit()
    
    return True
