-- =====================================================================
-- P2: Que segmentos de risco apresentam maior volume de depósitos e
--     transferências?
--
-- Segmento: o da versão do cliente válida na data do movimento
-- (SCD Tipo 2, "como era"). A leitura "como é agora" está em
-- 04_scd2_como_era_como_e_agora.sql.
--
-- Medidas:
--   volume              SUM(amount)                               aditiva
--   movimentos          COUNT(*)                                  aditiva
--   clientes_ativos     COUNT(DISTINCT customer_id)               não aditiva
--   volume_por_cliente  volume / clientes_ativos                  não aditiva
--   valor_medio         volume / movimentos                       não aditiva
--   pct_volume          volume / volume total                     não aditiva
-- =====================================================================

-- Por segmento e tipo de movimento
SELECT c.risk_segment,
       tt.transaction_type,
       SUM(f.amount)                                                 AS volume,
       COUNT(*)                                                      AS movimentos,
       COUNT(DISTINCT c.customer_id)                                 AS clientes_ativos,
       ROUND(SUM(f.amount) / COUNT(DISTINCT c.customer_id), 2)       AS volume_por_cliente,
       ROUND(SUM(f.amount) / COUNT(*), 2)                            AS valor_medio,
       ROUND(100 * SUM(f.amount) / SUM(SUM(f.amount)) OVER (), 1)    AS pct_volume
FROM gold.fact_bank_transaction f
JOIN gold.dim_customer c          ON c.customer_sk = f.customer_sk
JOIN gold.dim_transaction_type tt ON tt.transaction_type_sk = f.transaction_type_sk
WHERE tt.transaction_type IN ('Depósito', 'Transferência')
GROUP BY c.risk_segment, tt.transaction_type
ORDER BY c.risk_segment, tt.transaction_type;

-- Por segmento (depósitos e transferências juntos)
-- Os valores por cliente calculam-se de novo a partir das componentes
-- aditivas; não se somam nem se faz a média das linhas de cima.
SELECT c.risk_segment,
       SUM(f.amount)                                                 AS volume,
       COUNT(*)                                                      AS movimentos,
       COUNT(DISTINCT c.customer_id)                                 AS clientes_ativos,
       ROUND(SUM(f.amount) / COUNT(DISTINCT c.customer_id), 2)       AS volume_por_cliente,
       ROUND(100 * SUM(f.amount) / SUM(SUM(f.amount)) OVER (), 1)    AS pct_volume
FROM gold.fact_bank_transaction f
JOIN gold.dim_customer c          ON c.customer_sk = f.customer_sk
JOIN gold.dim_transaction_type tt ON tt.transaction_type_sk = f.transaction_type_sk
WHERE tt.transaction_type IN ('Depósito', 'Transferência')
GROUP BY c.risk_segment
ORDER BY volume_por_cliente DESC;
