"""Wrapper fino sobre o cliente oficial do BigQuery: cria dataset/tabela se não
existirem, e carrega linhas via load job. Ver docs/02-staging-bigquery.md.
"""
from __future__ import annotations

import logging
from typing import Any

from google.api_core.exceptions import NotFound
from google.cloud import bigquery

logger = logging.getLogger(__name__)

# Schema da tabela "raw" -- landing zone quase sem transformação. Ver
# docs/02-staging-bigquery.md, seção "Camadas", pro porquê de não limpar/deduplicar
# aqui (isso é trabalho do dbt, na Fase 3).
STAGING_TABLE_SCHEMA = [
    bigquery.SchemaField("repo_id", "INTEGER", mode="REQUIRED"),
    bigquery.SchemaField("full_name", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("html_url", "STRING"),
    bigquery.SchemaField("description", "STRING"),
    bigquery.SchemaField("primary_language", "STRING"),
    bigquery.SchemaField("topics", "STRING", mode="REPEATED"),
    bigquery.SchemaField("stargazers_count", "INTEGER"),
    bigquery.SchemaField("forks_count", "INTEGER"),
    bigquery.SchemaField("open_issues_count", "INTEGER"),
    bigquery.SchemaField("repo_created_at", "TIMESTAMP"),
    bigquery.SchemaField("repo_pushed_at", "TIMESTAMP"),
    bigquery.SchemaField("tracked_topic", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("collected_at", "TIMESTAMP", mode="REQUIRED"),
    bigquery.SchemaField("snapshot_date", "DATE", mode="REQUIRED"),
]


class BigQueryStagingLoader:
    def __init__(self, project_id: str, dataset: str, location: str = "US") -> None:
        self._client = bigquery.Client(project=project_id)
        self._dataset_ref = bigquery.DatasetReference(project_id, dataset)
        self._location = location

    def ensure_dataset(self) -> None:
        try:
            self._client.get_dataset(self._dataset_ref)
        except NotFound:
            dataset = bigquery.Dataset(self._dataset_ref)
            dataset.location = self._location
            self._client.create_dataset(dataset)
            logger.info("Dataset '%s' criado.", self._dataset_ref.dataset_id)

    def ensure_table(self, table_name: str) -> bigquery.TableReference:
        table_ref = self._dataset_ref.table(table_name)
        try:
            self._client.get_table(table_ref)
        except NotFound:
            table = bigquery.Table(table_ref, schema=STAGING_TABLE_SCHEMA)
            table.time_partitioning = bigquery.TimePartitioning(
                type_=bigquery.TimePartitioningType.DAY, field="snapshot_date"
            )
            self._client.create_table(table)
            logger.info(
                "Tabela '%s' criada, particionada por snapshot_date.", table_name
            )
        return table_ref

    def load_rows(self, table_name: str, rows: list[dict[str, Any]]) -> None:
        if not rows:
            logger.info("Nenhuma linha pra carregar.")
            return

        self.ensure_dataset()
        table_ref = self.ensure_table(table_name)

        job_config = bigquery.LoadJobConfig(
            schema=STAGING_TABLE_SCHEMA,
            write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
        )
        job = self._client.load_table_from_json(rows, table_ref, job_config=job_config)
        job.result()  # bloqueia até o job terminar; levanta exceção se falhar

        logger.info("Carregadas %d linhas em %s.", len(rows), table_name)
