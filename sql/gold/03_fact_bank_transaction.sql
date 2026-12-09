-- =====================================================================
-- Fact_Bank_Transaction (Elemento 4)
-- Grão: uma linha por movimento numa conta (um transaction_id).
-- Tipo: tabela de factos transacional.
--
-- Depende das dimensões partilhadas do Elemento 3, que têm de existir
-- antes: gold.dim_customer, gold.dim_time, gold.dim_agency.
-- Os nomes dessas tabelas e chaves são provisórios: confirmar com o Elemento 3.
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS gold;

CREATE TABLE IF NOT EXISTS gold.fact_bank_transaction (
    -- Dimensão degenerada: identifica o movimento na origem.
    -- É a chave do merge (inserir, atualizar, remover).
    transaction_id       TEXT          PRIMARY KEY,

    -- Chaves para as dimensões
    date_sk              INTEGER       NOT NULL REFERENCES gold.dim_time (date_sk),
    customer_sk          INTEGER       NOT NULL REFERENCES gold.dim_customer (customer_sk),  -- versão do cliente válida na data do movimento (SCD2)
    agency_sk            INTEGER       NOT NULL REFERENCES gold.dim_agency (agency_sk),
    account_sk           INTEGER       NOT NULL REFERENCES gold.dim_account (account_sk),
    transaction_type_sk  SMALLINT      NOT NULL REFERENCES gold.dim_transaction_type (transaction_type_sk),

    -- Medida (aditiva por todas as dimensões)
    amount               NUMERIC(12,2) NOT NULL
);

-- Índices nas chaves usadas para agrupar nas três perguntas
CREATE INDEX IF NOT EXISTS ix_fbt_date     ON gold.fact_bank_transaction (date_sk);              -- P3
CREATE INDEX IF NOT EXISTS ix_fbt_customer ON gold.fact_bank_transaction (customer_sk);          -- P1, P2
CREATE INDEX IF NOT EXISTS ix_fbt_type     ON gold.fact_bank_transaction (transaction_type_sk);  -- P2, P3

COMMENT ON TABLE  gold.fact_bank_transaction                IS 'Factos de movimentos bancários. Grão: um movimento numa conta.';
COMMENT ON COLUMN gold.fact_bank_transaction.transaction_id IS 'Dimensão degenerada: identificador do movimento na origem; chave do merge.';
COMMENT ON COLUMN gold.fact_bank_transaction.customer_sk    IS 'Versão do cliente (SCD Tipo 2) válida na data do movimento.';
COMMENT ON COLUMN gold.fact_bank_transaction.amount         IS 'Valor do movimento em euros. Aditiva.';
