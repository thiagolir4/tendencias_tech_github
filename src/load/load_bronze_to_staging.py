"""Carrega o snapshot mais recente da camada Bronze (local) pro dataset "raw" no
BigQuery.

Ver docs/02-staging-bigquery.md para o porquê de cada decisão aqui.

Rodar (a partir da raiz do projeto, com o venv ativado):
    python -m src.load.load_bronze_to_staging
"""
from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from src.load.bigquery_client import BigQueryStagingLoader

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BRONZE_DIR = PROJECT_ROOT / "data" / "bronze"

TABLE_NAME = "github_repo_snapshots"

SNAPSHOT_FILE_PATTERN = re.compile(r"^(?P<topic>[\w-]+)_(?P<run_suffix>\d{6})\.json$")


def find_latest_run_files() -> list[Path]:
    date_dirs = sorted((d for d in BRONZE_DIR.iterdir() if d.is_dir()), reverse=True)
    if not date_dirs:
        raise SystemExit(
            "Nenhum snapshot em data/bronze/ -- rode a Fase 1 (extract_repos) primeiro."
        )
    latest_date_dir = date_dirs[0]

    run_suffix_by_file: dict[Path, str] = {}
    for file_path in latest_date_dir.iterdir():
        match = SNAPSHOT_FILE_PATTERN.match(file_path.name)
        if match:
            run_suffix_by_file[file_path] = match.group("run_suffix")

    if not run_suffix_by_file:
        raise SystemExit(f"Nenhum arquivo de snapshot reconhecido em {latest_date_dir}.")

    latest_run_suffix = max(run_suffix_by_file.values())
    return [
        file_path
        for file_path, run_suffix in run_suffix_by_file.items()
        if run_suffix == latest_run_suffix
    ]


def repo_item_to_row(
    item: dict[str, Any], tracked_topic: str, collected_at: str
) -> dict[str, Any]:
    collected_dt = datetime.fromisoformat(collected_at)
    return {
        "repo_id": item["id"],
        "full_name": item["full_name"],
        "html_url": item.get("html_url"),
        "description": item.get("description"),
        "primary_language": item.get("language"),
        "topics": item.get("topics", []),
        "stargazers_count": item.get("stargazers_count", 0),
        "forks_count": item.get("forks_count", 0),
        "open_issues_count": item.get("open_issues_count", 0),
        "repo_created_at": item.get("created_at"),
        "repo_pushed_at": item.get("pushed_at"),
        "tracked_topic": tracked_topic,
        "collected_at": collected_at,
        "snapshot_date": collected_dt.date().isoformat(),
    }


def run() -> None:
    load_dotenv(PROJECT_ROOT / ".env")

    project_id = os.environ.get("BIGQUERY_PROJECT_ID")
    dataset = os.environ.get("BIGQUERY_DATASET", "raw")
    location = os.environ.get("BIGQUERY_LOCATION", "US")

    if not project_id:
        raise SystemExit(
            "BIGQUERY_PROJECT_ID não encontrado no .env. Ver docs/02-staging-bigquery.md."
        )
    if not os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
        raise SystemExit(
            "GOOGLE_APPLICATION_CREDENTIALS não encontrado no .env -- aponte pro "
            "caminho da chave JSON da service account. Ver docs/02-staging-bigquery.md."
        )

    files = find_latest_run_files()
    logger.info(
        "Carregando %d arquivo(s) do run mais recente: %s",
        len(files),
        [f.name for f in files],
    )

    rows: list[dict[str, Any]] = []
    for file_path in files:
        snapshot = json.loads(file_path.read_text(encoding="utf-8"))
        tracked_topic = snapshot["topic"]
        collected_at = snapshot["collected_at"]
        for item in snapshot["items"]:
            rows.append(repo_item_to_row(item, tracked_topic, collected_at))

    loader = BigQueryStagingLoader(project_id=project_id, dataset=dataset, location=location)
    loader.load_rows(TABLE_NAME, rows)


if __name__ == "__main__":
    run()
