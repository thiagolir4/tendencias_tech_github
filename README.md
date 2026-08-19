# Pipeline de Analytics Engineering — Tendências em Tecnologia

Pipeline que acompanha, ao longo do tempo, quais tópicos e linguagens estão ganhando tração no
GitHub (`data-engineering`, `dbt`, `duckdb`, `airflow`, `llm`, `agents`, `mlops`, `data-pipeline`),
usando a GitHub Search API como fonte. Projeto de portfólio construído em fases públicas —
cada commit reflete uma fase concluída, não um resultado final entregue de uma vez.

## Status atual: Fase 2 de 6

- [x] **Fase 1** — Extração da GitHub Search API + snapshots brutos (camada Bronze)
- [x] **Fase 2** — Staging no BigQuery
- [ ] Fase 3 — Transformação com dbt (models, testes, docs)
- [ ] Fase 4 — Orquestração com Airflow
- [ ] Fase 5 — Dashboard no Tableau Public
- [ ] Fase 6 — CI/CD com GitHub Actions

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

## Rodando o que já existe (Fase 1)

Requer Python 3.11+ e um [Personal Access Token do GitHub](https://github.com/settings/tokens)
(sem nenhum escopo marcado — busca de repositórios públicos não exige permissão).

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt

copy .env.example .env        # depois edite o .env com o seu GITHUB_TOKEN

python -m src.extract.extract_repos
```

Isso gera snapshots JSON em `data/bronze/{data}/{topico}_{hora}.json` — um por tópico rastreado
(ver `TRACKED_TOPICS` em `src/extract/extract_repos.py`).

## Stack

| Camada | Ferramenta |
|---|---|
| Extração | Python (`requests`) |
| Warehouse | BigQuery |
| Transformação | dbt-core |
| Orquestração | Apache Airflow (Docker) |
| Visualização | Tableau Public |
| CI | GitHub Actions |
