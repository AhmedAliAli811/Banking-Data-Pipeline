import uuid

from src.ingestion.kafka_consumer import create_consumer
from src.storage.minio_client import get_minio_client, check_bucket , upload_batch
import json
import time
from src.ingestion.config import KAFKA_TOPICS , BATCH_MAX_EVENTS , BATCH_MAX_INTERVAL_SECONDS
from datetime import datetime , timezone
from confluent_kafka import TopicPartition
def flush_batch(topic , batch , offsets , minio_client):
    if not batch:
        return []

    table_name = topic.split(".")[-1]
    now = datetime.now(timezone.utc)
    object_key = (
        f"{table_name}/year={now.year}/month={now.month:02d}/day={now.day:02d}/batch_{uuid.uuid4().hex}.jsonl"
    )
    jsonl = "\n".join(json.dumps(record) for record in batch)
    upload_batch(minio_client , object_key , jsonl)
    return [
        TopicPartition(topic,partition,offset+1) for partition, offset in offsets.items()
    ]




def main():
    consumer = create_consumer()
    minio_client = get_minio_client()
    
    try:
        check_bucket(minio_client)
        print("Banking ingestion pipeline started.")
        batches = {
            topic:[]
            for topic in KAFKA_TOPICS
        }
        last_upload_time = {
            topic:time.monotonic()
            for topic in KAFKA_TOPICS
        }
        batch_offsets = {
            topic:{}
            for topic in KAFKA_TOPICS
        }
        while True:
            print("Waiting for new messages")
            msg = consumer.poll(1.0)
            if msg is None:
                current_time = time.monotonic()
                for topic in KAFKA_TOPICS:
                    if batches[topic] and current_time - last_upload_time[topic]>= BATCH_MAX_INTERVAL_SECONDS:
                        offsets = flush_batch(topic , batches[topic] , batch_offsets[topic] , minio_client)
                        if offsets:
                            consumer.commit(offsets=offsets , asynchronous=False)
                            batches[topic].clear()
                            last_upload_time[topic] = time.monotonic()
                continue
            if msg.error():
                print(f"Kafka error: {msg.error()}")
                continue
            event = json.loads(msg.value().decode("utf-8"))
            record = {
                "topic":msg.topic(),
                "partition":msg.partition(),
                "offset":msg.offset(),
                "event":event
            }
            batches[msg.topic()].append(record)
            batch_offsets[msg.topic()][msg.partition()] = msg.offset()
            
            batch_size_reached = (
                len(batches[msg.topic()])>=BATCH_MAX_EVENTS
            )
            time_limit_reached = (
                time.monotonic() - last_upload_time[msg.topic()] >= BATCH_MAX_INTERVAL_SECONDS
            )
            if batch_size_reached or time_limit_reached:
                offsets = flush_batch(msg.topic() , batches[msg.topic()] , batch_offsets[msg.topic()] , minio_client)
                if offsets:
                    consumer.commit(offsets=offsets , asynchronous=False)
                    batches[msg.topic()].clear()
                    last_upload_time[msg.topic()] = time.monotonic()


    except KeyboardInterrupt:
        print("Stopping ingestion ")
    finally:
        consumer.close()


if __name__ == "__main__":
    main()