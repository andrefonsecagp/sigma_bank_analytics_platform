-- =====================================================================
-- P1: Quais os perfis de clientes (idade e distrito) que mais utilizam
--     as suas contas?
--
-- Idade: calculada na data de cada movimento (idade do cliente quando
-- fez o movimento), em faixas. Distrito: o da versão do cliente válida
-- na data do movimento (SCD Tipo 2, "como era").
--
-- Medidas:
--   movimentos          COUNT(*)                                  aditiva
--   volume              SUM(amount)                               aditiva
--   clientes_ativos     COUNT(DISTINCT customer_id)               não aditiva
--   mov_por_cliente     movimentos / clientes_ativos              não aditiva
--   volume_por_cliente  volume / clientes_ativos                  não aditiva
-- Os clientes contam-se pelo customer_id (não pela customer_sk), para
-- não contar duas vezes um cliente com duas versões.
--
-- Provisório (Elemento 3): dim_time.full_date.
-- =====================================================================

WITH mov AS (
    SELECT c.customer_id,
           c.district,
           CASE
               WHEN age(d.full_date, c.birth_date) < INTERVAL '30 years' THEN '1. < 30'
               WHEN age(d.full_date, c.birth_date) < INTERVAL '50 years' THEN '2. 30-49'
               ELSE '3. 50+'
           END AS faixa_etaria,
           f.amount
    FROM gold.fact_bank_transaction f
    JOIN gold.dim_customer c ON c.customer_sk = f.customer_sk
    JOIN gold.dim_time d     ON d.date_sk = f.date_sk
)

-- Por faixa etária
SELECT faixa_etaria,
       COUNT(*)                                                     AS movimentos,
       SUM(amount)                                                  AS volume,
       COUNT(DISTINCT customer_id)                                  AS clientes_ativos,
       ROUND(COUNT(*)::numeric / COUNT(DISTINCT customer_id), 1)    AS mov_por_cliente,
       ROUND(SUM(amount) / COUNT(DISTINCT customer_id), 2)          AS volume_por_cliente
FROM mov
GROUP BY faixa_etaria
ORDER BY faixa_etaria;

-- Por distrito (os 10 com mais movimentos por cliente)
WITH mov AS (
    SELECT c.customer_id, c.district, f.amount
    FROM gold.fact_bank_transaction f
    JOIN gold.dim_customer c ON c.customer_sk = f.customer_sk
)
SELECT district,
       COUNT(*)                                                     AS movimentos,
       SUM(amount)                                                  AS volume,
       COUNT(DISTINCT customer_id)                                  AS clientes_ativos,
       ROUND(COUNT(*)::numeric / COUNT(DISTINCT customer_id), 1)    AS mov_por_cliente,
       ROUND(SUM(amount) / COUNT(DISTINCT customer_id), 2)          AS volume_por_cliente
FROM mov
GROUP BY district
ORDER BY mov_por_cliente DESC
LIMIT 10;
