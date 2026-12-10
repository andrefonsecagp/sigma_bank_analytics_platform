-- =====================================================================
-- Dim_Agency (Elemento 2/3 — dimensão partilhada)
-- Uma linha por agência. Todos os atributos são SCD Tipo 1 (uma alteração
-- na origem substitui o valor, sem histórico): mudanças de nome ou de
-- região de uma agência são correções administrativas, sem interesse
-- analítico em guardar a versão antiga.
-- Hierarquia: agência -> distrito -> região.
-- Origem: stg.stg_agencies.
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS gold;

CREATE TABLE IF NOT EXISTS gold.dim_agency (
    agency_sk      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,  -- surrogate key
    agency_id      INTEGER NOT NULL UNIQUE,                           -- business key
    agency_name    TEXT    NOT NULL,
    district       TEXT    NOT NULL,
    region         TEXT    NOT NULL,
    opening_date   DATE    NOT NULL
);

COMMENT ON TABLE  gold.dim_agency           IS 'Dimensão agência (SCD Tipo 1). Uma linha por agência.';
COMMENT ON COLUMN gold.dim_agency.agency_sk IS 'Surrogate key gerada pelo data warehouse.';
COMMENT ON COLUMN gold.dim_agency.agency_id IS 'Business key: identificador da agência na origem.';
