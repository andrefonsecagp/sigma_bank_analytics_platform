# Diagramas ER — Sigma Bank

Dois diagramas exigidos pelo enunciado (secção 8.1): o modelo operacional (origem) e o data warehouse (star schema, schema `gold`).
Gerados a partir do DDL em `sql/source/00_create_source.sql` e `sql/gold/*.sql`. O GitHub desenha os diagramas Mermaid automaticamente.

## 1. Origem — modelo operacional (Core Banking System)

Base de dados `sigma_source`, schema `public`. Modelo normalizado: cada movimento pertence a uma conta; cada conta pertence a um cliente e a uma agência.

```mermaid
erDiagram
    CUSTOMERS ||--o{ ACCOUNTS : "tem"
    AGENCIES  ||--o{ ACCOUNTS : "gere"
    ACCOUNTS  ||--o{ TRANSACTIONS : "regista"

    CUSTOMERS {
        TEXT customer_id PK
        TEXT name
        DATE birth_date
        TEXT district
        TEXT risk_segment "Baixo, Médio, Alto"
        DATE registration_date
    }
    AGENCIES {
        INTEGER agency_id PK
        TEXT agency_name
        TEXT district
        TEXT region "Norte, Centro, Sul"
        DATE opening_date
    }
    ACCOUNTS {
        TEXT account_id PK
        TEXT customer_id FK
        INTEGER agency_id FK
        TEXT account_type "Corrente, Poupança"
        DATE opening_date
    }
    TRANSACTIONS {
        TEXT transaction_id PK
        TEXT account_id FK
        TEXT transaction_type "Depósito, Transferência, Levantamento"
        NUMERIC amount "NUMERIC(12,2)"
        DATE transaction_date
    }
```

| Relação | Cardinalidade | Chave estrangeira |
|---|---|---|
| customers → accounts | 1 : N (um cliente pode não ter contas) | accounts.customer_id |
| agencies → accounts | 1 : N | accounts.agency_id |
| accounts → transactions | 1 : N | transactions.account_id |

A staging (`stg.customers`, `stg.agencies`, `stg.accounts`, `stg.transactions`) tem a mesma estrutura, sem chaves, mais as colunas de linhagem `_batch_id` e `_extracted_at`.

## 2. Data warehouse — star schema (schema `gold`)

Tabela de factos `fact_bank_transaction` com o grão **um movimento numa conta**, rodeada por cinco dimensões. Todas as dimensões ligam-se à tabela de factos por surrogate key (SK); a business key (BK) fica na dimensão.

```mermaid
erDiagram
    DIM_TIME             ||--o{ FACT_BANK_TRANSACTION : "date_sk"
    DIM_CUSTOMER         ||--o{ FACT_BANK_TRANSACTION : "customer_sk"
    DIM_AGENCY           ||--o{ FACT_BANK_TRANSACTION : "agency_sk"
    DIM_ACCOUNT          ||--o{ FACT_BANK_TRANSACTION : "account_sk"
    DIM_TRANSACTION_TYPE ||--o{ FACT_BANK_TRANSACTION : "transaction_type_sk"

    FACT_BANK_TRANSACTION {
        TEXT transaction_id PK "dimensão degenerada"
        INTEGER date_sk FK
        INTEGER customer_sk FK "versão válida na data (SCD2)"
        INTEGER agency_sk FK
        INTEGER account_sk FK
        SMALLINT transaction_type_sk FK
        NUMERIC amount "medida aditiva"
    }
    DIM_TIME {
        INTEGER date_sk PK "AAAAMMDD"
        DATE full_date UK "BK"
        SMALLINT day
        SMALLINT day_of_week
        TEXT day_name
        BOOLEAN is_weekend
        SMALLINT month
        TEXT month_name
        TEXT year_month
        SMALLINT quarter
        SMALLINT year
    }
    DIM_CUSTOMER {
        INTEGER customer_sk PK
        TEXT customer_id "BK"
        TEXT name "SCD1"
        DATE birth_date "SCD1"
        DATE registration_date "SCD1"
        TEXT district "SCD2"
        TEXT risk_segment "SCD2"
        DATE valid_from
        DATE valid_to "9999-12-31 se atual"
        BOOLEAN current_flag
    }
    DIM_AGENCY {
        INTEGER agency_sk PK
        INTEGER agency_id UK "BK"
        TEXT agency_name
        TEXT district
        TEXT region
        DATE opening_date
    }
    DIM_ACCOUNT {
        INTEGER account_sk PK
        TEXT account_id UK "BK"
        TEXT account_type
        DATE opening_date
    }
    DIM_TRANSACTION_TYPE {
        SMALLINT transaction_type_sk PK
        TEXT transaction_type UK "BK"
    }
```

| Dimensão | Tipo | Ligação à tabela de factos |
|---|---|---|
| dim_time | gerada (dia a dia) | 1 : N por date_sk |
| dim_customer | SCD Tipo 2 (district, risk_segment); Tipo 1 no resto | 1 : N por customer_sk — cada versão do cliente liga aos movimentos do seu período |
| dim_agency | SCD Tipo 1 | 1 : N por agency_sk |
| dim_account | SCD Tipo 1 | 1 : N por account_sk |
| dim_transaction_type | valores distintos | 1 : N por transaction_type_sk |

Restrição adicional: em `dim_customer` só pode existir uma versão atual por cliente (índice único parcial `ux_dim_customer_current` em `customer_id WHERE current_flag`).

Dicionários de dados completos: `docs/architecture/staging_etl.md` (origem e staging) e `docs/dimensional_model/fact_bank_transaction.md` (data warehouse).
