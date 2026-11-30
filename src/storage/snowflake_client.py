import os
from pathlib import Path

import snowflake.connector
from dotenv import load_dotenv
from cryptography.hazmat.primitives import serialization


PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv()


def get_snowflake_connection():

    private_key_path = PROJECT_ROOT / os.getenv(
        "SNOWFLAKE_PRIVATE_KEY_PATH"
    )

    passphrase = os.getenv("SNOWFLAKE_PRIVATE_KEY_PASSPHRASE")

    with open(private_key_path, "rb") as key_file:
        private_key = serialization.load_pem_private_key(
            key_file.read(),
            password=passphrase.encode("utf-8"),
        )

    private_key_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )

    connection = snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        role=os.getenv("SNOWFLAKE_ROLE"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database=os.getenv("SNOWFLAKE_DATABASE"),
        schema=os.getenv("SNOWFLAKE_SCHEMA"),
        authenticator="SNOWFLAKE_JWT",
        private_key=private_key_bytes,
    )

    return connection

def get_manifest_status(cursor , object_key):
    cursor.execute(
        """
        select status 
        from BANKING_DWH.RAW.RAW_FILE_LOADS
        where OBJECt_KEY = %(object_key)s
        order by CREATED_AT desc
        limit 1
        """,
        {"object_key": object_key}
    )

    result = cursor.fetchone()

    return result[0] if result else None

def register_file(cursor, object_key, etag, file_size):
    cursor.execute(
        """
        MERGE INTO BANKING_DWH.RAW.RAW_FILE_LOADS target
        USING (
            SELECT
                %s AS OBJECT_KEY,
                %s AS ETAG,
                %s AS FILE_SIZE
        ) source
        ON target.OBJECT_KEY = source.OBJECT_KEY

        WHEN MATCHED THEN UPDATE SET
            ETAG = source.ETAG,
            FILE_SIZE = source.FILE_SIZE,
            STATUS = 'PENDING',
            ERROR_MESSAGE = NULL

        WHEN NOT MATCHED THEN INSERT (
            OBJECT_KEY,
            ETAG,
            FILE_SIZE,
            STATUS
        )
        VALUES (
            source.OBJECT_KEY,
            source.ETAG,
            source.FILE_SIZE,
            'PENDING'
        )
        """,
        (object_key, etag, file_size),
    )
def update_file_status(cursor, object_key, status, rows_loaded=0, error = None):
    cursor.execute(
        """
        update RAW_FILE_LOADS
        set 
            STATUS = %s, 
            ROWS_LOADED = %s , 
            LOADED_AT = case when %s = 'LOADED' then CURRENT_TIMESTAMP() else LOADED_AT END,
            ERROR_MESSAGE = %s
        WHERE OBJECT_KEY = %s
        """,
        (status , rows_loaded , status , error , object_key)
    )

if __name__ == "__main__":

    connection = get_snowflake_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                CURRENT_USER(),
                CURRENT_ROLE(),
                CURRENT_WAREHOUSE(),
                CURRENT_DATABASE(),
                CURRENT_SCHEMA()
        """)

        result = cursor.fetchone()

        print("Snowflake connection successful!")
        print(f"Current user: {result[0]}")
        print(f"Current role: {result[1]}")
        print(f"Current warehouse: {result[2]}")
        print(f"Current database: {result[3]}")
        print(f"Current schema: {result[4]}")

        cursor.close()

    finally:
        connection.close()
