-- =====================================================================
-- Dim_Time (Elemento 2/3 — dimensão partilhada)
-- Uma linha por dia. Não vem da origem: é gerada pelo data warehouse.
-- Hierarquia: dia -> mês -> trimestre -> ano.
-- Surrogate key "inteligente" no formato AAAAMMDD (ex.: 20261210),
-- prática habitual em Kimball para a dimensão data.
--
-- O data warehouse é persistente: só é criada se ainda não existir.
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS gold;

CREATE TABLE IF NOT EXISTS gold.dim_time (
    date_sk        INTEGER   PRIMARY KEY,     -- AAAAMMDD
    full_date      DATE      NOT NULL UNIQUE, -- business key
    day            SMALLINT  NOT NULL,        -- 1..31
    day_of_week    SMALLINT  NOT NULL,        -- 1 = segunda .. 7 = domingo (ISO)
    day_name       TEXT      NOT NULL,        -- Segunda-feira, ...
    is_weekend     BOOLEAN   NOT NULL,
    month          SMALLINT  NOT NULL,        -- 1..12
    month_name     TEXT      NOT NULL,        -- Janeiro, ...
    year_month     TEXT      NOT NULL,        -- 2026-12
    quarter        SMALLINT  NOT NULL,        -- 1..4
    year           SMALLINT  NOT NULL
);

COMMENT ON TABLE  gold.dim_time           IS 'Dimensão data. Uma linha por dia, gerada (não vem da origem).';
COMMENT ON COLUMN gold.dim_time.date_sk   IS 'Surrogate key no formato AAAAMMDD.';
COMMENT ON COLUMN gold.dim_time.full_date IS 'Data do calendário (business key).';
