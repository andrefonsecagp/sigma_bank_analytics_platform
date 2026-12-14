-- =====================================================================
-- STAGING (Elemento 2)
--
-- Cópia da origem dentro da base de dados do data warehouse, SEM
-- transformações de negócio, substituída em cada execução (enunciado,
-- secção 4). Regras:
--   * mesmas colunas, nomes e tipos da origem (cópia 1:1);
--   * duas colunas técnicas de linhagem: _batch_id e _extracted_at;
--   * sem chaves estrangeiras nem regras de negócio: a integridade é
--     verificada por src/transformations/validate_staging.py;
--   * em cada execução: TRUNCATE + carga completa, numa só transação.
--
-- As tabelas são lidas pelo merge do data warehouse (schema gold):
--   stg.stg_customers    -> gold.dim_customer (SCD Tipo 2)
--   stg.stg_agencies     -> gold.dim_agency
--   stg.stg_accounts     -> gold.dim_account e ligação movimento -> cliente/agência
--   stg.stg_transactions -> gold.dim_transaction_type, gold.fact_bank_transaction
--
-- Idempotente: pode correr várias vezes.
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS stg;

CREATE TABLE IF NOT EXISTS stg.stg_agencies (
    agency_id          INTEGER,
    agency_name        TEXT,
    district           TEXT,
    region             TEXT,
    opening_date       DATE,
    _batch_id          TEXT        NOT NULL,
    _extracted_at      TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS stg.stg_customers (
    customer_id        TEXT,
    name               TEXT,
    birth_date         DATE,
    district           TEXT,
    risk_segment       TEXT,
    registration_date  DATE,
    _batch_id          TEXT        NOT NULL,
    _extracted_at      TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS stg.stg_accounts (
    account_id         TEXT,
    customer_id        TEXT,
    agency_id          INTEGER,
    account_type       TEXT,
    opening_date       DATE,
    _batch_id          TEXT        NOT NULL,
    _extracted_at      TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS stg.stg_transactions (
    transaction_id     TEXT,
    account_id         TEXT,
    transaction_type   TEXT,
    amount             NUMERIC(12,2),
    transaction_date   DATE,
    _batch_id          TEXT        NOT NULL,
    _extracted_at      TIMESTAMPTZ NOT NULL
);

COMMENT ON SCHEMA stg IS 'Staging: cópia 1:1 da origem, substituída em cada execução do pipeline.';
COMMENT ON COLUMN stg.stg_transactions._batch_id     IS 'Identificador da execução do pipeline que carregou a linha.';
COMMENT ON COLUMN stg.stg_transactions._extracted_at IS 'Momento da extração da origem.';
