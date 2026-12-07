"""
Shared settings used by every script and by the Streamlit app.

The MySQL user/password are for a LOCAL database that only runs on this computer.
You can override any of them with environment variables, e.g.
    export MYSQL_PASSWORD=something_else
"""
import os

MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.environ.get("MYSQL_PORT", "3306"))
MYSQL_USER = os.environ.get("MYSQL_USER", "dsci551")
MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "dsci551_project")
MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "la_flights")

FIREBASE_URL = os.environ.get("FIREBASE_URL", "https://project-dsci551-3b232-default-rtdb.firebaseio.com")


def connect(database=MYSQL_DATABASE):
    # Imported here so scripts that never touch MySQL don't need the library loaded
    import mysql.connector
    return mysql.connector.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=database,
        allow_local_infile=True,
    )
