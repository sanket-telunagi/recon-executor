from app.database import mssql_connection
from config import settings

def trigger(config, run_id):
    """Inserts the rule into the execution queue."""
    recon_name = config['recon_name']
    params = config.get('parameters', {})
    print(f"Triggering recon '{recon_name}' with run_id '{run_id}'.")
    
    # Use SQL query and constants from settings
    sql = settings.RECON_EXECUTION_INSERT_QUERY
    with mssql_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, (
            run_id,
            recon_name,
            settings.RECON_EXECUTION_CIRCLE,
            params.get('RULE_DESCRIPTION', 'test_rule_problem_rule_description_retrival'),
            params.get('DUMP_DATE', 'test_rule_problem_dump_date_retrival'),
            params.get('PARAMETER', 'test_rule_problem_parameter_retrival'),
            params.get('CONTROL_NAME', 'test_rule_problem_control_name_retrival'),
            settings.RECON_EXECUTION_ROWID
        ))
        conn.commit()
    
    print("Recon trigger logic executed (placeholder).")
