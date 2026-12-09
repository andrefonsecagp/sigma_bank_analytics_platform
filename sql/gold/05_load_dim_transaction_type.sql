-- =====================================================================
-- Carregamento da Dim_Transaction_Type (Elemento 4).
-- Insere só os tipos de movimento que ainda não existem.
-- Repetir a execução não escreve nada.
--
-- Origem: stg.stg_transactions (staging do Elemento 2; nome provisório).
-- =====================================================================

INSERT INTO gold.dim_transaction_type (transaction_type)
SELECT DISTINCT t.transaction_type
FROM stg.stg_transactions t
ON CONFLICT (transaction_type) DO NOTHING;
