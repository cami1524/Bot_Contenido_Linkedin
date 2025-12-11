"""DAG para generar posts de LinkedIn automáticamente."""
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

# Importar funciones del bot
import sys
sys.path.insert(0, '/opt/airflow')

from bot.runner import run_once
from bot.metrics import run_metrics
from bot.analyzer import run_analysis


default_args = {
    'owner': 'camila',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

# DAG para generar posts (10:00 AM todos los días)
with DAG(
    'linkedin_bot_generar_post',
    default_args=default_args,
    description='Genera un post de LinkedIn diario',
    schedule_interval='0 10 * * *',  # 10:00 AM
    catchup=False,
) as dag_generar:

    tarea_generar = PythonOperator(
        task_id='generar_post',
        python_callable=run_once,
    )

# DAG para recolectar métricas (11:00 AM los lunes)
with DAG(
    'linkedin_bot_metricas',
    default_args=default_args,
    description='Recolecta métricas de LinkedIn',
    schedule_interval='0 11 * * 1',  # 11:00 AM cada lunes
    catchup=False,
) as dag_metricas:

    tarea_metricas = PythonOperator(
        task_id='recolectar_metricas',
        python_callable=run_metrics,
    )

    tarea_analisis = PythonOperator(
        task_id='analizar_metricas',
        python_callable=run_analysis,
    )

    tarea_metricas >> tarea_analisis  # Primero métricas, luego análisis