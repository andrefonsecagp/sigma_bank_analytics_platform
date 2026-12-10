-- =====================================================================
-- Carregamento da Dim_Agency por merge (Elemento 2/3). SCD Tipo 1.
--   agência nova              -> inserir
--   agência com valores novos -> substituir os valores (sem histórico)
--   agência igual             -> nada (repetir a execução não escreve nada)
--   agência que desaparece    -> mantém-se na dimensão (factos antigos
--                                continuam a precisar dela)
-- Origem: stg.stg_agencies.
-- =====================================================================

INSERT INTO gold.dim_agency (agency_id, agency_name, district, region, opening_date)
SELECT s.agency_id, s.agency_name, s.district, s.region, s.opening_date
FROM stg.stg_agencies s
ON CONFLICT (agency_id) DO UPDATE
SET agency_name  = EXCLUDED.agency_name,
    district     = EXCLUDED.district,
    region       = EXCLUDED.region,
    opening_date = EXCLUDED.opening_date
WHERE (gold.dim_agency.agency_name, gold.dim_agency.district,
       gold.dim_agency.region, gold.dim_agency.opening_date)
      IS DISTINCT FROM
      (EXCLUDED.agency_name, EXCLUDED.district, EXCLUDED.region, EXCLUDED.opening_date);
