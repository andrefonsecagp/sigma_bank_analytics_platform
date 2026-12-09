-- =====================================================================
-- Carregamento da Dim_Account por merge (Elemento 4). SCD Tipo 1.
--   conta nova              -> inserir
--   conta com valores novos -> substituir os valores (sem histórico)
--   conta igual             -> nada (repetir a execução não escreve nada)
--   conta que desaparece    -> mantém-se na dimensão (os factos antigos
--                              continuam a precisar dela)
--
-- Origem: stg.stg_accounts (staging do Elemento 2; nome provisório).
-- =====================================================================

INSERT INTO gold.dim_account (account_id, account_type, opening_date)
SELECT a.account_id,
       a.account_type,
       a.opening_date::date
FROM stg.stg_accounts a
ON CONFLICT (account_id) DO UPDATE
SET account_type = EXCLUDED.account_type,
    opening_date = EXCLUDED.opening_date
WHERE (gold.dim_account.account_type, gold.dim_account.opening_date)
      IS DISTINCT FROM (EXCLUDED.account_type, EXCLUDED.opening_date);
