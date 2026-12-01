
# Banking Data Engineering Pipeline

A banking data pipeline that captures database changes, streams them through Kafka, stores raw events in MinIO, and loads them into Snowflake for transformation and analysis.

I built this project to work through a realistic data engineering workflow, from generating transactional data and capturing changes at the database level to building analytical models and orchestrating the pipeline.

The project combines batch processing and Change Data Capture (CDC). Instead of periodically extracting entire database tables, Debezium captures changes from PostgreSQL and publishes them to Kafka. A Python consumer processes those events and stores them in object storage, where they can be loaded into Snowflake and transformed using dbt.

## Architecture

![Banking Pipeline Architecture](docs/images/Project-Architecture.png)

The main data flow is:

1. PostgreSQL stores the banking data.
2. Debezium captures database changes using CDC.
3. Kafka receives the change events.
4. A Python consumer reads Kafka messages and writes them to MinIO.
5. Data is loaded from MinIO into Snowflake RAW.
6. dbt transforms the raw data into staging, intermediate, and mart models.
7. Airflow orchestrates the batch loading and transformation workflow.

## Technologies

| Technology | Purpose |
|---|---|
| PostgreSQL 16 | Source database for banking transactions and related entities |
| Debezium 3.7 | Captures database changes through CDC |
| Apache Kafka 4.3 | Handles streaming events |
| Python | Data generation, Kafka consumption, and ingestion logic |
| MinIO | S3-compatible object storage for raw event files |
| Snowflake | Cloud data warehouse |
| dbt Core 1.9 | SQL transformations, data modeling, and testing |
| Apache Airflow 3.2 | Workflow orchestration and scheduling |
| Docker Compose | Runs and connects the infrastructure services |

Kafka uses KRaft mode, so the project does not require a separate ZooKeeper service.

## How the Pipeline Works

### 1. Source Data Generation

The project uses two Python scripts to prepare and generate banking data.

**Initial data seeding — `seed.py`**

The seed script creates the initial banking dataset in PostgreSQL, including customers, accounts, and an initial set of transfers. This provides the source data needed to start the pipeline.

**Continuous data generation — `stream.py`**

After the initial data is created, the stream script generates additional banking activity, mainly new transfers. These operations are written to PostgreSQL, where Debezium captures the resulting database changes and publishes them to Kafka.

PostgreSQL remains the source of truth. Database operations are handled through transactions, preserving ACID properties:

- **Atomicity:** A transaction is committed as a complete operation or rolled back.
- **Consistency:** Database constraints maintain valid banking records.
- **Isolation:** Concurrent transactions are handled according to PostgreSQL's transaction isolation rules.
- **Durability:** Committed changes are persisted by PostgreSQL.

This keeps the generated banking activity consistent at the source before it enters the CDC pipeline.

### 2. Change Data Capture

Debezium connects to PostgreSQL and captures changes from the configured tables. Instead of repeatedly querying the source tables, it reads the PostgreSQL change log and publishes the captured events to Kafka topics.

This allows inserts and updates to be processed as they happen.

### 3. Kafka and MinIO Ingestion

A Python consumer subscribes to the Debezium topics and processes the incoming events. The consumer stores the events in MinIO, keeping the raw data available for downstream processing.

Files are organized using time-based partitions. Kafka consumer offsets help maintain progress across restarts, while the ingestion process avoids uploading files that have already been processed.

### 4. Snowflake Loading

The batch ingestion process reads the files from MinIO and loads them into Snowflake.

The raw events are stored in the `RAW` schema, with CDC event information retained for downstream transformations. This separates the original ingested data from the analytical models.

### 5. dbt Transformations

dbt handles the transformation layer inside Snowflake. The models are organized into three layers:

**Staging**

The staging models prepare the source data for further processing. They handle column selection, renaming, type conversion, and basic cleanup.

**Intermediate**

The intermediate models combine related entities and prepare reusable business logic. Examples include enriched transfers, account balances, and enriched ledger transactions.

**Marts**

The mart layer contains models intended for analytical use, including:

- `DIM_CUSTOMERS`
- `DIM_ACCOUNTS`
- `DIM_DATE`
- `FCT_TRANSFERS`
- `FCT_LEDGER_TRANSACTIONS`
- `AGG_DAILY_BANKING_KPIS`

The project also includes dbt tests to validate important assumptions and relationships between models.

#### dbt Lineage

The following graph shows how data moves between the source, staging, intermediate, and mart models.

![dbt Model Lineage](docs/images/dbt-lineage.png)

### 6. Airflow Orchestration

Airflow manages the batch part of the pipeline through the `banking_batch_pipeline` DAG.

The DAG runs every 10 minutes and contains the following main tasks:

1. Load new files from MinIO into Snowflake.
2. Run dbt transformations.
3. Execute dbt tests.

This keeps ingestion, transformation, and validation within one scheduled workflow.

![Airflow DAG](docs/images/airflow-dag.png)

## Data Validation

Data quality is handled through dbt tests. The project includes checks such as:

- Primary-key uniqueness.
- Not-null constraints.
- Referential integrity between related models.
- Additional model-specific validation.

The dbt project currently contains **56 data tests across 16 models**.

The ingestion process also tracks previously uploaded files to avoid processing the same files repeatedly.

## Project Structure

```text
Banking Pipeline/
├── airflow/
│   └── dags/
│       └── banking_batch_pipeline.py
├── dbt/
│   └── banking_dbt/
│       ├── models/
│       │   ├── staging/
│       │   ├── intermediate/
│       │   └── marts/
│       ├── macros/
│       ├── tests/
│       └── dbt_project.yml
├── docs/
│   ├── decisions/
│   ├── images/
│   └── RESOURCE_CONSTRAINTS.md
├── infrastructure/
│   ├── kafka/
│   │   └── debezium/
│   └── postgres/
│       └── init/
├── src/
│   ├── data_generation/
│   ├── ingestion/
│   └── storage/
├── .env.example
├── .gitignore
├── compose.yaml
└── requirements.txt
```

## Running the Project Locally

The project was developed on Windows using Docker Desktop, Docker Compose, and Python.

### Prerequisites

- Docker Desktop with Docker Compose.
- Python 3.11.
- A Snowflake account.
- A Snowflake user with the required database, schema, warehouse, and role permissions.
- An RSA private key configured for Snowflake key-pair authentication.

### 1. Clone the Repository

```bash
git clone https://github.com/AhmedAliAli811/Banking-Data-Pipeline
cd "Banking Pipeline"
```

### 2. Configure Environment Variables

Create a local `.env` file from the example:

**PowerShell:**

```powershell
Copy-Item .env.example .env
```

Update the values in `.env` with your local configuration.

Place your Snowflake private key at:

```text
secrets/snowflake_rsa_key.p8
```

The private key and `.env` file should remain local and must not be committed to Git.

### 3. Install Python Dependencies

Create and activate a virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Install the project dependencies:

```powershell
pip install -r requirements.txt
```

### 4. Start the Infrastructure

Start PostgreSQL, Kafka, MinIO, and Debezium:

```powershell
docker compose up -d postgres kafka minio connect
```

Check that the services are running:

```powershell
docker compose ps
```

### 5. Initialize Airflow

Run the Airflow database migration:

```powershell
docker compose run --rm airflow-init
```

Start the Airflow services:

```powershell
docker compose up -d airflow-apiserver airflow-scheduler airflow-dag-processor
```

The Airflow interface is available at:

```text
http://localhost:8080
```

The current local development configuration uses the Airflow simple authentication manager. Change its default credentials before exposing the interface beyond your local machine.

### 6. Register the Debezium Connector

After Kafka Connect is running, register the PostgreSQL connector using the supplied PowerShell script:

```powershell
.\infrastructure\kafka\debezium\register_connector.ps1
```

Check the connector through the Kafka Connect REST API:

```text
http://localhost:8083/connectors
```

### 7. Generate Banking Data

Use the scripts in `src/data_generation` to populate PostgreSQL and generate additional banking activity.

- `seed.py` creates the initial customers, accounts, and transfers.
- `stream.py` generates additional banking activity, mainly transfers.

PostgreSQL transactions preserve ACID properties while Debezium captures the resulting changes.

### 8. Run the Python Consumer

Start the ingestion consumer:

```powershell
python -m src.ingestion.main
```

The consumer reads Kafka events and writes them to MinIO.

Keep the consumer running while generating new banking activity.

### 9. Run dbt

The dbt service is available through the Compose `dbt` profile.

Check the dbt version:

```powershell
docker compose --profile dbt run --rm dbt --version
```

Run transformations:

```powershell
docker compose --profile dbt run --rm dbt run
```

Run tests:

```powershell
docker compose --profile dbt run --rm dbt test
```

Generate dbt documentation:

```powershell
docker compose --profile dbt run --rm dbt docs generate
```

To view the documentation and lineage graph:

```powershell
docker compose --profile dbt run --rm -p 8081:8081 dbt docs serve --host 0.0.0.0 --port 8081
```

Open:

```text
http://localhost:8081
```

### 10. Run the Scheduled Pipeline

Once the infrastructure, connector, and ingestion process are running, open the Airflow interface and enable the `banking_batch_pipeline` DAG.

The DAG handles recurring MinIO-to-Snowflake loading, dbt execution, and data testing.

## Engineering Decisions

A few implementation decisions were made based on the project's requirements and available resources.

**Kafka KRaft instead of ZooKeeper**

The project uses Kafka's built-in KRaft mode, avoiding the need to maintain a separate ZooKeeper service.

**MinIO for Raw Storage**

MinIO provides an S3-compatible object storage layer locally. It keeps raw ingestion files separate from the Snowflake transformation layer.

**Snowflake as the Analytical Warehouse**

Snowflake handles SQL transformations and analytical models, while MinIO provides the intermediate raw storage.

**dbt Model Layers**

Separating staging, intermediate, and mart models makes the transformation logic easier to maintain and test.

**Resource Constraints**

The project runs on a local development machine with limited memory. Service memory limits and a lightweight architecture were used to keep the environment manageable. Some cloud services and additional infrastructure were intentionally avoided to control costs.

More details about resource constraints and implementation decisions are available in the `docs` directory.

## Current Scope

This repository focuses on the local development and demonstration of an end-to-end banking data pipeline.

It includes:

- CDC ingestion.
- Kafka streaming.
- Object storage.
- Snowflake loading.
- dbt transformations and tests.
- Airflow orchestration.

The infrastructure is configured for a single-node local environment. It is not intended to represent a production high-availability deployment.

## Future Improvements

Some possible extensions include:

- Adding automated integration tests for ingestion and loading.
- Improving monitoring and alerting.
- Expanding analytical models and banking KPIs.
- Deploying selected components to cloud infrastructure.
- Adding more robust retry and recovery handling.
