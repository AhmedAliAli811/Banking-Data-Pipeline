import os
import boto3
from dotenv import load_dotenv
from botocore.client import Config
import json
from datetime import datetime, timezone

load_dotenv()

def get_minio_client():
    endpoint_url = os.getenv( "MINIO_ENDPOINT" if os.getenv("DOCKER_ENV") == "true" else "MINIO_LOCAL_ENDPOINT")
    aws_access_key_id = os.getenv("MINIO_ACCESS_KEY")
    aws_secret_access_key = os.getenv("MINIO_SECRET_KEY")

    return boto3.client(
        "s3",
        endpoint_url = endpoint_url,
        aws_access_key_id = aws_access_key_id,
        aws_secret_access_key = aws_secret_access_key,
        config = Config(signature_version = "s3v4" , region_name = "us-east-1")
    )
def check_bucket(client):
    bucket = os.getenv("MINIO_BUCKET")
    response = client.list_buckets()
    buckets = [item["Name"] for item in response["Buckets"]]

    if bucket not in buckets:
        raise RuntimeError(f"Bucket '{bucket}' does not exists")
    print(f"Successfully connected to Minio. Bucket '{bucket}' exists")

def upload_batch(client, object_key, jsonl_content):
    bucket = os.getenv("MINIO_BUCKET")

    client.put_object(
        Bucket=bucket,
        Key=object_key,
        Body=jsonl_content.encode("utf-8"),
        ContentType="application/x-ndjson"
    )

    print(f"Uploaded successfully: {object_key}")
def list_raw_files(client):
    bucket = os.getenv("MINIO_BUCKET")
    paginator = client.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket = bucket):
        for item in page.get("Contents" , []):
            yield {
                "object_key": item["Key"],
                "etag":item["ETag"].strip(""),
                "file_size":item["Size"]
            }
def download_raw_file(client , object_key , destination):
    bucket = os.getenv("MINIO_BUCKET")
    client.download_file(
        bucket , object_key , str(destination)
    )
    return destination

if __name__ == "__main__":
    client = get_minio_client()
    check_bucket(client)
