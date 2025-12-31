import time
from app.database import mssql_connection
from config import settings # Import the settings
from app.services.report_generator import generate_report_console

def wait_for_completion(config, run_id):
    """Polls the results table until the recon is complete or times out."""
    print(f"Monitoring for results for run_id '{run_id}'.")

    start_time = time.time()
    timeout_seconds = settings.MONITORING_TIMEOUT_SECONDS
    monitoring_time_gap = settings.MONITOR_EVERY_X_SECONDS

    while True:
        # Check for timeout first
        elapsed_time = time.time() - start_time
        if elapsed_time > timeout_seconds:
            # Raise an exception that the worker's main try/except block will catch
            raise Exception(f"Monitoring timed out for run_id {run_id} after {timeout_seconds} seconds.")

        # --- THIS IS YOUR EXISTING PLACEHOLDER LOGIC ---
        # Replace this with your actual SQL check.
        with mssql_connection() as conn:
            cursor = conn.cursor()
            sql = settings.MONITOR_MSSQL_QUERY
            cursor.execute(sql, run_id)
            result = cursor.fetchone()

        print(f"...checking for result for run_id {run_id} (elapsed: {int(elapsed_time)}s)")
        if result :
            # print("="*30)
            # for key, value in result.items():
            #     print(f"{key:24} : {value}")
            # print("="*30)
            title = "Monitoring Stats"
            generate_report_console(result, title)

        if result and result['STATUS'] == 'COMPLETE':

            print(f"Recon {run_id} completed successfully.")
            return True

        elif result and result['STATUS'] == 'FAILED':

            raise Exception(f"Recon {run_id} failed in database.")

        # --- REMOVE/REPLACE THIS SIMULATION BLOCK ---
        # time.sleep(30)
        # To test success, uncomment the following line after some time:
        # return True
        # ---------------------------------------------

        # Poll every 30 seconds
        time.sleep(monitoring_time_gap)
