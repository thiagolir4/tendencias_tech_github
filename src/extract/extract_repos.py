"""Coleta snapshots da GitHub Search API e salva como Bronze (JSON bruto).

Ver docs/01-extracao-bronze.md para o porquê de cada decisão aqui.

Rodar (a partir da raiz do projeto, com o venv ativado):
    python -m src.extract.extract_repos
"""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from src.extract.github_client import GitHubSearchClient

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BRONZE_DIR = PROJECT_ROOT / "data" / "bronze"

# Tópicos curados que queremos acompanhar semana a semana -- ver docs/01-extracao-bronze.md.
# Adicionar um tópico novo aqui é o único passo necessário pra rastrear mais coisa.
TRACKED_TOPICS = [
    "data-engineering",
    "dbt",
    "duckdb",
    "airflow",
    "llm",
    "agents",
    "mlops",
    "data-pipeline",
]

RESULTS_PER_TOPIC = 200  # 2 páginas de 100 -- top do tópico sem pesar no rate limit


def build_query(topic: str) -> str:
    return f"topic:{topic}"


def run() -> None:
    # Caminho explícito (não load_dotenv() sozinho): sem isso, a biblioteca sobe
    # diretórios a partir daqui até achar QUALQUER ".env" -- em máquina com vários
    # projetos, isso pode carregar o .env errado (de outro projeto) sem avisar.
    load_dotenv(PROJECT_ROOT / ".env")
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit(
            "GITHUB_TOKEN não encontrado. Copie .env.example para .env e preencha "
            "com o seu token (ver docs/01-extracao-bronze.md, seção Autenticação)."
        )

    client = GitHubSearchClient(token=token)
    collected_at = datetime.now(timezone.utc)
    # Pasta por data (facilita achar/particionar por dia na Fase 2), mas o nome do
    # arquivo carrega a hora também -- rodar duas vezes no mesmo dia gera dois
    # arquivos, nunca sobrescreve. Sem a hora aqui, um segundo teste no mesmo dia
    # apagaria silenciosamente o snapshot anterior (bug real que encontramos testando).
    snapshot_dir = BRONZE_DIR / collected_at.strftime("%Y-%m-%d")
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    run_suffix = collected_at.strftime("%H%M%S")

    for topic in TRACKED_TOPICS:
        query = build_query(topic)
        logger.info("Buscando repositórios para o tópico '%s'...", topic)
        items = client.search_repositories(query=query, max_results=RESULTS_PER_TOPIC)

        snapshot = {
            "collected_at": collected_at.isoformat(),
            "query": query,
            "topic": topic,
            "result_count": len(items),
            "items": items,
        }

        output_path = snapshot_dir / f"{topic}_{run_suffix}.json"
        output_path.write_text(
            json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        logger.info("Salvo %d repositórios em %s", len(items), output_path)


if __name__ == "__main__":
    run()
