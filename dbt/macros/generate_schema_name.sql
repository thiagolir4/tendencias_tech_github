{#
  Por padrão, o dbt concatena o dataset do profiles.yml com o +schema do model
  (ex.: "dbt_thiago_staging"). Sobrescrevemos aqui pra usar o nome do schema puro
  ("staging", "marts") -- fica mais legível no console do BigQuery e é o padrão
  recomendado pela própria doc do dbt quando você já separa camadas por dataset
  de propósito. Ver docs/03-dbt.md, seção "Datasets no BigQuery".
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
