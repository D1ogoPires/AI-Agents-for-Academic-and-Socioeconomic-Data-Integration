from airflow import DAG
from airflow.providers.standard.operators.bash import BashOperator
from datetime import datetime, timedelta
import os

PROJECT_PATH = "/home/diogopires/Projeto"

default_args = {
    'owner': 'diogopires',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    'pipeline_projeto',
    default_args=default_args,
    description='Orquestração dos scripts de ETL para o Agente de IA',
    schedule='@monthly',
    catchup=False,
    tags=['IA', 'ETL', 'EnsinoSuperior'],
) as dag:
    run_python = f"cd {PROJECT_PATH} && python3"

    t1 = BashOperator(
        task_id='extrair_dados_academicos',
        bash_command=f"{run_python} dados/dados_academicos.py",
    )

    t2 = BashOperator(
        task_id='extrair_dados_socioeconomicos',
        bash_command=f"{run_python} dados/dados_socioeconomicos.py",
    )

    t3 = BashOperator(
        task_id='extrair_dados_contexto_laboral',
        bash_command=f"{run_python} dados/contexto_laboral.py",
    )

    t4 = BashOperator(
        task_id='atualizar_mapeamento_geografico',
        bash_command=f"{run_python} dados/mapeamento_geografico.py",
    )

    t1 >> t2 >> t3 >> t4