import pandas as pd
from faker import Faker
import uuid
import re
from app.database import mssql_connection

fake = Faker()
# Cache to hold generated DataFrames for cross-table references within a single run
generated_data_cache = {}

def _get_rule_no(recon_name):
    """Extracts numbers from the recon name. E.g., 'BQ123' -> '123'."""
    match = re.search(r'\d+', recon_name)
    return match.group(0) if match else ''

def _generate_value(value_format, recon_name, index):
    """
    Generates a single value based on format string and current context (recon_name, index).
    """
    if "pattern(" in value_format:
        pattern = value_format.split('(')[1].replace(')', '')
        rule_no = _get_rule_no(recon_name)
        # Replace placeholders with actual values
        return pattern.format(rule_no=rule_no, i=index)
    elif value_format == "uuid":
        return str(uuid.uuid4())
    elif "random_int" in value_format:
        min_val, max_val = eval(value_format.split('(')[1].replace(')', ''))
        return fake.random_int(min=min_val, max=max_val)
    elif value_format == "now()":
        return pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
    elif "static" in value_format:
        return value_format.split("'")[1]
    return None

def generate_and_insert(table_config, recon_name):
    """Generates a DataFrame and inserts it into the specified table."""
    table_name = table_config['table_name']
    volume = table_config['volume']
    columns_config = table_config['columns']
    
    data = []
    # Generate data row by row, passing the serial number (i+1)
    for i in range(volume):
        row = {}
        for col in columns_config:
            col_name = col['column_name']
            val_format = col['value_format']
            
            if "ref(" in val_format:
                # Reference a column from a previously generated table in this run
                ref_table_key, ref_col = val_format.split('(')[1].replace(')', '').split('.')
                if ref_table_key not in generated_data_cache:
                    raise ValueError(f"Reference error: Table '{ref_table_key}' not found in cache. Ensure it is defined before the current table in the YAML.")
                # Get the value from the same row index (i)
                row[col_name] = generated_data_cache[ref_table_key][ref_col][i]
            else:
                # Pass recon_name and the 1-based index to the generator
                row[col_name] = _generate_value(val_format, recon_name, f"{(i + 1):05d}")
        data.append(row)
        
    df = pd.DataFrame(data)
    
    # Cache the generated DataFrame for other tables to reference
    # Use the table name without the schema as the key (e.g., 'Transactions')
    table_key = table_name.split('.')[-1]
    generated_data_cache[table_key] = df
    
    with mssql_connection() as conn:
        cursor = conn.cursor()
        cols_str = ', '.join([f'[{c}]' for c in df.columns])
        vals_str = ', '.join(['%s' for _ in df.columns])
        
        insert_query = f"INSERT INTO {table_name} ({cols_str}) VALUES ({vals_str})"
        cursor.executemany(insert_query, df.values.tolist())
        conn.commit()
        print(f"Inserted {len(df)} rows into {table_name}.")

    delete_column = table_config['delete_condition_column']
    return df[delete_column].tolist()

def process_all_tables(config, recon_name):
    """Orchestrates data generation for all tables in the config for a specific run."""
    generated_data_cache.clear()  # Ensure cache is empty for each new job
    all_inserted_keys = {}
    
    # The order of tables in the YAML file is now important
    for table_config in config['tables']:
        # Pass recon_name down to the generator
        inserted_keys = generate_and_insert(table_config, recon_name)
        all_inserted_keys[table_config['table_name']] = {
            "keys": inserted_keys,
            "column": table_config['delete_condition_column']
        }
    return all_inserted_keys
