from app.database import mssql_connection
from config.settings import RESULT_MSSQL_QUERY

def fetcher(config, run_id):
    """Inserts the rule into the execution queue."""
    recon_name = config['recon_name']
    params = config.get('parameters', {})
    print(f"Fetching result for recon '{recon_name}' with run_id '{run_id}'.")

    # --- THIS IS A PLACEHOLDER ---
    # You must replace this with the actual SQL needed to start your recon.
    # For example:
        # result query : replace the runid
    sql = RESULT_MSSQL_QUERY.replace("runid", f'{run_id}')

    results = []
    with mssql_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(sql)
        for res in cursor :
            results.append(res)

    print(f"Recon results fetched for recon '{recon_name}' with run_id '{run_id}'.")

    return results
