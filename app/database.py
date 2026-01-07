import pymssql
from contextlib import contextmanager
from config import settings


@contextmanager
def mssql_connection(env_config=None):
    """
    Provides a transactional scope around a series of operations.
    
    Args:
        env_config: Optional dictionary containing environment-specific database settings.
                   If None, first checks for current environment config (set via 
                   settings.set_current_environment()), then falls back to default settings.
                   Expected keys: MSSQL_SERVER, MSSQL_USERNAME, MSSQL_PASSWORD, MSSQL_DATABASE
    
    Yields:
        pymssql connection object
    
    Example:
        # Using default settings or current environment
        with mssql_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
        
        # Using environment-specific settings (explicit)
        env_config = settings.get_env_settings('PET2')
        with mssql_connection(env_config) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
    """
    conn = None
    try:
        # Priority: 1) Explicit config, 2) Current env config, 3) Default settings
        if env_config is None:
            env_config = settings.get_current_env_config()
        
        if env_config:
            server = env_config['MSSQL_SERVER']
            user = env_config['MSSQL_USERNAME']
            password = env_config['MSSQL_PASSWORD']
            database = env_config['MSSQL_DATABASE']
            env_name = env_config.get('ENV', 'Unknown')
        else:
            # Fall back to default settings (legacy support)
            print("using fallback settings")
            server = settings.MSSQL_SERVER
            user = settings.MSSQL_USERNAME
            password = settings.MSSQL_PASSWORD
            database = settings.MSSQL_DATABASE
            env_name = settings.ENV
        
        conn = pymssql.connect(
            server=server,
            user=user,
            password=password,
            database=database,
            as_dict=True  # Optional: rows are returned as dictionaries
        )
        yield conn
    except Exception as e:
        print(f"Database connection error (Environment: {env_name}): {e}")
        raise
    finally:
        if conn:
            conn.close()
