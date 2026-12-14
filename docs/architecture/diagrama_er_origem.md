# Diagrama ER — Base de Dados de Origem

Este diagrama representa as tabelas operacionais definidas em `sql/source/00_create_source.sql`.

```mermaid
erDiagram
    AGENCIES ||--o{ ACCOUNTS : "tem"
    CUSTOMERS ||--o{ ACCOUNTS : "detem"
    ACCOUNTS ||--o{ TRANSACTIONS : "regista"

    AGENCIES {
        int agency_id PK
        text agency_name
        text district
        text region
        date opening_date
    }

    CUSTOMERS {
        text customer_id PK
        text name
        date birth_date
        text district
        text risk_segment
        date registration_date
    }

    ACCOUNTS {
        text account_id PK
        text customer_id FK
        int agency_id FK
        text account_type
        date opening_date
    }

    TRANSACTIONS {
        text transaction_id PK
        text account_id FK
        text transaction_type
        numeric amount
        date transaction_date
    }
```

## Relações

- Um cliente pode ter zero ou várias contas; cada conta pertence obrigatoriamente a um cliente (`accounts.customer_id`).
- Uma agência pode estar associada a zero ou várias contas; cada conta pertence obrigatoriamente a uma agência (`accounts.agency_id`).
- Uma conta pode registar zero ou várias transações; cada transação pertence obrigatoriamente a uma conta (`transactions.account_id`).

## Notas

- As chaves primárias e estrangeiras correspondem às constraints declaradas no SQL da origem.
- Os campos `customer_id`, `agency_id` e `account_id` nas tabelas dependentes são chaves estrangeiras, não chaves primárias.
- A origem é operacional e representa os dados atuais; o histórico analítico de alterações dos atributos do cliente é mantido no Data Warehouse através de SCD Tipo 2.
