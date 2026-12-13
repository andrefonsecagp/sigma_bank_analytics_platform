-- =====================================================================
-- Merge da Dim_Customer — SCD TIPO 2 (Elemento 2/3)
--
-- Compara stg.stg_customers (estado atual da origem) com a dimensão.
-- A = data de referência da execução (parâmetro sigma.as_of; por omissão
-- o pipeline usa a data do dia). A origem não regista a data em que um
-- cliente mudou de distrito ou de segmento, por isso a nova versão
-- começa na data em que o pipeline deteta a alteração.
--
--   Situação na origem                         Ação na dimensão
--   ------------------------------------------ ----------------------------------------
--   cliente novo                               inserir versão 1, válida desde 1900-01-01
--                                              (cobre todos os movimentos já existentes)
--   mudou name / birth_date / registration_date  Tipo 1: substituir em TODAS as versões
--   mudou district ou risk_segment             Tipo 2: fechar a versão corrente
--                                              (valid_to = A - 1, current_flag = FALSE)
--                                              e inserir nova versão (valid_from = A)
--   mudou district/risk_segment numa versão    substituir na própria versão (uma versão
--     que já começou em A (2.ª mudança no      por dia, no máximo: o grão temporal do
--     mesmo dia)                               histórico é o dia)
--   desapareceu da origem                      manter as versões (os factos antigos
--                                              continuam ligados a elas) e fechar a
--                                              versão corrente: deixa de haver versão
--                                              corrente ("como é agora" não o inclui)
--   voltou a aparecer na origem                inserir nova versão corrente (valid_from = A)
--   igual                                      nada: repetir a execução não escreve nada
--
-- Corre numa transação aberta pelo pipeline (src/pipeline.py).
-- =====================================================================

-- 0. Verificações antes de escrever
DO $$
DECLARE
    a          date := current_setting('sigma.as_of')::date;
    ultima     date;
    repetidos  integer;
BEGIN
    IF NOT EXISTS (SELECT 1 FROM stg.stg_customers) THEN
        RAISE EXCEPTION 'stg.stg_customers está vazia: merge cancelado (fecharia todos os clientes)';
    END IF;

    SELECT count(*) INTO repetidos
    FROM (SELECT customer_id FROM stg.stg_customers GROUP BY customer_id HAVING count(*) > 1) x;
    IF repetidos > 0 THEN
        RAISE EXCEPTION '% customer_id repetidos em stg.stg_customers: merge cancelado', repetidos;
    END IF;

    -- Não se pode "voltar atrás no tempo": a data de referência tem de ser
    -- igual ou posterior ao início da versão corrente mais recente.
    SELECT max(valid_from) INTO ultima FROM gold.dim_customer WHERE current_flag;
    IF ultima IS NOT NULL AND a < ultima THEN
        RAISE EXCEPTION 'Data de referência % anterior à última versão carregada (%): merge cancelado', a, ultima;
    END IF;
END $$;

-- 1. SCD Tipo 1: substituir em todas as versões do cliente
UPDATE gold.dim_customer d
SET name              = s.name,
    birth_date        = s.birth_date,
    registration_date = s.registration_date
FROM stg.stg_customers s
WHERE d.customer_id = s.customer_id
  AND (d.name, d.birth_date, d.registration_date)
      IS DISTINCT FROM (s.name, s.birth_date, s.registration_date);

-- 2. SCD Tipo 2, segunda mudança no mesmo dia: corrige a versão criada hoje
UPDATE gold.dim_customer d
SET district     = s.district,
    risk_segment = s.risk_segment
FROM stg.stg_customers s
WHERE d.customer_id = s.customer_id
  AND d.current_flag
  AND d.valid_from = current_setting('sigma.as_of')::date
  AND (d.district, d.risk_segment) IS DISTINCT FROM (s.district, s.risk_segment);

-- 3. SCD Tipo 2: fechar a versão corrente dos clientes que mudaram
UPDATE gold.dim_customer d
SET valid_to     = current_setting('sigma.as_of')::date - 1,
    current_flag = FALSE
FROM stg.stg_customers s
WHERE d.customer_id = s.customer_id
  AND d.current_flag
  AND d.valid_from < current_setting('sigma.as_of')::date
  AND (d.district, d.risk_segment) IS DISTINCT FROM (s.district, s.risk_segment);

-- 4. Remoções na origem: fechar a versão corrente, manter o histórico
UPDATE gold.dim_customer d
SET valid_to     = GREATEST(d.valid_from, current_setting('sigma.as_of')::date - 1),
    current_flag = FALSE
WHERE d.current_flag
  AND NOT EXISTS (SELECT 1 FROM stg.stg_customers s WHERE s.customer_id = d.customer_id);

-- 5. Inserir versão corrente para quem não tem: clientes novos, clientes
--    cuja versão foi fechada no passo 3, e clientes que voltaram à origem
INSERT INTO gold.dim_customer
       (customer_id, name, birth_date, registration_date, district, risk_segment,
        valid_from, valid_to, current_flag)
SELECT s.customer_id, s.name, s.birth_date, s.registration_date, s.district, s.risk_segment,
       CASE WHEN EXISTS (SELECT 1 FROM gold.dim_customer h WHERE h.customer_id = s.customer_id)
            THEN current_setting('sigma.as_of')::date   -- nova versão de um cliente conhecido
            ELSE DATE '1900-01-01'                       -- primeira versão: válida desde sempre
       END,
       DATE '9999-12-31',
       TRUE
FROM stg.stg_customers s
WHERE NOT EXISTS (SELECT 1 FROM gold.dim_customer d
                  WHERE d.customer_id = s.customer_id AND d.current_flag);
