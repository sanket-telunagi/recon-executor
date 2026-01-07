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
- **Supporting multiple environments (E1, E2, E3)**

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
├── env.template                  # Environment configuration template
└── requirements.txt              # Python dependencies

```

## Features

- **Multi-Environment Support**: Target different environments (E1, E2, E3) with CLI flag
- **Job Queue Management**: Organized job queue system with status tracking
- **Parallel Processing**: Multi-process execution for concurrent job processing
- **Data Synchronization**: Automated data pool synchronization before execution
- **Result Monitoring**: Real-time monitoring of reconciliation execution
- **Automatic Cleanup**: Data cleanup and reversion after job completion
- **Result Fetching**: Automated retrieval of reconciliation results
- **Notification System**: Configurable notification backends for job results
- **Report Generation**: Console and formatted reports for job summaries
- **Tab Completion**: Shell autocomplete for environment names and options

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

3. Configure environment variables:
   - Copy `env.template` to `.env`
   - Fill in the database credentials for each environment

```bash
cp env.template .env
# Edit .env with your actual credentials
```

4. Configure the application:
   - Create reconciliation configuration files in `config/recons/` directory

5. (Optional) Enable tab completion:
```bash
# For bash
eval "$(register-python-argcomplete trigger_recon.py)"

# For permanent bash completion, add to ~/.bashrc:
eval "$(register-python-argcomplete trigger_recon.py)"

# For zsh, add to ~/.zshrc:
autoload -U bashcompinit
bashcompinit
eval "$(register-python-argcomplete trigger_recon.py)"
```

## Environment Configuration

### Setting Up the `.env` File

The application supports multiple environments. Configure each environment's database connection in the `.env` file:

```ini
# E1 Environment
E1_MSSQL_SERVER=example-mm-E1-db
E1_MSSQL_DATABASE=MM_MODEL
E1_MSSQL_USERNAME=adminuser
E1_MSSQL_PASSWORD=your_password_here

# E2 Environment
E2_MSSQL_SERVER=example-mm-E2-db
E2_MSSQL_DATABASE=MM_MODEL
E2_MSSQL_USERNAME=adminuser
E2_MSSQL_PASSWORD=your_password_here

# E3 Environment
E3_MSSQL_SERVER=example-mm-E3east-db
E3_MSSQL_DATABASE=MM_MODEL
E3_MSSQL_USERNAME=adminuser
E3_MSSQL_PASSWORD=your_password_here
```

### Supported Environments

| Environment | Description |
|-------------|-------------|
| `E1` | Performance Environment Test 1 |
| `E2` | Performance Environment Test 2 |
| `E3` | Performance Environment Test 3 (East Region) |

## Usage

### Queue a Reconciliation Job

To queue one or more reconciliation jobs, you must specify the target environment:

```bash
python trigger_recon.py -e <ENVIRONMENT> <ReconName1> <ReconName2> ...
```

**Options:**
- `-e, --env`: (Required) Target environment. Choices: `E1`, `E2`, `E3`

**Examples:**
```bash
# Queue single recon for E1
python trigger_recon.py -e E1 BQ123

# Queue multiple recons for E2
python trigger_recon.py -e E2 BQ123 BQ456 BQ789

# Queue recons for E3 using long option
python trigger_recon.py --env E3 BQ123 BQ456

# With tab completion enabled, type and press TAB for suggestions:
python trigger_recon.py -e E<TAB>
# Shows: E1  E2  E3
```

This command:
- Validates that configuration files exist for each recon
- Connects to the specified environment's database
- Generates a unique Run ID from the database
- Creates a job file in the pending queue with the environment info
- Returns success/failure status for each recon

### Process Jobs

To process pending jobs:

```bash
python worker.py
```

The worker:
- Scans the pending job queue
- Moves jobs to the running queue
- **Reads the target environment from each job file**
- **Connects to the appropriate database for each job**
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

1. **Job Creation**: Use `trigger_recon.py -e <ENV>` to create jobs in the pending queue
2. **Job Processing**: Run `worker.py` to process pending jobs
3. **Environment Selection**: Worker reads environment from job and connects to correct database
4. **Data Synchronization**: Worker syncs data pools before execution
5. **Execution**: Reconciliation is triggered and monitored
6. **Result Retrieval**: Results are fetched from the database
7. **Cleanup**: Data is cleaned up and reverted
8. **Notification**: Results are sent via configured notification backends
9. **Job Completion**: Jobs are moved to completed/failed queues

## Job Queue States

- **Pending**: Job is queued and waiting to be processed
- **Running**: Job is currently being processed
- **Synchronizing Data**: Data pool is being synchronized
- **Triggering Recon**: Reconciliation is being triggered
- **Monitoring**: Waiting for reconciliation to complete
- **Cleaning Up**: Data cleanup is in progress
- **Completed**: Job completed successfully
- **Failed**: Job failed with an error

## Job File Format

When a job is queued, a JSON file is created with the following structure:

```json
{
    "run_id": 12345,
    "recon_name": "BQ123",
    "environment": "E1",
    "status": "pending",
    "created_at": "2025-01-05T10:30:00.000000",
    "updated_at": "2025-01-05T10:30:00.000000",
    "history": [
        {"status": "pending", "timestamp": "2025-01-05T10:30:00.000000"}
    ]
}
```

## Monitoring

The worker provides real-time monitoring:
- Job status updates
- Environment information for each job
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
- Environment connection errors are clearly reported

## Best Practices

1. **Configuration Management**: Keep `.env` file out of version control (already in `.gitignore`)
2. **Environment Verification**: Always verify you're targeting the correct environment before running
3. **Job Monitoring**: Regularly check the failed queue for issues
4. **Resource Management**: Adjust `MAX_CONCURRENT_JOBS` based on system resources
5. **Timeout Configuration**: Set appropriate `MONITORING_TIMEOUT_SECONDS` for long-running recons
6. **Cleanup**: Periodically archive or remove old completed/failed jobs

## Troubleshooting

### Environment Configuration Errors

- Ensure `.env` file exists and has correct format
- Verify all required environment variables are set for the target environment
- Check that server addresses are correct and accessible

### No Jobs Processed
- Check that jobs exist in `job_queue/1_pending/`
- Verify configuration files exist for the recon names
- Check database connectivity for the specified environment

### Jobs Failing
- Review error messages in job files in `job_queue/4_failed/`
- Check database connection settings in `.env`
- Verify the environment specified in the job matches a configured environment
- Verify reconciliation configuration files are valid
- Review monitoring timeout settings

### Database Connection Issues
- Verify database credentials in `.env` for the specific environment
- Check network connectivity to database server
- Ensure database server is accessible from the running machine

### Tab Completion Not Working
- Ensure `argcomplete` is installed: `pip install argcomplete`
- Run the activation command: `eval "$(register-python-argcomplete trigger_recon.py)"`
- For permanent setup, add the activation command to your shell's rc file

## Development

### Backup Files

The repository contains backup files (`*_bkp*.py`) that are excluded from version control. These are kept for reference but should not be used in production.

### Adding New Services

New services can be added to `app/services/` and imported in `worker.py` as needed.

### Adding New Environments

To add a new environment:

1. Add the environment variables to `.env`:
```ini
NEW_ENV_MSSQL_SERVER=your-server.database.windows.net
NEW_ENV_MSSQL_DATABASE=your_database
NEW_ENV_MSSQL_USERNAME=your_username
NEW_ENV_MSSQL_PASSWORD=your_password
```

2. Update `config/settings.py` to include the new environment in `VALID_ENVIRONMENTS`:
```python
VALID_ENVIRONMENTS = ['E1', 'E2', 'E3', 'NEW_ENV']
```

3. Update `trigger_recon.py` to include the new environment in `VALID_ENVIRONMENTS`:
```python
VALID_ENVIRONMENTS = ['E1', 'E2', 'E3', 'NEW_ENV']
```

## Security Notes

- **Never commit** `.env`, `config/settings.py`, or `config/recons/*.yaml` files
- Use environment variables or secure configuration management for sensitive data
- Keep database credentials secure
- Review job queue files before committing (they may contain sensitive data)
- The `env.template` file contains placeholder values only

## License

[Add your license information here]

## Support

[Add support contact information here]
