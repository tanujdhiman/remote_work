#type: ignore
import os
from dotenv import load_dotenv
import psycopg2
import sys

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

PG_HOST = os.getenv("PG_HOST")
PG_PORT = int(os.getenv("PG_PORT"))
PG_USER = os.getenv("PG_USER")
PG_PASSWORD = os.getenv("PG_PASSWORD")
PG_DATABASE = os.getenv("PG_DATABASE")

try:
    connection = psycopg2.connect(
        host=PG_HOST,
        port=PG_PORT,
        user=PG_USER,
        password=PG_PASSWORD,
        database=PG_DATABASE
    )
    cursor = connection.cursor()

    cursor.execute("SELECT version();")
    version = cursor.fetchone()
    print("PostgreSQL connection successful")
    print("Version:", version[0])

    cursor.execute("SELECT datname FROM pg_database;")
    databases = cursor.fetchall()
    print("Databases:", [db[0] for db in databases])

    cursor.close()
    connection.close()

except psycopg2.Error as e:
    print("PostgreSQL connection failed:", e)