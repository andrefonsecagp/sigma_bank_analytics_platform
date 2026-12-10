-- =====================================================================
-- Carregamento da Dim_Time (Elemento 2/3)
--
-- Gera um dia por linha, de 1 de janeiro do ano do movimento mais antigo
-- até 31 de dezembro do ano seguinte ao mais recente (ou à data de
-- referência da execução, se for posterior). Só insere os dias que ainda
-- não existem: repetir a execução não escreve nada.
--
-- Parâmetro: sigma.as_of (data de referência da execução), definido pelo
-- pipeline com SET LOCAL. Em psql: SET sigma.as_of = '2026-12-10';
-- Nomes em português definidos aqui (não dependem do locale do servidor).
-- =====================================================================

WITH limites AS (
    SELECT date_trunc('year', LEAST(MIN(transaction_date), current_setting('sigma.as_of')::date))::date AS d_ini,
           (date_trunc('year', GREATEST(MAX(transaction_date), current_setting('sigma.as_of')::date))
                + INTERVAL '2 years - 1 day')::date AS d_fim
    FROM stg.stg_transactions
),
dias AS (
    SELECT g::date AS d
    FROM limites, generate_series(limites.d_ini, limites.d_fim, INTERVAL '1 day') AS g
)
INSERT INTO gold.dim_time
       (date_sk, full_date, day, day_of_week, day_name, is_weekend,
        month, month_name, year_month, quarter, year)
SELECT to_char(d, 'YYYYMMDD')::int,
       d,
       EXTRACT(DAY FROM d),
       EXTRACT(ISODOW FROM d),
       (ARRAY['Segunda-feira','Terça-feira','Quarta-feira','Quinta-feira',
              'Sexta-feira','Sábado','Domingo'])[EXTRACT(ISODOW FROM d)::int],
       EXTRACT(ISODOW FROM d) IN (6, 7),
       EXTRACT(MONTH FROM d),
       (ARRAY['Janeiro','Fevereiro','Março','Abril','Maio','Junho','Julho',
              'Agosto','Setembro','Outubro','Novembro','Dezembro'])[EXTRACT(MONTH FROM d)::int],
       to_char(d, 'YYYY-MM'),
       EXTRACT(QUARTER FROM d),
       EXTRACT(YEAR FROM d)
FROM dias
ON CONFLICT (date_sk) DO NOTHING;
