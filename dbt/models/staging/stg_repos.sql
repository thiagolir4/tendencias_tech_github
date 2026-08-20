{#
  Uma linha por (repositório, dia de snapshot). Ver docs/03-dbt.md, seção
  "stg_repos: os dois passos de dedup", pro raciocínio completo.
#}

with source as (

    select *
    from {{ source('raw', 'github_repo_snapshots') }}

),

latest_run_per_day as (

    -- se por acaso rodamos extração+carga mais de uma vez no mesmo dia (comum durante
    -- testes), fica só com as linhas do run mais recente daquele dia -- não misturamos
    -- dois runs diferentes num "snapshot do dia" só.
    select
        repo_id,
        snapshot_date,
        max(collected_at) as latest_collected_at
    from source
    group by repo_id, snapshot_date

),

deduped as (

    select source.*
    from source
    inner join latest_run_per_day
        on source.repo_id = latest_run_per_day.repo_id
        and source.snapshot_date = latest_run_per_day.snapshot_date
        and source.collected_at = latest_run_per_day.latest_collected_at

),

repos_per_day as (

    -- um repositório pode ter aparecido em mais de uma busca por tópico (ex.: tem os
    -- tópicos "dbt" e "data-engineering" ao mesmo tempo) -- consolida numa linha só,
    -- guardando quais buscas o encontraram em tracked_topics. any_value() é seguro
    -- aqui porque, depois do dedup acima, todas as linhas do grupo vêm do mesmo run
    -- (mesmo collected_at) -- os campos escalares já são idênticos entre elas.
    select
        repo_id,
        full_name,
        any_value(html_url) as html_url,
        any_value(description) as description,
        any_value(primary_language) as primary_language,
        any_value(topics) as github_topics,
        any_value(stargazers_count) as stargazers_count,
        any_value(forks_count) as forks_count,
        any_value(open_issues_count) as open_issues_count,
        any_value(repo_created_at) as repo_created_at,
        any_value(repo_pushed_at) as repo_pushed_at,
        any_value(collected_at) as collected_at,
        snapshot_date,
        array_agg(distinct tracked_topic) as tracked_topics
    from deduped
    group by repo_id, full_name, snapshot_date

)

select
    -- chave substituta manual (sem depender do pacote dbt_utils): identifica uma
    -- linha de forma única pra podermos testar unicidade com o teste `unique` nativo.
    to_hex(md5(concat(cast(repo_id as string), '|', cast(snapshot_date as string))))
        as repo_snapshot_key,
    repo_id,
    full_name,
    html_url,
    description,
    primary_language,
    github_topics,
    tracked_topics,
    stargazers_count,
    forks_count,
    open_issues_count,
    repo_created_at,
    repo_pushed_at,
    collected_at,
    snapshot_date
from repos_per_day
