import tempfile
from pathlib import Path
from src.storage.minio_client import get_minio_client , list_raw_files , download_raw_file
from src.storage.snowflake_client import get_manifest_status , get_snowflake_connection , register_file , update_file_status


def load_file(cursor, object_key, local_path):
    stage_path = object_key.rsplit("/", 1)[0]

    local_file_uri = f"file://{local_path.resolve().as_posix()}"
    put_query = (
        f"PUT '{local_file_uri}' "
        f"@BANKING_RAW_STAGE/{stage_path}/ "
        "AUTO_COMPRESS=FALSE OVERWRITE=TRUE"
    )

    print(f"Uploading local file: {local_file_uri}")
    cursor.execute(put_query)

    cursor.execute(
        f"""
        COPY INTO RAW_CDC_EVENTS (
            TOPIC,
            PARTITION_ID,
            KAFKA_OFFSET,
            EVENT,
            SOURCE_FILE,
            FILE_ROW_NUMBER
        )
        FROM (
            SELECT
                $1:topic::STRING,
                $1:partition::NUMBER,
                $1:offset::NUMBER,
                $1:event,
                METADATA$FILENAME,
                METADATA$FILE_ROW_NUMBER
            FROM @BANKING_RAW_STAGE/{stage_path}/
        )
        FILE_FORMAT = (FORMAT_NAME = BANKING_JSON_FORMAT)
        FILES = ('{Path(object_key).name}')
        ON_ERROR = 'ABORT_STATEMENT'
        """
    )

    return cursor.fetchall()

def main():
    minio_client = get_minio_client()
    snowflake_connection = get_snowflake_connection()
    failed_files = []

    try:
        cursor = snowflake_connection.cursor()
        for file_info in list_raw_files(minio_client):
            object_key = file_info["object_key"]
            etag = file_info["etag"]
            file_size = file_info["file_size"]

            if get_manifest_status(cursor , object_key) == "LOADED":
                print(f"Skipping Already Loaded file: {object_key}")
                continue
            print(f"Processing: {object_key}")
            register_file(cursor , object_key , etag , file_size)
            snowflake_connection.commit()

            try:
                with tempfile.TemporaryDirectory() as temp_dir:
                    local_path = Path(temp_dir) / Path(object_key).name

                    download_raw_file(minio_client , object_key , local_path)
                    copy_results = load_file(cursor,object_key,local_path)

                rows_loaded = sum(
                    result[3] for result in copy_results
                    if result[1] == "LOADED"
                )

                update_file_status(
                    cursor,
                    object_key,
                    "LOADED",
                    rows_loaded=rows_loaded,
                )
                snowflake_connection.commit()

                print(
                    f"Loaded {rows_loaded} rows from {object_key}"
                )

            except Exception as error:
                snowflake_connection.rollback()

                update_file_status(
                    cursor,
                    object_key,
                    "FAILED",
                    error=str(error)[:1000],
                )
                snowflake_connection.commit()
                failed_files.append(object_key)
                print(f"Failed: {object_key} | {error}")

        cursor.close()
        if failed_files:
            raise RuntimeError(
                f"Failed to load {len(failed_files)} files: {failed_files}"
            )

    finally:
        snowflake_connection.close()


if __name__ == "__main__":
    main()