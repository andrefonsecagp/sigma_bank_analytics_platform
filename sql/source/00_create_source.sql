-- =====================================================================
-- Sistema de ORIGEM simulado: Core Banking System do Sigma Bank (Elemento 2)
--
-- Representa a base de dados operacional (transacional) de onde o
-- pipeline extrai os dados. Tem chaves primárias e estrangeiras como um
-- sistema real. Só as tabelas usadas pelo star schema Fact_Bank_Transaction
-- são carregadas aqui (customers, agencies, accounts, transactions).
--
-- O pipeline acede a esta base de dados apenas para LEITURA, com o
-- utilizador etl_reader (só tem SELECT). Quem escreve aqui é a "aplicação"
-- do banco, simulada por src/ingestion/source_db.py (carga inicial e
-- aplicação dos snapshots CDC).
--
-- Idempotente: pode correr várias vezes.
-- =====================================================================

CREATE TABLE IF NOT EXISTS agencies (
    agency_id          INTEGER       PRIMARY KEY,
    agency_name        TEXT          NOT NULL,
    district           TEXT          NOT NULL,
    region             TEXT          NOT NULL,
    opening_date       DATE          NOT NULL
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id        TEXT          PRIMARY KEY,
    name               TEXT          NOT NULL,
    birth_date         DATE          NOT NULL,
    district           TEXT          NOT NULL,
    risk_segment       TEXT          NOT NULL,
    registration_date  DATE          NOT NULL
);

CREATE TABLE IF NOT EXISTS accounts (
    account_id         TEXT          PRIMARY KEY,
    customer_id        TEXT          NOT NULL REFERENCES customers (customer_id),
    agency_id          INTEGER       NOT NULL REFERENCES agencies (agency_id),
    account_type       TEXT          NOT NULL,
    opening_date       DATE          NOT NULL
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id     TEXT          PRIMARY KEY,
    account_id         TEXT          NOT NULL REFERENCES accounts (account_id),
    transaction_type   TEXT          NOT NULL,
    amount             NUMERIC(12,2) NOT NULL,
    transaction_date   DATE          NOT NULL
);

-- Utilizador só de leitura usado pelo pipeline (enunciado, secção 4:
-- "origem acedida apenas para leitura"). Password de desenvolvimento.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'etl_reader') THEN
        CREATE ROLE etl_reader LOGIN PASSWORD 'etl_reader';
    END IF;
END $$;

GRANT USAGE  ON SCHEMA public TO etl_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO etl_reader;
