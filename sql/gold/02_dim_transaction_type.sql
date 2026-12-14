-- =====================================================================
-- Dim_Transaction_Type (Liliana Vieira)
-- Uma linha por tipo de movimento: Depósito, Levantamento, Transferência.
-- Permite filtrar depósitos e transferências (P2 e P3).
-- Origem: valores distintos de transactions.transaction_type (staging).
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS gold;

CREATE TABLE IF NOT EXISTS gold.dim_transaction_type (
    transaction_type_sk  SMALLINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,  -- surrogate key
    transaction_type     TEXT     NOT NULL UNIQUE                            -- business key
);

COMMENT ON TABLE  gold.dim_transaction_type                     IS 'Dimensão tipo de movimento. Uma linha por tipo.';
COMMENT ON COLUMN gold.dim_transaction_type.transaction_type_sk IS 'Surrogate key gerada pelo data warehouse.';
COMMENT ON COLUMN gold.dim_transaction_type.transaction_type    IS 'Tipo de movimento na origem: Depósito, Levantamento ou Transferência.';
