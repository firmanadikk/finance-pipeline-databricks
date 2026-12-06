{#
  Override default dbt: pakai nama schema custom (silver/gold) APA ADANYA,
  tanpa menambahkan prefix target schema. Supaya model mendarat tepat di
  finance.silver dan finance.gold.
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
