
import os
import tempfile
from pathlib import Path

from src.storage.minio_client import get_minio_client
from src.storage.snowflake_client import get_snowflake_connection

OBJECT_KEY = (
    "accounts/year=2026/month=11/day=23/"
    "batch_2d8e2516ccc8424c916040a7fba9659b.jsonl"
)

BUCKET = os.getenv("MINIO_BUCKET")

minio = get_minio_client()
connection = get_snowflake_connection()
cursor = connection.cursor()

try:
    # Download one file from MinIO
    with tempfile.TemporaryDirectory() as temp_dir:
        local_file = Path(temp_dir) / Path(OBJECT_KEY).name

        minio.download_file(BUCKET, OBJECT_KEY, str(local_file))
        print(f"Downloaded: {local_file.stat().st_size} bytes")

        # Upload file to Snowflake internal stage
        stage_folder = OBJECT_KEY.rsplit("/", 1)[0]

        with open(local_file, "rb") as file_stream:
            cursor.execute(
                f"PUT file://{local_file.name} "
                f"@BANKING_DWH.RAW.BANKING_RAW_STAGE/{stage_folder} "
                "AUTO_COMPRESS=FALSE OVERWRITE=TRUE",
                file_stream=file_stream,
            )

        print("File uploaded to Snowflake stage!")
        print(cursor.fetchall())

    # Load JSONL records into RAW_CDC_EVENTS
    cursor.execute(f"""
        COPY INTO BANKING_DWH.RAW.RAW_CDC_EVENTS
        (TOPIC, PARTITION_ID, KAFKA_OFFSET, EVENT, SOURCE_FILE, FILE_ROW_NUMBER)
        FROM (
            SELECT
                $1:topic::STRING,
                $1:partition::NUMBER,
                $1:offset::NUMBER,
                $1:event,
                METADATA$FILENAME,
                METADATA$FILE_ROW_NUMBER
            FROM @BANKING_DWH.RAW.BANKING_RAW_STAGE/{stage_folder}/{local_file.name}
        )
        FILE_FORMAT = (
            FORMAT_NAME = 'BANKING_DWH.RAW.BANKING_JSON_FORMAT'
        )
        ON_ERROR = 'ABORT_STATEMENT'
    """)

    print("COPY result:")
    print(cursor.fetchall())

    # Verify loaded records
    cursor.execute("""
        SELECT
            TOPIC,
            COUNT(*) AS ROW_COUNT,
            MIN(KAFKA_OFFSET),
            MAX(KAFKA_OFFSET)
        FROM BANKING_DWH.RAW.RAW_CDC_EVENTS
        GROUP BY TOPIC
    """)

    print("Loaded data:")
    for row in cursor.fetchall():
        print(row)

finally:
    cursor.close()
    connection.close()
