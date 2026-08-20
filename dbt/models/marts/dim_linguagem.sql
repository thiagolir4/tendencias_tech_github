{#
  Dimensão de linguagens observadas -- baixo volume (algumas dezenas de linhas),
  por isso materializada como tabela recalculada por completo a cada run, sem
  necessidade de lógica incremental.
#}

select
    primary_language as language_name,
    count(distinct repo_id) as repo_count,
    min(snapshot_date) as first_seen_date,
    max(snapshot_date) as last_seen_date
from {{ ref('stg_repos') }}
where primary_language is not null
group by primary_language
