{#
  Fato: uma linha por (repositório, dia de snapshot). Base pra rankings e pro
  dashboard da Fase 5 -- métricas de popularidade lado a lado com as dimensões.
#}

select
    repo_snapshot_key,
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
    snapshot_date
from {{ ref('stg_repos') }}
