
from confluent_kafka import Consumer

from src.ingestion.config import *


def create_consumer():
    consumer = Consumer({
        "bootstrap.servers": KAFKA_BOOTSTRAP_SERVERS,
        "group.id": KAFKA_GROUP_ID,
        "auto.offset.reset": KAFKA_AUTO_OFFSET_RESET,
        "enable.auto.commit": False,
        "enable.auto.offset.store": False,
    })

    consumer.subscribe(KAFKA_TOPICS)

    return consumer
