import sys
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

sys.path.insert(0, "/opt/airflow/project")

from src import pipeline  # noqa: E402

default_args = {
    "owner": "data-team",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="weather_aq_daily",
    start_date=datetime(2026, 11, 28),
    schedule="@daily",
    catchup=True,
    max_active_runs=1,
    default_args=default_args,
    tags=["portfolio", "weather", "air-quality"],
) as dag:

    extract_weather = PythonOperator(
        task_id="extract_weather",
        python_callable=pipeline.task_extract_weather,
        op_kwargs={"run_date": "{{ ds }}"},
    )
    extract_aq = PythonOperator(
        task_id="extract_air_quality",
        python_callable=pipeline.task_extract_air_quality,
        op_kwargs={"run_date": "{{ ds }}"},
    )
    transform = PythonOperator(
        task_id="transform",
        python_callable=pipeline.task_transform,
        op_kwargs={"run_date": "{{ ds }}", "run_id": "{{ run_id }}"},
    )
    load_staging = PythonOperator(
        task_id="load_staging",
        python_callable=pipeline.task_load_staging,
        op_kwargs={"run_date": "{{ ds }}"},
    )
    check_staging = PythonOperator(
        task_id="check_staging",
        python_callable=pipeline.task_check_staging,
        op_kwargs={"run_id": "{{ run_id }}"},
    )
    load_warehouse = PythonOperator(
        task_id="load_warehouse",
        python_callable=pipeline.task_load_warehouse,
    )
    quality = PythonOperator(
        task_id="run_quality_checks",
        python_callable=pipeline.task_quality,
        op_kwargs={"run_id": "{{ run_id }}"},
    )

    [extract_weather, extract_aq] >> transform >> load_staging >> check_staging >> load_warehouse >> quality