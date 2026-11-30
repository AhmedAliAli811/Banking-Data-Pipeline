\# ADR-001: Use Kafka KRaft Mode



\## Decision

Use Apache Kafka in KRaft mode with a combined

Broker and Controller process.



\## Consequences

\- Kafka manages metadata using the KRaft quorum.

\- Single-node configuration is suitable for local development.

\- This configuration does not provide production high availability.

