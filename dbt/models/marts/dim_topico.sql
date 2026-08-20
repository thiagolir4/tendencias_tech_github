{#
  Dimensão de tópicos rastreados -- desaninha (UNNEST) o array tracked_topics de
  stg_repos, já que um repositório pode pertencer a mais de um tópico curado.
#}

select
    tracked_topic,
    count(distinct repo_id) as repo_count,
    min(snapshot_date) as first_seen_date,
    max(snapshot_date) as last_seen_date
from {{ ref('stg_repos') }},
unnest(tracked_topics) as tracked_topic
group by tracked_topic
