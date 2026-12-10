-- =====================================================================
-- Registo das execuções do pipeline (Elemento 2)
--
-- Metadados técnicos, fora do star schema (schema etl). Cada execução
-- regista as linhas extraídas, o resultado das validações e o número de
-- linhas inseridas / atualizadas / apagadas em cada tabela do data
-- warehouse. Serve de evidência para a demonstração: uma segunda
-- execução sem alterações na origem tem 0 escritas no schema gold.
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS etl;

CREATE TABLE IF NOT EXISTS etl.run_log (
    run_id          TEXT        PRIMARY KEY,
    as_of_date      DATE        NOT NULL,
    started_at      TIMESTAMPTZ NOT NULL,
    finished_at     TIMESTAMPTZ,
    status          TEXT        NOT NULL,      -- running, success, failed
    staging_rows    JSONB,                     -- linhas por tabela de staging
    validation      JSONB,                     -- resultado de cada verificação
    dw_changes      JSONB,                     -- inseridas/atualizadas/apagadas por tabela gold
    error_message   TEXT
);

COMMENT ON TABLE etl.run_log IS 'Uma linha por execução do pipeline ETL.';
