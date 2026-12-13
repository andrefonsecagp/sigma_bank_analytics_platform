-- =====================================================================
-- Dim_Customer (Elemento 2/3 — dimensão partilhada) — SCD TIPO 2
--
-- Uma linha por VERSÃO de cliente.
--
--   Atributo            SCD     Porquê
--   ------------------  ------  ---------------------------------------------
--   customer_id         —       business key (não muda)
--   district            Tipo 2  a análise por distrito (P1) deve usar o
--                               distrito onde o cliente vivia na data do movimento
--   risk_segment        Tipo 2  a análise por segmento (P2) deve usar o
--                               segmento que o cliente tinha na data do movimento
--   name                Tipo 1  correções de nome não têm valor analítico
--   birth_date          Tipo 1  só muda por correção de erro
--   registration_date   Tipo 1  só muda por correção de erro
--
-- Colunas de histórico:
--   customer_sk   surrogate key, uma por versão (é a que fica no facto)
--   valid_from    primeiro dia em que a versão é válida (inclusive)
--   valid_to      último dia em que a versão é válida (inclusive);
--                 9999-12-31 na versão corrente
--   current_flag  TRUE só na versão corrente
--
-- Os intervalos são fechados [valid_from, valid_to] e não se sobrepõem,
-- para que cada movimento encontre exatamente uma versão:
--   transaction_date BETWEEN valid_from AND valid_to
-- (é assim que o merge da Fact_Bank_Transaction faz a ligação).
-- Origem: stg.stg_customers. Carregamento: 22_merge_dim_customer.sql.
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS gold;

CREATE TABLE IF NOT EXISTS gold.dim_customer (
    customer_sk        INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,  -- surrogate key
    customer_id        TEXT    NOT NULL,                                  -- business key
    name               TEXT    NOT NULL,                                  -- SCD 1
    birth_date         DATE    NOT NULL,                                  -- SCD 1
    registration_date  DATE    NOT NULL,                                  -- SCD 1
    district           TEXT    NOT NULL,                                  -- SCD 2
    risk_segment       TEXT    NOT NULL,                                  -- SCD 2
    valid_from         DATE    NOT NULL,
    valid_to           DATE    NOT NULL DEFAULT DATE '9999-12-31',
    current_flag       BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT ck_dim_customer_interval CHECK (valid_from <= valid_to)
);

-- No máximo uma versão corrente por cliente
CREATE UNIQUE INDEX IF NOT EXISTS ux_dim_customer_current
    ON gold.dim_customer (customer_id) WHERE current_flag;

-- Procura da versão válida numa data (merge dos factos)
CREATE INDEX IF NOT EXISTS ix_dim_customer_bk_validity
    ON gold.dim_customer (customer_id, valid_from, valid_to);

COMMENT ON TABLE  gold.dim_customer              IS 'Dimensão cliente (SCD Tipo 2 em district e risk_segment). Uma linha por versão.';
COMMENT ON COLUMN gold.dim_customer.customer_sk  IS 'Surrogate key: identifica uma versão do cliente.';
COMMENT ON COLUMN gold.dim_customer.customer_id  IS 'Business key: identificador do cliente na origem.';
COMMENT ON COLUMN gold.dim_customer.valid_from   IS 'Início de validade da versão (inclusive).';
COMMENT ON COLUMN gold.dim_customer.valid_to     IS 'Fim de validade da versão (inclusive); 9999-12-31 na versão corrente.';
COMMENT ON COLUMN gold.dim_customer.current_flag IS 'TRUE na versão corrente ("como é agora").';
