from datetime import datetime

from airflow import DAG
from airflow.providers.standard.operators.bash import BashOperator


PROJECT_DIR = "/opt/airflow/project"
DBT_PROJECT_DIR = f"{PROJECT_DIR}/dbt/banking_dbt"
DBT_PROFILES_DIR = f"{PROJECT_DIR}/dbt/config"


with DAG(
    dag_id="banking_batch_pipeline",
    description="Load MinIO files into Snowflake, run dbt models, and test them",
    start_date=datetime(2026, 1, 1),
    schedule="*/10 * * * *",
    catchup=False,
    tags=["banking", "batch", "dbt"],
) as dag:

    load_minio_to_snowflake = BashOperator(
        task_id="load_minio_to_snowflake",
        bash_command=(
            f"cd {PROJECT_DIR} && "
            f"export PYTHONPATH={PROJECT_DIR} && "
            "python -m src.ingestion.snowflake_loader"
        ),
    )

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=(
            f"dbt run "
            f"--project-dir {DBT_PROJECT_DIR} "
            f"--profiles-dir {DBT_PROFILES_DIR}"
        ),
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=(
            f"dbt test "
            f"--project-dir {DBT_PROJECT_DIR} "
            f"--profiles-dir {DBT_PROFILES_DIR}"
        ),
    )

    load_minio_to_snowflake >> dbt_run >> dbt_test