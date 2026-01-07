#!/usr/bin/env python
# PYTHON_ARGCOMPLETE_OK
import sys
import os
import json
import argparse
import datetime

# Enable argcomplete for tab completion
try:
    import argcomplete
    ARGCOMPLETE_AVAILABLE = True
except ImportError:
    ARGCOMPLETE_AVAILABLE = False

from config import settings
from app.database import mssql_connection

# Valid environments
VALID_ENVIRONMENTS = settings.VALID_ENVIRONMENTS


def get_next_run_id_from_db(env_name):
    """Fetches the next Run ID from the database for the specified environment."""
    sql_query = settings.NEXT_RUN_ID_MSSQL_QUERY
    env_config = settings.get_env_settings(env_name)
    try:
        with mssql_connection(env_config) as conn:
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


def queue_recon_run(recon_name, env_name):
    """Fetches a new Run ID and creates a job file."""
    run_id = get_next_run_id_from_db(env_name)
    if run_id is None:
        print(f"Halting queue for '{recon_name}' due to failure in getting Run ID.")
        return False

    job_filename = f"{datetime.datetime.now(datetime.UTC).strftime('%Y%m%d_%H%M%S')}_{recon_name}_{run_id}.json"
    job_filepath = os.path.join(settings.PENDING_DIR, job_filename)
    job_data = {
        "run_id": run_id,
        "recon_name": recon_name,
        "environment": env_name,
        "status": "pending",
        "created_at": datetime.datetime.now(datetime.UTC).isoformat(),
        "updated_at": datetime.datetime.now(datetime.UTC).isoformat(),
        "history": [{"status": "pending", "timestamp": datetime.datetime.now(datetime.UTC).isoformat()}]
    }

    with open(job_filepath, 'w') as f:
        json.dump(job_data, f, indent=4)
    print(f"Successfully queued recon '{recon_name}' with Run ID: {run_id} for environment: {env_name}")
    return True


def create_parser():
    """Create and return the argument parser."""
    parser = argparse.ArgumentParser(
        description='Trigger reconciliation jobs for specified recons.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python trigger_recon.py -e PET1 BQ123 BQ456
  python trigger_recon.py --env PET2 BQ789
  python trigger_recon.py -e PET3_EAST BQ123 BQ456 BQ789
        '''
    )
    
    parser.add_argument(
        '-e', '--env',
        required=True,
        choices=VALID_ENVIRONMENTS,
        metavar='ENV',
        help=f'Target environment. Choices: {", ".join(VALID_ENVIRONMENTS)}'
    )
    
    parser.add_argument(
        'recon_names',
        nargs='+',
        metavar='RECON_NAME',
        help='One or more reconciliation names to queue (e.g., BQ123 BQ456)'
    )
    
    return parser


if __name__ == "__main__":
    parser = create_parser()
    
    # Enable tab completion if argcomplete is available
    if ARGCOMPLETE_AVAILABLE:
        argcomplete.autocomplete(parser)
    
    args = parser.parse_args()
    
    env_name = args.env
    recon_names_to_run = args.recon_names

    print(f"Environment: {env_name}")
    print(f"Attempting to queue {len(recon_names_to_run)} recons...")
    
    success_count = 0
    for recon_name in recon_names_to_run:
        config_file = f'config/recons/{recon_name}.yaml'
        if not os.path.exists(config_file):
            print(f"Error: Configuration file {config_file} not found. Skipping.")
            continue

        if queue_recon_run(recon_name, env_name):
            success_count += 1

    print(f"\nFinished. Successfully queued {success_count}/{len(recon_names_to_run)} recons.")
