import sys
import os
import json
import datetime
from config import settings
from app.database import mssql_connection

def get_next_run_id_from_db():
    sql_query = settings.NEXT_RUN_ID_MSSQL_QUERY
    try:
        with mssql_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql_query)
            result = cursor.fetchone()
            if result and 'ID' in result:
                return int(result['ID'])
            else:
                raise Exception("Failed to fetch a value from the sequence.")
    except Exception as e:
        print(f"FATAL ERROR: Could not get Run ID from the database. Error: {e}")
        return None

def queue_recon_run(recon_name):
    """Fetches a new Run ID and creates a job file."""
    run_id = get_next_run_id_from_db()
    if run_id is None:
        print(f"Halting queue for '{recon_name}' due to failure in getting Run ID.")
        return False

    job_filename = f"{datetime.datetime.now(datetime.UTC).strftime('%Y%m%d_%H%M%S')}_{recon_name}_{run_id}.json"
    job_filepath = os.path.join(settings.PENDING_DIR, job_filename)
    job_data = {
        "run_id": run_id,
        "recon_name": recon_name,
        "status": "pending",
        # ... (rest of the data is the same)
        "created_at": datetime.datetime.now(datetime.UTC).isoformat(),
        "updated_at": datetime.datetime.now(datetime.UTC).isoformat(),
        "history": [{"status": "pending", "timestamp": datetime.datetime.now(datetime.UTC).isoformat()}]
    }

    with open(job_filepath, 'w') as f:
        json.dump(job_data, f, indent=4)
    print(f"Successfully queued recon '{recon_name}' with Run ID: {run_id}")
    return True

if __name__ == "__main__":
    recon_names_to_run = sys.argv[1:]

    if not recon_names_to_run:
        print("Usage: python trigger_recon.py <ReconName1> <ReconName2> ...")
        print("Example: python trigger_recon.py BQ123 BQ456 BQ789")
        sys.exit(1)

    print(f"Attempting to queue {len(recon_names_to_run)} recons...")
    success_count = 0
    for recon_name in recon_names_to_run:
        config_file = f'config/recons/{recon_name}.yaml'
        if not os.path.exists(config_file):
            print(f"Error: Configuration file {config_file} not found. Skipping.")
            continue

        if queue_recon_run(recon_name):
            success_count += 1

    print(f"\nFinished. Successfully queued {success_count}/{len(recon_names_to_run)} recons.")
