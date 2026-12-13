"""Configuração partilhada do pipeline (Elemento 2).

Tudo o que muda entre ambientes vem de variáveis de ambiente (ver
.env.example). Os valores por omissão servem para desenvolvimento local.
"""
from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

SQL_DIR = ROOT / "sql"

# Base de dados de ORIGEM (Core Banking System simulado).
# O pipeline lê com um utilizador só de leitura.
SOURCE_DB_URL = os.getenv(
    "SOURCE_DB_URL",
    "postgresql+psycopg2://etl_reader:etl_reader@localhost:5432/sigma_source",
)
# Utilizador com escrita na origem: só para a "aplicação" do banco
# (carga inicial e cenários CDC), nunca usado pelo pipeline.
SOURCE_ADMIN_URL = os.getenv(
    "SOURCE_ADMIN_URL",
    "postgresql+psycopg2://sigma:sigma@localhost:5432/sigma_source",
)
# Base de dados do DATA WAREHOUSE (schemas stg, gold e etl).
DW_DB_URL = os.getenv(
    "DW_DB_URL",
    "postgresql+psycopg2://sigma:sigma@localhost:5432/sigma_dw",
)

# Pasta com os CSV gerados pelo Elemento 1 (carga inicial da origem).
SOURCE_CSV_DIR = Path(os.getenv("SOURCE_CSV_DIR", ROOT / "data" / "source"))
SNAPSHOT_DIR = Path(os.getenv("SNAPSHOT_DIR", ROOT / "data" / "snapshots"))

# ---------------------------------------------------------------------
# Contrato origem -> staging.
# Ordem = ordem das chaves estrangeiras (pais antes dos filhos).
# As colunas são extraídas por nome e explicitamente (nunca SELECT *),
# para que uma coluna nova na origem não altere a staging sem aviso.
# ---------------------------------------------------------------------
TABLES: dict[str, dict] = {
    "agencies": {
        "pk": "agency_id",
        "columns": ["agency_id", "agency_name", "district", "region", "opening_date"],
    },
    "customers": {
        "pk": "customer_id",
        "columns": ["customer_id", "name", "birth_date", "district",
                    "risk_segment", "registration_date"],
    },
    "accounts": {
        "pk": "account_id",
        "columns": ["account_id", "customer_id", "agency_id", "account_type", "opening_date"],
    },
    "transactions": {
        "pk": "transaction_id",
        "columns": ["transaction_id", "account_id", "transaction_type", "amount",
                    "transaction_date"],
    },
}

# ---------------------------------------------------------------------
# Ficheiros SQL do data warehouse, pela ordem de execução.
# Os ficheiros 01-06 são do star schema (feature/star-schema). Se ainda
# não existirem neste branch, o pipeline avisa e carrega só as dimensões.
# ---------------------------------------------------------------------
DDL_FILES = [
    "staging/00_create_stg.sql",
    "etl/00_create_etl_log.sql",
    "gold/10_dim_time.sql",
    "gold/11_dim_agency.sql",
    "gold/12_dim_customer.sql",
    "gold/01_dim_account.sql",               # star schema
    "gold/02_dim_transaction_type.sql",      # star schema
    "gold/03_fact_bank_transaction.sql",     # star schema (depende das dimensões acima)
]

DW_LOAD_FILES = [
    "gold/20_load_dim_time.sql",
    "gold/21_load_dim_agency.sql",
    "gold/22_merge_dim_customer.sql",
    "gold/04_load_dim_account.sql",          # star schema
    "gold/05_load_dim_transaction_type.sql", # star schema
    "gold/06_merge_fact_bank_transaction.sql",  # star schema (sempre em último)
]
