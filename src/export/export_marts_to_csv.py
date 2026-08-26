"""Exporta os marts do dbt (fct_repo_snapshot + fct_repo_star_growth) pra um CSV
único, achatado por tracked_topic -- pronto pra conectar no Tableau Public.

Ver docs/05-dashboard-tableau.md pro porquê do CSV (em vez de conexão direta) e
pro passo a passo de montagem do dashboard.

Rodar (a partir da raiz do projeto, com o venv ativado):
    python -m src.export.export_marts_to_csv
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from google.cloud import bigquery

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
EXPORTS_DIR = PROJECT_ROOT / "data" / "exports"

# UNNEST(tracked_topics) achata pra uma linha por (repo, dia, tópico) -- dá pro
# Tableau filtrar/agrupar por tópico sem lidar com coluna do tipo array num CSV.
QUERY_TEMPLATE = """
select
    s.repo_id,
    s.full_name,
    s.html_url,
    s.primary_language,
    tracked_topic,
    s.snapshot_date,
    s.stargazers_count,
    s.forks_count,
    g.star_growth_absolute,
    g.star_growth_pct,
    g.trend_direction
from `{project}.marts.fct_repo_snapshot` as s
left join `{project}.marts.fct_repo_star_growth` as g
    using (repo_snapshot_key)
cross join unnest(s.tracked_topics) as tracked_topic
order by s.snapshot_date desc, s.stargazers_count desc
"""


def run() -> None:
    load_dotenv(PROJECT_ROOT / ".env")

    project_id = os.environ.get("BIGQUERY_PROJECT_ID")
    if not project_id:
        raise SystemExit(
            "BIGQUERY_PROJECT_ID não encontrado no .env. Ver docs/02-staging-bigquery.md."
        )
    if not os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
        raise SystemExit(
            "GOOGLE_APPLICATION_CREDENTIALS não encontrado no .env. "
            "Ver docs/02-staging-bigquery.md."
        )

    client = bigquery.Client(project=project_id)
    query = QUERY_TEMPLATE.format(project=project_id)
    dataframe = client.query(query).to_dataframe()

    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    # Nome fixo (não tem timestamp, ao contrário do Bronze): o Tableau conecta
    # nesse caminho específico -- sobrescrever é o que permite "atualizar e
    # republicar" sem precisar reconfigurar a fonte de dados toda vez.
    output_path = EXPORTS_DIR / "repo_trends.csv"
    dataframe.to_csv(output_path, index=False)

    logger.info("Exportadas %d linhas pra %s", len(dataframe), output_path)


if __name__ == "__main__":
    run()
