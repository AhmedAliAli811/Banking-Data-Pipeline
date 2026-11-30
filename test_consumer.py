
from src.ingestion.kafka_consumer import create_consumer

consumer = create_consumer()

try:
    print("Consumer created. Waiting for messages...")

    for _ in range(5):
        msg = consumer.poll(5)

        if msg is None:
            print("No message received.")
            continue

        if msg.error():
            print("Kafka error:", msg.error())
            continue

        print(
            f"Topic: {msg.topic()} | "
            f"Partition: {msg.partition()} | "
            f"Offset: {msg.offset()}"
        )

finally:
    consumer.close()
