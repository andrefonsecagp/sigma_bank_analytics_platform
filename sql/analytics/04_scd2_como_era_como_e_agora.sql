-- =====================================================================
-- SCD Tipo 2: "como era" e "como é agora" (pedido no enunciado, 3.3 e 7).
-- Aplicado à P2: volume de depósitos e transferências por segmento de risco.
--
--   Como era:     cada movimento conta para o segmento que o cliente
--                 tinha na data do movimento (customer_sk guardada no facto).
--   Como é agora: todos os movimentos do cliente contam para o segmento
--                 atual (versão com current_flag).
--
-- Os totais das duas leituras são iguais; só muda a distribuição pelos
-- segmentos. A diferença vem dos clientes que mudaram de segmento.
-- Exceção: um cliente sem versão atual (por exemplo, removido da origem,
-- conforme a regra do Elemento 3) não entra em "como é agora", e aí o
-- total de "como é agora" fica menor.
--
-- Provisório (Elemento 3): dim_customer.current_flag.
-- =====================================================================

-- 1. Comparação lado a lado
WITH dt AS (
    SELECT f.customer_sk, f.amount
    FROM gold.fact_bank_transaction f
    JOIN gold.dim_transaction_type tt ON tt.transaction_type_sk = f.transaction_type_sk
    WHERE tt.transaction_type IN ('Depósito', 'Transferência')
),
como_era AS (
    SELECT v.risk_segment, SUM(dt.amount) AS volume
    FROM dt
    JOIN gold.dim_customer v ON v.customer_sk = dt.customer_sk
    GROUP BY v.risk_segment
),
como_e_agora AS (
    SELECT cur.risk_segment, SUM(dt.amount) AS volume
    FROM dt
    JOIN gold.dim_customer v   ON v.customer_sk = dt.customer_sk
    JOIN gold.dim_customer cur ON cur.customer_id = v.customer_id
                              AND cur.current_flag
    GROUP BY cur.risk_segment
)
SELECT COALESCE(e.risk_segment, a.risk_segment)          AS risk_segment,
       e.volume                                          AS volume_como_era,
       a.volume                                          AS volume_como_e_agora,
       COALESCE(a.volume, 0) - COALESCE(e.volume, 0)     AS diferenca
FROM como_era e
FULL JOIN como_e_agora a ON a.risk_segment = e.risk_segment
ORDER BY risk_segment;

-- 2. Os clientes que mudaram: cada versão e os movimentos ligados a ela
SELECT v.customer_id,
       v.customer_sk,
       v.district,
       v.risk_segment,
       v.valid_from,
       v.valid_to,
       v.current_flag,
       COUNT(f.transaction_id)  AS movimentos,
       SUM(f.amount)            AS volume
FROM gold.dim_customer v
LEFT JOIN gold.fact_bank_transaction f ON f.customer_sk = v.customer_sk
WHERE v.customer_id IN (SELECT customer_id
                        FROM gold.dim_customer
                        GROUP BY customer_id
                        HAVING COUNT(*) > 1)
GROUP BY v.customer_id, v.customer_sk, v.district, v.risk_segment,
         v.valid_from, v.valid_to, v.current_flag
ORDER BY v.customer_id, v.valid_from;
