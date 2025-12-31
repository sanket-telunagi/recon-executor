import pymssql
from contextlib import contextmanager
from config import settings

@contextmanager
def mssql_connection():
    """Provides a transactional scope around a series of operations."""
    conn = None
    try:
        conn = pymssql.connect(
            server=settings.MSSQL_SERVER,
            user=settings.MSSQL_USERNAME,
            password=settings.MSSQL_PASSWORD,
            database=settings.MSSQL_DATABASE,
            as_dict=True  # Optional: rows are returned as dictionaries
        )
        yield conn
    except Exception as e:
        print(f"Database connection error: {e}")
        raise
    finally:
        if conn:
            conn.close()
