-- =====================================================================
-- P3: Como evolui o volume de depósitos e transferências ao longo do
--     tempo?
--
-- Medidas:
--   volume              SUM(amount)                               aditiva (também no tempo)
--   movimentos          COUNT(*)                                  aditiva
--   variacao_pct        (volume - volume anterior) / anterior     não aditiva
--
-- Provisório (Elemento 3): dim_time.year e dim_time.month.
-- =====================================================================

-- Por mês e tipo de movimento
SELECT d.year,
       d.month,
       tt.transaction_type,
       SUM(f.amount)  AS volume,
       COUNT(*)       AS movimentos
FROM gold.fact_bank_transaction f
JOIN gold.dim_time d              ON d.date_sk = f.date_sk
JOIN gold.dim_transaction_type tt ON tt.transaction_type_sk = f.transaction_type_sk
WHERE tt.transaction_type IN ('Depósito', 'Transferência')
GROUP BY d.year, d.month, tt.transaction_type
ORDER BY d.year, d.month, tt.transaction_type;

-- Por ano, com a variação face ao ano anterior
WITH ano AS (
    SELECT d.year,
           SUM(f.amount) AS volume,
           COUNT(*)      AS movimentos
    FROM gold.fact_bank_transaction f
    JOIN gold.dim_time d              ON d.date_sk = f.date_sk
    JOIN gold.dim_transaction_type tt ON tt.transaction_type_sk = f.transaction_type_sk
    WHERE tt.transaction_type IN ('Depósito', 'Transferência')
    GROUP BY d.year
)
SELECT year,
       volume,
       movimentos,
       ROUND(100 * (volume - LAG(volume) OVER (ORDER BY year))
                 / NULLIF(LAG(volume) OVER (ORDER BY year), 0), 1)  AS variacao_pct
FROM ano
ORDER BY year;
