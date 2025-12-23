#type: ignore
import os
from dotenv import load_dotenv
import pymysql

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

MYSQL_HOST = os.getenv("MYSQL_HOST")
MYSQL_USER = os.getenv("MYSQL_USER")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD")
MYSQL_PORT = int(os.getenv("MYSQL_PORT"))

try:
    connection = pymysql.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        port=MYSQL_PORT,
        charset='utf8mb4'
    )
    
    with connection.cursor() as cursor:
        cursor.execute("SHOW DATABASES;")
        databases = cursor.fetchall()
        print("Connection successful!")
        print("Databases:", [db[0] for db in databases])
        
    connection.close()

except Exception as e:
    print(f"Connection failed: {e}")