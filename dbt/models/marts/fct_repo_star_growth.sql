{{
  config(
    materialized='table',
    partition_by={'field': 'snapshot_date', 'data_type': 'date'}
  )
}}

{#
  Crescimento de estrelas entre snapshots consecutivos, por repositório.

  Nota de design (mudou durante a Fase 3): esse model nasceu como incremental
  (materialized='incremental', estratégia merge) -- só processar o delta novo a
  cada run, o caso de uso clássico de dbt incremental. Na prática, o BigQuery
  Sandbox (sem billing habilitado) bloqueia QUALQUER estratégia que dependa de
  DML (merge e insert_overwrite -- testei as duas, as duas falharam com "DML
  queries are not allowed in the free tier"). A escolha foi manter o projeto
  sem cartão de crédito e voltar pra materialized='table': recalcula o LAG()
  sobre o histórico inteiro a cada `dbt run` (CREATE OR REPLACE TABLE é DDL,
  permitido no Sandbox). Com o volume desse projeto (~1.600 linhas novas por
  semana), reprocessar tudo do zero é perfeitamente viável -- não é a escolha
  "mais impressionante" tecnicamente, mas é a escolha certa pro trade-off real
  (custo de infra vs. complexidade). Ver docs/03-dbt.md, Conceito 7.
#}

with snapshots as (

    select
        repo_snapshot_key,
        repo_id,
        full_name,
        primary_language,
        tracked_topics,
        stargazers_count,
        snapshot_date
    from {{ ref('fct_repo_snapshot') }}

),

with_growth as (

    select
        *,
        lag(stargazers_count) over (
            partition by repo_id order by snapshot_date
        ) as previous_stargazers_count,
        lag(snapshot_date) over (
            partition by repo_id order by snapshot_date
        ) as previous_snapshot_date
    from snapshots

)

select
    repo_snapshot_key,
    repo_id,
    full_name,
    primary_language,
    tracked_topics,
    snapshot_date,
    stargazers_count,
    previous_snapshot_date,
    previous_stargazers_count,
    stargazers_count - previous_stargazers_count as star_growth_absolute,
    safe_divide(
        stargazers_count - previous_stargazers_count, previous_stargazers_count
    ) as star_growth_pct,
    case
        when previous_stargazers_count is null then null
        when safe_divide(stargazers_count - previous_stargazers_count, previous_stargazers_count) > 0.02
            then 'subindo'
        when safe_divide(stargazers_count - previous_stargazers_count, previous_stargazers_count) < -0.005
            then 'descendo'
        else 'estavel'
    end as trend_direction
from with_growth
