-- =====================================================================
-- KPIs do Sigma Bank (Elemento 4 — KPI + SQL)
--
-- Views de leitura sobre o star schema (schema gold). Não guardam dados:
-- cada consulta recalcula os KPIs a partir da tabela de factos, por isso
-- estão sempre de acordo com a última execução do pipeline.
--
-- Todas partem de UMA view-base (analytics.v_movimento), para que as
-- regras (faixa etária, segmento "como era" e "como é agora", tipos de
-- movimento) sejam definidas uma só vez.
--
-- Regras de cálculo (enunciado, 3.2):
--   * medidas aditivas (volume, movimentos) somam-se;
--   * rácios (valor médio, volume por cliente, pesos, taxas, variações)
--     NUNCA se somam nem se faz a média deles: são recalculados a partir
--     das componentes aditivas em cada nível de agregação;
--   * clientes contam-se por customer_id (business key) e não por
--     customer_sk, para não contar duas vezes um cliente com duas versões.
--
-- Idempotente: CREATE OR REPLACE. Correr depois do pipeline:
--   psql ... -f sql/analytics/10_kpi_views.sql
-- ou python -m src.analytics.kpis (cria as views e gera os resultados).
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS analytics;

-- ---------------------------------------------------------------------
-- View-base: um movimento por linha, com todos os atributos de análise
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW analytics.v_movimento AS
SELECT f.transaction_id,
       d.full_date                    AS data_movimento,
       d.year                         AS ano,
       d.month                        AS mes,
       d.year_month                   AS ano_mes,
       tt.transaction_type            AS tipo_movimento,
       f.amount                       AS valor,
       c.customer_id,
       -- "como era": versão do cliente válida na data do movimento (SCD2)
       c.risk_segment                 AS segmento_como_era,
       c.district                     AS distrito_como_era,
       -- "como é agora": versão corrente do mesmo cliente (NULL se o
       -- cliente já não existe na origem)
       cur.risk_segment               AS segmento_atual,
       cur.district                   AS distrito_atual,
       -- idade do cliente na data do movimento, em faixas
       CASE
           WHEN age(d.full_date, c.birth_date) < INTERVAL '30 years' THEN '1. Menos de 30'
           WHEN age(d.full_date, c.birth_date) < INTERVAL '50 years' THEN '2. 30 a 49'
           ELSE '3. 50 ou mais'
       END                            AS faixa_etaria,
       ag.agency_name                 AS agencia,
       ag.region                      AS regiao_agencia,
       acc.account_type               AS tipo_conta
FROM gold.fact_bank_transaction f
JOIN gold.dim_time d              ON d.date_sk = f.date_sk
JOIN gold.dim_transaction_type tt ON tt.transaction_type_sk = f.transaction_type_sk
JOIN gold.dim_customer c          ON c.customer_sk = f.customer_sk
LEFT JOIN gold.dim_customer cur   ON cur.customer_id = c.customer_id AND cur.current_flag
JOIN gold.dim_agency ag           ON ag.agency_sk = f.agency_sk
JOIN gold.dim_account acc         ON acc.account_sk = f.account_sk;

COMMENT ON VIEW analytics.v_movimento IS
    'Um movimento por linha com os atributos de análise. Base de todos os KPIs.';

-- ---------------------------------------------------------------------
-- KPI resumo (uma linha): os números de topo
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW analytics.kpi_resumo AS
WITH carteira AS (
    SELECT count(*) AS clientes_carteira
    FROM gold.dim_customer
    WHERE current_flag
)
SELECT sum(m.valor)                                                       AS volume_total,
       sum(m.valor) FILTER (WHERE m.tipo_movimento IN ('Depósito', 'Transferência'))
                                                                          AS volume_dep_transf,
       count(*)                                                           AS movimentos,
       count(DISTINCT m.customer_id)                                      AS clientes_ativos,
       cart.clientes_carteira,
       round(100.0 * count(DISTINCT m.customer_id) FILTER (WHERE m.segmento_atual IS NOT NULL)
             / NULLIF(cart.clientes_carteira, 0), 1)                      AS taxa_clientes_ativos_pct,
       round(sum(m.valor) / NULLIF(count(*), 0), 2)                       AS valor_medio_movimento,
       round(count(*)::numeric / NULLIF(count(DISTINCT m.customer_id), 0), 1)
                                                                          AS movimentos_por_cliente,
       round(sum(m.valor) / NULLIF(count(DISTINCT m.customer_id), 0), 2)  AS volume_por_cliente,
       min(m.data_movimento)                                              AS primeiro_movimento,
       max(m.data_movimento)                                              AS ultimo_movimento
FROM analytics.v_movimento m
CROSS JOIN carteira cart
GROUP BY cart.clientes_carteira;

-- ---------------------------------------------------------------------
-- P1: perfis de clientes (idade e distrito) que mais usam as contas
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW analytics.kpi_p1_faixa_etaria AS
SELECT faixa_etaria,
       count(*)                                                          AS movimentos,
       sum(valor)                                                        AS volume,
       count(DISTINCT customer_id)                                       AS clientes_ativos,
       round(count(*)::numeric / count(DISTINCT customer_id), 1)         AS movimentos_por_cliente,
       round(sum(valor) / count(DISTINCT customer_id), 2)                AS volume_por_cliente,
       round(sum(valor) / count(*), 2)                                   AS valor_medio_movimento,
       round(100 * sum(valor) / sum(sum(valor)) OVER (), 1)              AS peso_volume_pct
FROM analytics.v_movimento
GROUP BY faixa_etaria;

CREATE OR REPLACE VIEW analytics.kpi_p1_distrito AS
SELECT distrito_como_era                                                 AS distrito,
       count(*)                                                          AS movimentos,
       sum(valor)                                                        AS volume,
       count(DISTINCT customer_id)                                       AS clientes_ativos,
       round(count(*)::numeric / count(DISTINCT customer_id), 1)         AS movimentos_por_cliente,
       round(sum(valor) / count(DISTINCT customer_id), 2)                AS volume_por_cliente,
       round(100 * sum(valor) / sum(sum(valor)) OVER (), 1)              AS peso_volume_pct
FROM analytics.v_movimento
GROUP BY distrito_como_era;

-- ---------------------------------------------------------------------
-- P2: segmentos de risco com maior volume de depósitos e transferências
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW analytics.kpi_p2_segmento AS
SELECT segmento_como_era                                                 AS segmento,
       sum(valor)                                                        AS volume,
       count(*)                                                          AS movimentos,
       count(DISTINCT customer_id)                                       AS clientes_ativos,
       round(sum(valor) / count(DISTINCT customer_id), 2)                AS volume_por_cliente,
       round(sum(valor) / count(*), 2)                                   AS valor_medio_movimento,
       round(100 * sum(valor) / sum(sum(valor)) OVER (), 1)              AS peso_volume_pct,
       round(100 * sum(valor) FILTER (WHERE tipo_movimento = 'Transferência')
                 / sum(valor), 1)                                        AS peso_transferencias_pct
FROM analytics.v_movimento
WHERE tipo_movimento IN ('Depósito', 'Transferência')
GROUP BY segmento_como_era;

-- Mix de tipos de movimento dentro de cada segmento (todos os tipos)
CREATE OR REPLACE VIEW analytics.kpi_p2_segmento_tipo AS
SELECT segmento_como_era                                                 AS segmento,
       tipo_movimento,
       sum(valor)                                                        AS volume,
       count(*)                                                          AS movimentos,
       round(100 * sum(valor)
             / sum(sum(valor)) OVER (PARTITION BY segmento_como_era), 1) AS peso_no_segmento_pct
FROM analytics.v_movimento
GROUP BY segmento_como_era, tipo_movimento;

-- ---------------------------------------------------------------------
-- P3: evolução do volume de depósitos e transferências no tempo
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW analytics.kpi_p3_mensal AS
WITH limite AS (
    SELECT max(data_movimento) AS ultimo FROM analytics.v_movimento
),
mes AS (
    SELECT ano, mes, ano_mes, tipo_movimento,
           sum(valor) AS volume,
           count(*)   AS movimentos
    FROM analytics.v_movimento
    WHERE tipo_movimento IN ('Depósito', 'Transferência')
    GROUP BY ano, mes, ano_mes, tipo_movimento
)

SELECT m.ano, m.mes, m.ano_mes, m.tipo_movimento, m.volume, m.movimentos,

       CASE
           WHEN (make_date(m.ano, m.mes, 1)
                 + INTERVAL '1 month - 1 day')::date <= l.ultimo
           THEN round(
               100 * (m.volume - lag(m.volume) OVER w)
               / NULLIF(lag(m.volume) OVER w, 0), 1
           )
           ELSE NULL
       END AS variacao_mensal_pct,

       (make_date(m.ano, m.mes, 1)
        + INTERVAL '1 month - 1 day')::date <= l.ultimo
           AS mes_completo

FROM mes m
CROSS JOIN limite l
WINDOW w AS (PARTITION BY m.tipo_movimento ORDER BY m.ano, m.mes);


CREATE OR REPLACE VIEW analytics.kpi_p3_anual AS
WITH ano AS (
    SELECT ano,
           sum(valor) AS volume,
           count(*)   AS movimentos,
           count(DISTINCT customer_id) AS clientes_ativos
    FROM analytics.v_movimento
    WHERE tipo_movimento IN ('Depósito', 'Transferência')
    GROUP BY ano
)
SELECT ano, volume, movimentos, clientes_ativos,
       round(100 * (volume - lag(volume) OVER (ORDER BY ano))
                 / NULLIF(lag(volume) OVER (ORDER BY ano), 0), 1)        AS variacao_anual_pct
FROM ano;

-- ---------------------------------------------------------------------
-- SCD Tipo 2: "como era" vs "como é agora" (P2 relida com o segmento atual)
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW analytics.kpi_scd2_segmento AS
WITH era AS (
    SELECT segmento_como_era AS segmento, sum(valor) AS volume
    FROM analytics.v_movimento
    WHERE tipo_movimento IN ('Depósito', 'Transferência')
    GROUP BY 1
),
agora AS (
    SELECT segmento_atual AS segmento, sum(valor) AS volume
    FROM analytics.v_movimento
    WHERE tipo_movimento IN ('Depósito', 'Transferência')
      AND segmento_atual IS NOT NULL       -- clientes que já não existem saem
    GROUP BY 1
)
SELECT COALESCE(e.segmento, a.segmento)              AS segmento,
       COALESCE(e.volume, 0)                         AS volume_como_era,
       COALESCE(a.volume, 0)                         AS volume_como_e_agora,
       COALESCE(a.volume, 0) - COALESCE(e.volume, 0) AS diferenca
FROM era e
FULL JOIN agora a ON a.segmento = e.segmento;

-- Clientes que mudaram de segmento ou de distrito, versão a versão
CREATE OR REPLACE VIEW analytics.kpi_scd2_clientes_alterados AS
SELECT v.customer_id,
       v.customer_sk,
       v.risk_segment,
       v.district,
       v.valid_from,
       v.valid_to,
       v.current_flag,
       count(f.transaction_id)      AS movimentos,
       COALESCE(sum(f.amount), 0)   AS volume
FROM gold.dim_customer v
LEFT JOIN gold.fact_bank_transaction f ON f.customer_sk = v.customer_sk
WHERE v.customer_id IN (SELECT customer_id FROM gold.dim_customer
                        GROUP BY customer_id HAVING count(*) > 1)
GROUP BY v.customer_id, v.customer_sk, v.risk_segment, v.district,
         v.valid_from, v.valid_to, v.current_flag;
