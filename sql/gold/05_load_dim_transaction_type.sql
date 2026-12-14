-- =====================================================================
-- Carregamento da Dim_Transaction_Type (Liliana Vieira).
-- Insere só os tipos de movimento que ainda não existem.
-- Repetir a execução não escreve nada.
--
-- Origem: stg.stg_transactions.
-- =====================================================================

INSERT INTO gold.dim_transaction_type (transaction_type)
SELECT DISTINCT t.transaction_type
FROM stg.stg_transactions t
ON CONFLICT (transaction_type) DO NOTHING;
