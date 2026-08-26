# Pipeline de Analytics Engineering — Tendências em Tecnologia

![dbt test](https://github.com/thiagolir4/tendencias_tech_github/actions/workflows/dbt_test.yml/badge.svg)

Pipeline que acompanha, ao longo do tempo, quais tópicos e linguagens estão ganhando tração no
GitHub (`data-engineering`, `dbt`, `duckdb`, `airflow`, `llm`, `agents`, `mlops`, `data-pipeline`),
usando a GitHub Search API como fonte. Projeto de portfólio construído em fases públicas —
cada commit reflete uma fase concluída, não um resultado final entregue de uma vez.

## Status atual

- [x] **Fase 1** — Extração da GitHub Search API + snapshots brutos (camada Bronze)
- [x] **Fase 2** — Staging no BigQuery
- [x] **Fase 3** — Transformação com dbt (models, testes, docs)
- [ ] Fase 4 — Orquestração com Airflow (código e config prontos; validação com Docker local pendente)
- [ ] Fase 5 — Dashboard no Tableau Public (dados exportados; montagem/publicação pendente)
- [x] **Fase 6** — CI/CD com GitHub Actions

## Arquitetura (alvo final)

```mermaid
flowchart LR
    A[GitHub Search API] -->|Python: requests + paginação| B[Bronze<br/>JSON bruto local]
    B -->|Python: load| C[BigQuery<br/>staging]
    C -->|dbt run| D[BigQuery<br/>marts: fato/dim]
    D -->|dbt test| D
    D --> E[Tableau Public<br/>dashboard]
    F[Airflow<br/>Docker local] -.orquestra.-> A
    F -.orquestra.-> C
    F -.orquestra.-> D
    G[GitHub Actions] -.dbt test no push.-> D
```

## Rodando o pipeline

Requer Python 3.11+, um [Personal Access Token do GitHub](https://github.com/settings/tokens)
(sem nenhum escopo marcado) e um projeto GCP com BigQuery (tier gratuito/sandbox, sem cartão).

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt

copy .env.example .env        # preencha GITHUB_TOKEN e as variáveis de BigQuery

python -m src.extract.extract_repos          # GitHub API -> data/bronze/
python -m src.load.load_bronze_to_staging    # data/bronze/ -> BigQuery raw

cd dbt
copy profiles.yml.example profiles.yml       # ajuste com seu projeto/chave
dbt run --profiles-dir .                     # raw -> staging + marts
dbt test --profiles-dir .

cd ..
python -m src.export.export_marts_to_csv     # marts -> data/exports/, pronto pro Tableau Public
```

Orquestração via Airflow (Docker) em `airflow/`, workflow de CI em
`.github/workflows/dbt_test.yml`.

## Stack

| Camada | Ferramenta |
|---|---|
| Extração | Python (`requests`) |
| Warehouse | BigQuery |
| Transformação | dbt-core |
| Orquestração | Apache Airflow (Docker) |
| Visualização | Tableau Public |
| CI | GitHub Actions |
