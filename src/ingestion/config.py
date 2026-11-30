
import os
from dotenv import load_dotenv

load_dotenv()


KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS")

KAFKA_GROUP_ID = os.getenv("KAFKA_GROUP_ID")

KAFKA_AUTO_OFFSET_RESET = os.getenv("KAFKA_AUTO_OFFSET_RESET")

KAFKA_TOPICS = [
    "banking.banking.customers",
    "banking.banking.accounts",
    "banking.banking.transfers",
    "banking.banking.ledger_transactions",
    "banking.banking.ledger_entries",
]


MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY")
MINIO_BUCKET = os.getenv("MINIO_BUCKET")

BATCH_MAX_EVENTS = 1000
BATCH_MAX_INTERVAL_SECONDS = 60
