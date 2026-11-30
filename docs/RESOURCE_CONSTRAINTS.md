

\# Resource Constraints



\## Development Environment



\- Host RAM: 8 GB

\- Docker Memory: \~4 GB

\- CPU: 8 logical CPUs

\- OS: Windows with Docker Desktop (Linux containers)



\## Development Principles



1\. Run only the services required for the current development phase.

2\. Avoid unnecessary background services.

3\. Configure explicit memory limits where supported.

4\. Prefer lightweight local configurations.

5\. Keep cloud-based workloads outside the local Docker environment.

6\. Validate resource consumption before adding new services.



\## Local Development Strategy



\- Kafka: Single-node KRaft.

\- PostgreSQL: Start only when required.

\- Debezium: Introduce after Kafka validation.

\- MinIO: Start when implementing the storage layer.

\- Airflow: Introduce separately after pipeline components are ready.

\- Snowflake: Cloud-hosted.



