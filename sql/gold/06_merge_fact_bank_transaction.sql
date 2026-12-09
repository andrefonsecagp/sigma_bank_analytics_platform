-- =====================================================================
-- Merge da Fact_Bank_Transaction (Elemento 4).
-- Compara a staging com o data warehouse pelo transaction_id:
--   movimento novo              -> inserir
--   movimento com valores novos -> atualizar
--   movimento igual             -> nada (repetir a execução não escreve nada)
--   movimento que desapareceu   -> apagar o facto; as dimensões mantêm-se
--
-- Corre depois de:
--   04_load_dim_account.sql, 05_load_dim_transaction_type.sql (Elemento 4)
--   carregamento de dim_customer, dim_time, dim_agency (Elemento 3)
--
-- Provisório, a confirmar:
--   Elemento 2: nomes stg.stg_transactions e stg.stg_accounts
--   Elemento 3: dim_time.full_date; dim_customer.valid_from/valid_to
--               (valid_to incluído no intervalo); dim_agency.agency_id
-- =====================================================================

BEGIN;

-- 1. Cada movimento da staging com as surrogate keys das dimensões
CREATE TEMP TABLE src ON COMMIT DROP AS
SELECT t.transaction_id,
       d.date_sk,
       c.customer_sk,
       ag.agency_sk,
       da.account_sk,
       tt.transaction_type_sk,
       t.amount::numeric(12,2) AS amount
FROM stg.stg_transactions t
JOIN stg.stg_accounts a          ON a.account_id = t.account_id
JOIN gold.dim_account da         ON da.account_id = t.account_id
JOIN gold.dim_transaction_type tt ON tt.transaction_type = t.transaction_type
JOIN gold.dim_time d             ON d.full_date = t.transaction_date::date
JOIN gold.dim_agency ag          ON ag.agency_id = a.agency_id
-- SCD Tipo 2: a versão do cliente válida na data do movimento
JOIN gold.dim_customer c         ON c.customer_id = a.customer_id
                                AND t.transaction_date::date BETWEEN c.valid_from AND c.valid_to;

-- 2. Verificações antes de escrever
DO $$
DECLARE
    em_falta   integer;
    repetidos  integer;
BEGIN
    -- Staging vazia (por exemplo, a cópia dos CSV falhou): parar.
    -- Sem esta verificação, o passo 3 apagava todos os factos.
    IF NOT EXISTS (SELECT 1 FROM stg.stg_transactions) THEN
        RAISE EXCEPTION 'stg.stg_transactions está vazia: merge cancelado, nada foi alterado';
    END IF;

    -- Um movimento ligado a duas versões do mesmo cliente (intervalos de
    -- validade sobrepostos na dim_customer) quebraria o grão: parar.
    SELECT count(*) INTO repetidos
    FROM (SELECT transaction_id FROM src GROUP BY transaction_id HAVING count(*) > 1) x;
    IF repetidos > 0 THEN
        RAISE EXCEPTION '% movimentos encontraram mais de uma versão de cliente: verificar valid_from/valid_to na dim_customer', repetidos;
    END IF;

    -- Movimentos sem correspondência nas dimensões: avisar (ficam por carregar)
    SELECT count(*) INTO em_falta
    FROM stg.stg_transactions t
    WHERE NOT EXISTS (SELECT 1 FROM src s WHERE s.transaction_id = t.transaction_id);
    IF em_falta > 0 THEN
        RAISE WARNING '% movimentos sem correspondência nas dimensões não foram carregados', em_falta;
    END IF;
END $$;

-- 3. Remoções: movimentos que já não existem na origem
DELETE FROM gold.fact_bank_transaction f
WHERE NOT EXISTS (SELECT 1 FROM stg.stg_transactions t
                  WHERE t.transaction_id = f.transaction_id);

-- 4. Alterações: só as linhas em que algum valor mudou
UPDATE gold.fact_bank_transaction f
SET date_sk             = s.date_sk,
    customer_sk         = s.customer_sk,
    agency_sk           = s.agency_sk,
    account_sk          = s.account_sk,
    transaction_type_sk = s.transaction_type_sk,
    amount              = s.amount
FROM src s
WHERE f.transaction_id = s.transaction_id
  AND (f.date_sk, f.customer_sk, f.agency_sk, f.account_sk, f.transaction_type_sk, f.amount)
      IS DISTINCT FROM
      (s.date_sk, s.customer_sk, s.agency_sk, s.account_sk, s.transaction_type_sk, s.amount);

-- 5. Inserções: movimentos novos
INSERT INTO gold.fact_bank_transaction
       (transaction_id, date_sk, customer_sk, agency_sk, account_sk, transaction_type_sk, amount)
SELECT s.transaction_id, s.date_sk, s.customer_sk, s.agency_sk, s.account_sk, s.transaction_type_sk, s.amount
FROM src s
WHERE NOT EXISTS (SELECT 1 FROM gold.fact_bank_transaction f
                  WHERE f.transaction_id = s.transaction_id);

COMMIT;
