{#
  Teste singular (não genérico): dbt considera o teste "passou" quando esta query
  não retorna nenhuma linha. "Estrelas negativas" nunca deveria existir vindo da API
  do GitHub -- é uma garantia barata de sanidade, não uma regra de negócio complexa.
#}

select *
from {{ ref('stg_repos') }}
where stargazers_count < 0
