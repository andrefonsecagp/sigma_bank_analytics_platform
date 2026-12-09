-- =====================================================================
-- Dim_Account (Elemento 4)
-- Uma linha por conta. Atributos SCD Tipo 1: uma alteração na origem
-- substitui o valor, sem guardar histórico.
-- Origem: staging de accounts (Elemento 2).
--
-- O data warehouse é persistente: a tabela só é criada se ainda não
-- existir, nunca é apagada e recriada.
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS gold;

CREATE TABLE IF NOT EXISTS gold.dim_account (
    account_sk     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,  -- surrogate key
    account_id     TEXT    NOT NULL UNIQUE,                           -- business key (A000001)
    account_type   TEXT    NOT NULL,                                  -- Corrente, Poupança
    opening_date   DATE    NOT NULL
);

COMMENT ON TABLE  gold.dim_account              IS 'Dimensão conta (SCD Tipo 1). Uma linha por conta.';
COMMENT ON COLUMN gold.dim_account.account_sk   IS 'Surrogate key gerada pelo data warehouse.';
COMMENT ON COLUMN gold.dim_account.account_id   IS 'Business key: identificador da conta na origem.';
COMMENT ON COLUMN gold.dim_account.account_type IS 'Tipo de conta: Corrente ou Poupança.';
COMMENT ON COLUMN gold.dim_account.opening_date IS 'Data de abertura da conta.';
