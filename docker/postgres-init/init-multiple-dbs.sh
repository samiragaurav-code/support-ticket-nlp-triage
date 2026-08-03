#!/bin/bash
# Creates separate databases/users for MLflow and Airflow inside the single
# shared Postgres instance, so both services get an isolated schema without
# needing two separate database containers.
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE USER mlflow WITH PASSWORD 'mlflow';
    CREATE DATABASE mlflow OWNER mlflow;

    CREATE USER airflow WITH PASSWORD 'airflow';
    CREATE DATABASE airflow OWNER airflow;
EOSQL
