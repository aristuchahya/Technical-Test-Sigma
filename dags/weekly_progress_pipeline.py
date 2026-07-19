"""
Airflow DAG: Weekly Progress ETL Pipeline.

Orchestrates the end-to-end weekly progress data pipeline:
  extract → validate → clean → calculate_variance
  → calculate_spi → calculate_cumulative → load → refresh_dashboard

Schedule: Every Monday at 06:00 UTC
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add project root to path for Airflow workers
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from airflow.operators.empty import EmptyOperator
from airflow.utils.trigger_rule import TriggerRule

from scripts.pipeline import ETLPipeline

default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "email": ["data-engineer@company.com"],
    "email_on_failure": True,
    "email_on_retry": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "start_date": datetime(2024, 1, 1),
}

dag = DAG(
    dag_id="weekly_progress_pipeline",
    default_args=default_args,
    description="Weekly Progress & S-Curve Monitoring ETL Pipeline",
    schedule="0 6 * * 1",  # Every Monday at 06:00
    catchup=False,
    max_active_runs=1,
    tags=["epc", "progress", "weekly"],
)

with dag:
    start = EmptyOperator(task_id="start")

    extract_progress = PythonOperator(
        task_id="extract_progress",
        python_callable=lambda: ETLPipeline().run(),
        execution_timeout=timedelta(minutes=15),
    )

    # Alternatively, run each step individually for better monitoring:
    extract_excel = BashOperator(
        task_id="extract_excel",
        bash_command="python scripts/extract/excel.py",
        execution_timeout=timedelta(minutes=10),
    )

    extract_sap = BashOperator(
        task_id="extract_sap",
        bash_command="python scripts/extract/sap.py",
        execution_timeout=timedelta(minutes=10),
    )

    extract_primavera = BashOperator(
        task_id="extract_primavera",
        bash_command="python scripts/extract/primavera.py",
        execution_timeout=timedelta(minutes=10),
    )

    validate_progress = BashOperator(
        task_id="validate_progress",
        bash_command="python scripts/transform/validation.py",
        execution_timeout=timedelta(minutes=5),
    )

    clean_progress = BashOperator(
        task_id="clean_progress",
        bash_command="python scripts/transform/cleaning.py",
        execution_timeout=timedelta(minutes=5),
    )

    calculate_variance = BashOperator(
        task_id="calculate_variance",
        bash_command="python scripts/transform/calculate_variance.py",
        execution_timeout=timedelta(minutes=10),
    )

    calculate_spi = BashOperator(
        task_id="calculate_spi",
        bash_command="python scripts/transform/calculate_spi.py",
        execution_timeout=timedelta(minutes=5),
    )

    calculate_cumulative = BashOperator(
        task_id="calculate_cumulative",
        bash_command="python scripts/transform/calculate_cumulative.py",
        execution_timeout=timedelta(minutes=10),
    )

    load_postgres = BashOperator(
        task_id="load_postgres",
        bash_command="python scripts/load/postgres.py",
        execution_timeout=timedelta(minutes=10),
    )

    refresh_dashboard = BashOperator(
        task_id="refresh_dashboard",
        bash_command="echo 'ETL complete — Grafana dashboard will auto-refresh from materialized views'",
    )

    # Error handling
    notify_error = BashOperator(
        task_id="notify_error",
        trigger_rule=TriggerRule.ONE_FAILED,
        bash_command="echo 'ETL failed! Check Airflow logs.'",
    )

    end = EmptyOperator(task_id="end", trigger_rule=TriggerRule.ALL_DONE)

    # DAG Structure
    start >> [extract_excel, extract_sap, extract_primavera] >> validate_progress
    validate_progress >> clean_progress >> calculate_variance
    calculate_variance >> calculate_spi >> calculate_cumulative
    calculate_cumulative >> load_postgres >> refresh_dashboard >> end

    # Error path
    [extract_excel, extract_sap, extract_primavera, validate_progress,
     clean_progress, calculate_variance, calculate_spi, calculate_cumulative,
     load_postgres] >> notify_error >> end
