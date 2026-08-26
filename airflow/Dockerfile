# Estende a imagem oficial do Airflow. Ver docs/04-airflow.md, seção "Por que um
# venv isolado dentro da imagem", pro porquê de NÃO instalar dbt-core/google-cloud-bigquery
# direto no ambiente Python do próprio Airflow.
FROM apache/airflow:2.9.3-python3.11

COPY requirements.txt /tmp/requirements.txt

RUN python -m venv /home/airflow/pipeline-venv && \
    /home/airflow/pipeline-venv/bin/pip install --no-cache-dir --upgrade pip && \
    /home/airflow/pipeline-venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt
