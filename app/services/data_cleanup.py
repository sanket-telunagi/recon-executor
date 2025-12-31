import json
from app.database import mssql_connection

def revert_and_cleanup_data(all_job_data, run_id):
    """
    In the 'persistent_pool' or 'persistent_serial_pool' strategy, cleanup is 
    intentionally skipped to leave the test data in place for the next run.
    """
    print("Cleanup Phase: Persistent strategy detected. No data will be deleted or reverted.")
    return True

def delete_generated_data(inserted_keys_info):
    """
    Deletes data from tables using the high-performance OPENJSON method.
    This requires SQL Server 2016 or newer.
    """
    print("Starting data cleanup using high-performance OPENJSON method...")
    
    with mssql_connection() as conn:
        cursor = conn.cursor()
        
        for table_name, info in inserted_keys_info.items():
            column_name = info['column']
            keys_to_delete = info['keys']
            
            if not keys_to_delete:
                print(f"No keys to delete for table {table_name}. Skipping.")
                continue

            print(f"Preparing to delete {len(keys_to_delete)} rows from {table_name}...")
            
            # --- START: NEW OPENJSON LOGIC ---

            try:
                # 1. Convert the entire list of keys into a single JSON array string.
                #    e.g., ['a', 'b', 'c'] becomes '["a", "b", "c"]'
                keys_as_json = json.dumps(keys_to_delete)

                # 2. Construct the single, powerful DELETE statement.
                #    This query sends the JSON blob to SQL Server and uses OPENJSON
                #    to treat it like a table for the JOIN.
                delete_sql = f"""
                DELETE T
                FROM {table_name} AS T
                JOIN OPENJSON(%s) WITH (KeyValue NVARCHAR(255) '$') AS K
                ON T.[{column_name}] = K.KeyValue;
                """
                # Explanation of the OPENJSON part:
                #   - OPENJSON(%s): Parses the JSON string passed as a parameter.
                #   - WITH (KeyValue NVARCHAR(255) '$'): Defines the structure of the output.
                #     It creates a single column named 'KeyValue' of type NVARCHAR.
                #     The '$' tells it to take the scalar value of each element in the JSON array.

                print(f"  Executing final OPENJSON-DELETE statement for {len(keys_to_delete)} keys...")
                
                # 3. Execute the query, passing the entire JSON string as one parameter.
                cursor.execute(delete_sql, (keys_as_json,))
                
                deleted_count = cursor.rowcount
                print(f"  -> Successfully deleted {deleted_count} rows from {table_name}.")

            except Exception as e:
                print(f"An error occurred during the OPENJSON delete for table {table_name}: {e}")
                # Re-raise the exception to ensure the job is marked as failed.
                raise
            
            # --- END: NEW OPENJSON LOGIC ---

        conn.commit()
    print("Finished data cleanup.")
