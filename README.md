# Recon Automator

An automated reconciliation system for managing and executing reconciliation jobs with end-to-end workflow automation, monitoring, and notification capabilities.

## Overview

The Recon Automator is designed to automate the reconciliation process by:
- Managing reconciliation job queues
- Synchronizing data pools
- Triggering reconciliation executions
- Monitoring job completion
- Fetching and reporting results
- Sending notifications

## Project Structure

```
recon-automator/
├── app/                          # Main application package
│   ├── database.py               # Database connection utilities
│   ├── services/                 # Core service modules
│   │   ├── data_generator.py     # Data synchronization service
│   │   ├── recon_executor.py     # Reconciliation execution service
│   │   ├── result_monitor.py     # Job monitoring service
│   │   ├── result_fetcher.py     # Result retrieval service
│   │   ├── result_notifier.py    # Notification service
│   │   ├── data_cleanup.py       # Data cleanup service
│   │   └── report_generator.py   # Report generation service
│   └── templates/                # Template files
├── config/                       # Configuration directory
│   ├── settings.py               # Application settings (not in repo)
│   └── recons/                   # Reconciliation configuration files (not in repo)
│       └── *.yaml                # Individual recon configurations
├── job_queue/                    # Job queue directories
│   ├── 1_pending/                # Jobs waiting to be processed
│   ├── 2_running/                # Jobs currently being processed
│   ├── 3_completed/              # Successfully completed jobs
│   └── 4_failed/                 # Failed jobs
├── notification_service/          # Notification service package
│   ├── backends/                 # Notification backend implementations
│   ├── client.py                 # Notification client
│   ├── config.py                 # Notification configuration
│   ├── models.py                 # Data models
│   └── exceptions.py             # Custom exceptions
├── worker.py                     # Main worker process
├── trigger_recon.py              # Script to queue reconciliation jobs
├── generate_starter_config.py     # Utility to generate starter configs
├── migrate_yaml.py               # Utility to migrate YAML configs
├── get_table_profile.sql         # SQL script for table profiling
└── requirements.txt              # Python dependencies

```

## Features

- **Job Queue Management**: Organized job queue system with status tracking
- **Parallel Processing**: Multi-process execution for concurrent job processing
- **Data Synchronization**: Automated data pool synchronization before execution
- **Result Monitoring**: Real-time monitoring of reconciliation execution
- **Automatic Cleanup**: Data cleanup and reversion after job completion
- **Result Fetching**: Automated retrieval of reconciliation results
- **Notification System**: Configurable notification backends for job results
- **Report Generation**: Console and formatted reports for job summaries

## Prerequisites

- Python 3.6+
- Access to MSSQL database
- Required Python packages (see `requirements.txt`)

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd recon-automator
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure the application:
   - Create `config/settings.py` with database credentials and settings
   - Create reconciliation configuration files in `config/recons/` directory

## Configuration

### Settings File

Create `config/settings.py` with the following structure:

```python
# Database Configuration
MSSQL_SERVER = "your-server.database.windows.net"
MSSQL_DATABASE = "your-database"
MSSQL_USERNAME = "your-username"
MSSQL_PASSWORD = "your-password"

# Environment
ENV = 'your-environment'

# Job Queue Directories
PENDING_DIR = "job_queue/1_pending"
RUNNING_DIR = "job_queue/2_running"
COMPLETED_DIR = "job_queue/3_completed"
FAILED_DIR = "job_queue/4_failed"

# Worker Configuration
WORKER_SLEEP_INTERVAL = 10
MAX_CONCURRENT_JOBS = 4
MONITORING_TIMEOUT_SECONDS = 3600
MONITOR_EVERY_X_SECONDS = 30
```

### Reconciliation Configuration

Each reconciliation requires a YAML configuration file in `config/recons/` directory. Use the `generate_starter_config.py` utility to create starter configurations.

## Usage

### Queue a Reconciliation Job

To queue one or more reconciliation jobs:

```bash
python trigger_recon.py <ReconName1> <ReconName2> ...
```

**Example:**
```bash
python trigger_recon.py BQ123 BQ456 BQ789
```

This command:
- Validates that configuration files exist for each recon
- Generates a unique Run ID from the database
- Creates a job file in the pending queue
- Returns success/failure status for each recon

### Process Jobs

To process pending jobs:

```bash
python worker.py
```

The worker:
- Scans the pending job queue
- Moves jobs to the running queue
- Processes jobs in parallel (up to `MAX_CONCURRENT_JOBS`)
- Executes the full reconciliation workflow:
  1. **Synchronizing Data**: Syncs stateful pool for the job
  2. **Triggering Recon**: Executes the reconciliation
  3. **Monitoring**: Waits for completion
  4. **Cleaning Up**: Reverts and cleans up data
  5. **Fetching Results**: Retrieves reconciliation results
  6. **Notifying**: Sends notifications
- Moves completed jobs to the completed queue
- Moves failed jobs to the failed queue
- Displays a summary report

### Generate Starter Configuration

To generate a starter configuration file for a new reconciliation:

```bash
python generate_starter_config.py <ReconName> <Table1> <Table2> ... [-v VOLUME]
```

**Example:**
```bash
python generate_starter_config.py BQ123 dbo.Table1 dbo.Table2 -v 1000
```

This command:
- Profiles the specified tables
- Generates a starter YAML configuration
- Requires manual updates for:
  - Primary key columns
  - Composite key columns
  - Data value formats (static, pattern, etc.)

### Migrate YAML Configuration

To migrate old YAML configurations to the new format:

```bash
python migrate_yaml.py <old_config.yaml> [another_config.yaml] ...
```

## Workflow

1. **Job Creation**: Use `trigger_recon.py` to create jobs in the pending queue
2. **Job Processing**: Run `worker.py` to process pending jobs
3. **Data Synchronization**: Worker syncs data pools before execution
4. **Execution**: Reconciliation is triggered and monitored
5. **Result Retrieval**: Results are fetched from the database
6. **Cleanup**: Data is cleaned up and reverted
7. **Notification**: Results are sent via configured notification backends
8. **Job Completion**: Jobs are moved to completed/failed queues

## Job Queue States

- **Pending**: Job is queued and waiting to be processed
- **Running**: Job is currently being processed
- **Synchronizing Data**: Data pool is being synchronized
- **Triggering Recon**: Reconciliation is being triggered
- **Monitoring**: Waiting for reconciliation to complete
- **Cleaning Up**: Data cleanup is in progress
- **Completed**: Job completed successfully
- **Failed**: Job failed with an error

## Monitoring

The worker provides real-time monitoring:
- Job status updates
- Execution progress
- Error messages
- Duration tracking
- Summary reports

## Notification

The system supports configurable notification backends. Configure notification settings in the notification service configuration.

## Error Handling

- Failed jobs are moved to the `4_failed/` directory
- Error messages are captured in job files
- Job history tracks all status changes
- Worker continues processing other jobs even if one fails

## Best Practices

1. **Configuration Management**: Keep sensitive configuration files out of version control
2. **Job Monitoring**: Regularly check the failed queue for issues
3. **Resource Management**: Adjust `MAX_CONCURRENT_JOBS` based on system resources
4. **Timeout Configuration**: Set appropriate `MONITORING_TIMEOUT_SECONDS` for long-running recons
5. **Cleanup**: Periodically archive or remove old completed/failed jobs

## Troubleshooting

### No Jobs Processed
- Check that jobs exist in `job_queue/1_pending/`
- Verify configuration files exist for the recon names
- Check database connectivity

### Jobs Failing
- Review error messages in job files in `job_queue/4_failed/`
- Check database connection settings
- Verify reconciliation configuration files are valid
- Review monitoring timeout settings

### Database Connection Issues
- Verify database credentials in `config/settings.py`
- Check network connectivity to database server
- Ensure database server is accessible

## Development

### Backup Files

The repository contains backup files (`*_bkp*.py`) that are excluded from version control. These are kept for reference but should not be used in production.

### Adding New Services

New services can be added to `app/services/` and imported in `worker.py` as needed.

## Security Notes

- **Never commit** `config/settings.py` or `config/recons/*.yaml` files
- Use environment variables or secure configuration management for sensitive data
- Keep database credentials secure
- Review job queue files before committing (they may contain sensitive data)

## License

[Add your license information here]

## Support

[Add support contact information here]

