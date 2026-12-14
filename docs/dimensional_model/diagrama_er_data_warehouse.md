# Diagrama ER — Data Warehouse (Star Schema)

Este diagrama representa as tabelas dimensionais e a tabela de factos definidas nos ficheiros SQL de `sql/gold/`.

```mermaid
erDiagram
    DIM_TIME ||--o{ FACT_BANK_TRANSACTION : "data do movimento"
    DIM_CUSTOMER ||--o{ FACT_BANK_TRANSACTION : "versao do cliente"
    DIM_AGENCY ||--o{ FACT_BANK_TRANSACTION : "agencia"
    DIM_ACCOUNT ||--o{ FACT_BANK_TRANSACTION : "conta"
    DIM_TRANSACTION_TYPE ||--o{ FACT_BANK_TRANSACTION : "tipo de movimento"

    DIM_TIME {
        int date_sk PK
        date full_date UK
        smallint day
        smallint day_of_week
        text day_name
        boolean is_weekend
        smallint month
        text month_name
        text year_month
        smallint quarter
        smallint year
    }

    DIM_CUSTOMER {
        int customer_sk PK
        text customer_id
        text name
        date birth_date
        date registration_date
        text district
        text risk_segment
        date valid_from
        date valid_to
        boolean current_flag
    }

    DIM_AGENCY {
        int agency_sk PK
        int agency_id UK
        text agency_name
        text district
        text region
        date opening_date
    }

    DIM_ACCOUNT {
        int account_sk PK
        text account_id UK
        text account_type
        date opening_date
    }

    DIM_TRANSACTION_TYPE {
        smallint transaction_type_sk PK
        text transaction_type UK
    }

    FACT_BANK_TRANSACTION {
        text transaction_id PK
        int date_sk FK
        int customer_sk FK
        int agency_sk FK
        int account_sk FK
        smallint transaction_type_sk FK
        numeric amount
    }
```

## Relações e granularidade

- Cada registo de `FACT_BANK_TRANSACTION` representa um movimento bancário (`transaction_id`): este é o grão da tabela de factos.
- Cada movimento referencia exatamente uma linha de cada dimensão através das respetivas chaves estrangeiras.
- Cada linha de dimensão pode estar associada a zero ou vários movimentos.
- `transaction_id` é a chave primária da tabela de factos e funciona como dimensão degenerada: não referencia uma tabela dimensional separada.
- `amount` é a medida do movimento e está definida como aditiva.

## Histórico SCD Tipo 2 em Dim_Customer

- `customer_id` identifica o cliente na origem e funciona como business key; pode aparecer em várias versões da dimensão.
- `customer_sk` é a surrogate key que identifica cada versão individual do cliente.
- `district` e `risk_segment` são atributos SCD Tipo 2.
- `valid_from` e `valid_to` definem o intervalo de validade da versão, com limites inclusivos.
- `current_flag` identifica a versão atual.
- A tabela de factos guarda `customer_sk` da versão válida na data do movimento. Assim, os atributos históricos são preservados para análises «como era», enquanto a versão corrente permite análises «como é agora».

## Outras dimensões

- `Dim_Time` é gerada no Data Warehouse e usa `date_sk` no formato AAAAMMDD.
- `Dim_Agency` e `Dim_Account` usam SCD Tipo 1: a alteração substitui o valor anterior.
- `Dim_Transaction_Type` contém os tipos de movimento usados para filtrar e agregar os factos.
