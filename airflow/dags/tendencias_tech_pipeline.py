"""DAG que orquestra o pipeline semanalmente: extrai da GitHub API, carrega no
BigQuery, roda os models do dbt e os testes. Ver docs/04-airflow.md.
"""
from __future__ import annotations

from datetime import datetime

from airflow.models.dag import DAG
from airflow.operators.bash import BashOperator

PROJECT_DIR = "/opt/airflow/project"
PIPELINE_PYTHON = "/home/airflow/pipeline-venv/bin/python"
PIPELINE_DBT = "/home/airflow/pipeline-venv/bin/dbt"

with DAG(
    dag_id="tendencias_tech_pipeline",
    description="Extração GitHub Search API -> BigQuery -> dbt run -> dbt test",
    start_date=datetime(2026, 8, 1),
    schedule="@weekly",
    catchup=False,
    tags=["portfolio", "github-api", "bigquery", "dbt"],
) as dag:

    extract_repos = BashOperator(
        task_id="extract_repos",
        bash_command=f"cd {PROJECT_DIR} && {PIPELINE_PYTHON} -m src.extract.extract_repos",
    )

    load_to_bigquery = BashOperator(
        task_id="load_to_bigquery",
        bash_command=f"cd {PROJECT_DIR} && {PIPELINE_PYTHON} -m src.load.load_bronze_to_staging",
    )

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=f"cd {PROJECT_DIR}/dbt && {PIPELINE_DBT} run --profiles-dir .",
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=f"cd {PROJECT_DIR}/dbt && {PIPELINE_DBT} test --profiles-dir .",
    )

    extract_repos >> load_to_bigquery >> dbt_run >> dbt_test
