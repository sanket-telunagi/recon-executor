import os
import sys
import json
import yaml
import shutil
import datetime
from datetime import timezone
import multiprocessing
import time
from config import settings
from app.services import data_generator, recon_executor, result_monitor, data_cleanup, result_fetcher, result_notifier, report_generator

def update_job_file(job_path, status, data=None):
    with open(job_path, 'r+') as f:
        job_data = json.load(f)
        job_data['status'] = status
        now_utc = datetime.datetime.now(timezone.utc)
        job_data['updated_at'] = now_utc.isoformat()
        job_data['history'].append({"status": status, "timestamp": now_utc.isoformat()})
        if data:
            job_data.update(data)
        f.seek(0)
        json.dump(job_data, f, indent=4)
        f.truncate()

def process_single_job(job_path):
    start_time = time.time()
    with open(job_path, 'r') as f: job_data = json.load(f)
    run_id = job_data['run_id']
    recon_name = job_data['recon_name']
    
    # Get environment from job data (default to PET1 for backwards compatibility)
    env_name = job_data.get('environment', settings.DEFAULT_ENV)
    
    print(f"\n--- Starting Full Process for Job {run_id} ({recon_name}) on Environment: {env_name} ---")
    
    # Set the current environment for this job (affects all database connections in this process)
    settings.set_current_environment(env_name)

    try:
        config_path = f'config/recons/{recon_name}.yaml'
        with open(config_path, 'r') as f: config = yaml.safe_load(f)

        update_job_file(job_path, 'synchronizing_data')
        data_generator.sync_stateful_pool_for_job(config, recon_name)

        update_job_file(job_path, 'triggering_recon')
        recon_executor.trigger(config, run_id)

        update_job_file(job_path, 'monitoring')
        result_monitor.wait_for_completion(config, run_id)

        update_job_file(job_path, 'cleaning_up')
        data_cleanup.revert_and_cleanup_data(None, run_id)

        update_job_file(job_path, 'completed')
        shutil.move(job_path, os.path.join(settings.COMPLETED_DIR, os.path.basename(job_path)))

        # ================= #
        # return the result #
        # ================= #
        recon_result = result_fetcher.fetcher(config, run_id)

        end_time = time.time()
        print(f"--- Job {run_id} Completed Successfully on {env_name} ---")

        # ================= #
        # notify the result #
        # ================= #
        result_notifier.notify(recon_result, environment=env_name)

        run_results = { "recon_name": recon_name, "run_id": run_id, "environment": env_name, "status": "✅ SUCCESS", "duration_sec": int(end_time - start_time), "details": "Completed successfully" }

        return (run_results, recon_result)

    except Exception as e:
        end_time = time.time()
        error_message = str(e)
        print(f"!!! ERROR Processing Job {run_id} on {env_name}: {error_message} !!!")
        update_job_file(job_path, 'failed', {'error_message': error_message})
        shutil.move(job_path, os.path.join(settings.FAILED_DIR, os.path.basename(job_path)))
        run_results = { "recon_name": recon_name, "run_id": run_id, "environment": env_name, "status": "❌ FAILED", "duration_sec": int(end_time - start_time), "details": error_message.splitlines()[0] }
        # run results and curr_results for result query
        return (run_results, [])


if __name__ == "__main__":
    batch_start_time = time.time()
    print("Worker started in batch processing mode.")
    pending_files = sorted([f for f in os.listdir(settings.PENDING_DIR) if f.endswith('.json')])
    if not pending_files:
        print("No pending jobs found. Exiting.")
        sys.exit(0)
    running_jobs = {}
    for job_filename in pending_files:
        pending_path = os.path.join(settings.PENDING_DIR, job_filename)
        running_path = os.path.join(settings.RUNNING_DIR, job_filename)
        try:
            shutil.move(pending_path, running_path)
            with open(running_path, 'r') as f:
                job_data = json.load(f)
                run_id = job_data['run_id']
                running_jobs[run_id] = {'path': running_path}
        except Exception as e:
            print(f"Could not prepare {job_filename}, skipping. Error: {e}")
    if not running_jobs:
        print("No jobs could be prepared. Exiting.")
        sys.exit(1)
    running_job_paths = [job['path'] for job in running_jobs.values()]
    num_workers = min(len(running_job_paths), settings.MAX_CONCURRENT_JOBS)
    print(f"\nStarting a pool of {num_workers} workers to process {len(running_job_paths)} jobs...")
    job_results = []
    with multiprocessing.Pool(processes=num_workers) as pool:
        job_results = pool.map(process_single_job, running_job_paths)

    batch_end_time = time.time()
    total_duration = int(batch_end_time - batch_start_time)

    # print the summary
    # result_notifier.print_summary(job_results)

    # summary
    job_summary = [r for r, recon_result in job_results if r ]
    report_generator.generate_report_console(job_summary, "Run Summary")


    # notify the results
    recon_results = [recon_result[0] for r, recon_result in job_results if recon_result ]
    # Get environment from job summary (use first job's environment for batch notification)
    batch_environment = job_summary[0].get('environment') if job_summary else None
    # print(recon_results)
    result_notifier.notify(recon_results, environment=batch_environment)

    # print(job_results)
    print(f"Total batch execution time: {total_duration}s")
