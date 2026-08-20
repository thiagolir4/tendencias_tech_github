{{
  config(
    materialized='incremental',
    unique_key='repo_snapshot_key',
    incremental_strategy='merge',
    partition_by={'field': 'snapshot_date', 'data_type': 'date'},
    on_schema_change='sync_all_columns'
  )
}}

{#
  Crescimento de estrelas entre snapshots consecutivos, por repositório. Ver
  docs/03-dbt.md, seção "fct_repo_star_growth: o model incremental", pro porquê de
  cada peça da config acima e da lógica de LAG abaixo.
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

    {% if is_incremental() %}
    -- inclui também o snapshot_date mais recente já processado (não só os novos):
    -- o lag() abaixo precisa dele como "linha anterior" pra calcular o crescimento
    -- das linhas realmente novas. Sem isso, a primeira leva de cada run incremental
    -- ficaria sempre com crescimento nulo.
    where snapshot_date >= (
        select coalesce(max(snapshot_date), date('1900-01-01')) from {{ this }}
    )
    {% endif %}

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

{% if is_incremental() %}
where snapshot_date > (select max(snapshot_date) from {{ this }})
{% endif %}
