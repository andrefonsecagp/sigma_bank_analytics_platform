# Perfil dos dados — data warehouse (schema gold)

Gerado por `src/transformations/profile_gold.py` em 2026-12-14 15:58, sobre o data warehouse no estado atual.

Última execução com sucesso do pipeline: data de referência `2026-12-14`.

As colunas boolean não têm mínimo nem máximo; a distribuição mostra TRUE e FALSE.

## gold.dim_time

Dimensão tempo, gerada dia a dia. Linhas: **2 191** · Chave primária: `date_sk`

| Coluna | Tipo | Nulos | % nulos | Distintos | Única | Mínimo | Máximo |
|---|---|---:|---:|---:|:-:|---|---|
| `date_sk` | integer | 0 | 0.0% | 2 191 | sim | 20220101 | 20271231 |
| `full_date` | date | 0 | 0.0% | 2 191 | sim | 2022-01-01 | 2027-12-31 |
| `day` | smallint | 0 | 0.0% | 31 | não | 1 | 31 |
| `day_of_week` | smallint | 0 | 0.0% | 7 | não | 1 | 7 |
| `day_name` | text | 0 | 0.0% | 7 | não | Domingo | Terça-feira |
| `is_weekend` | boolean | 0 | 0.0% | 2 | não | — | — |
| `month` | smallint | 0 | 0.0% | 12 | não | 1 | 12 |
| `month_name` | text | 0 | 0.0% | 12 | não | Abril | Setembro |
| `year_month` | text | 0 | 0.0% | 72 | não | 2022-01 | 2027-12 |
| `quarter` | smallint | 0 | 0.0% | 4 | não | 1 | 4 |
| `year` | smallint | 0 | 0.0% | 6 | não | 2022 | 2027 |

Distribuição dos valores:

- `day_of_week`: 1 (313), 2 (313), 3 (313), 4 (313), 5 (313), 6 (313), 7 (313)
- `day_name`: Domingo (313), Quarta-feira (313), Quinta-feira (313), Segunda-feira (313), Sexta-feira (313), Sábado (313), Terça-feira (313)
- `is_weekend`: TRUE (626), FALSE (1565)
- `month`: 1 (186), 10 (186), 12 (186), 3 (186), 5 (186), 7 (186), 8 (186), 11 (180), 4 (180), 6 (180), 9 (180), 2 (169)
- `month_name`: Agosto (186), Dezembro (186), Janeiro (186), Julho (186), Maio (186), Março (186), Outubro (186), Abril (180), Junho (180), Novembro (180), Setembro (180), Fevereiro (169)
- `quarter`: 3 (552), 4 (552), 2 (546), 1 (541)
- `year`: 2024 (366), 2022 (365), 2023 (365), 2025 (365), 2026 (365), 2027 (365)

## gold.dim_agency

Dimensão agência, SCD Tipo 1. Linhas: **15** · Chave primária: `agency_sk`

| Coluna | Tipo | Nulos | % nulos | Distintos | Única | Mínimo | Máximo |
|---|---|---:|---:|---:|:-:|---|---|
| `agency_sk` | integer | 0 | 0.0% | 15 | sim | 1 | 15 |
| `agency_id` | integer | 0 | 0.0% | 15 | sim | 1 | 15 |
| `agency_name` | text | 0 | 0.0% | 15 | sim | Aveiro Comercial | Évora Alentejo |
| `district` | text | 0 | 0.0% | 15 | sim | Aveiro | Évora |
| `region` | text | 0 | 0.0% | 3 | não | Centro | Sul |
| `opening_date` | date | 0 | 0.0% | 15 | sim | 2010-01-15 | 2020-02-20 |

Distribuição dos valores:

- `region`: Centro (6), Norte (5), Sul (4)

## gold.dim_customer

Dimensão cliente, SCD Tipo 2 (district, risk_segment). Linhas: **5 022** · Chave primária: `customer_sk`

| Coluna | Tipo | Nulos | % nulos | Distintos | Única | Mínimo | Máximo |
|---|---|---:|---:|---:|:-:|---|---|
| `customer_sk` | integer | 0 | 0.0% | 5 022 | sim | 1 | 5022 |
| `customer_id` | text | 0 | 0.0% | 5 002 | não | C000001 | C900002 |
| `name` | text | 0 | 0.0% | 4 637 | não | Adriana Almeida | Íris-Íris Monteiro |
| `birth_date` | date | 0 | 0.0% | 4 621 | não | 1925-12-23 | 2008-12-12 |
| `registration_date` | date | 0 | 0.0% | 1 693 | não | 2021-12-12 | 2026-12-12 |
| `district` | text | 0 | 0.0% | 18 | não | Aveiro | Évora |
| `risk_segment` | text | 0 | 0.0% | 3 | não | Alto | Médio |
| `valid_from` | date | 0 | 0.0% | 2 | não | 1900-01-01 | 2026-12-14 |
| `valid_to` | date | 0 | 0.0% | 2 | não | 2026-12-13 | 9999-12-31 |
| `current_flag` | boolean | 0 | 0.0% | 2 | não | — | — |

Distribuição dos valores:

- `district`: Setúbal (310), Vila Real (300), Viseu (299), Bragança (290), Viana do Castelo (289), Castelo Branco (288), Santarém (287), Leiria (285), Beja (282), Portalegre (282), Braga (280), Aveiro (274), Lisboa (274), Guarda (265), Porto (264), Coimbra (262), Faro (261), Évora (230)
- `risk_segment`: Baixo (3068), Médio (1457), Alto (497)
- `valid_from`: 1900-01-01 (5002), 2026-12-14 (20)
- `valid_to`: 9999-12-31 (4992), 2026-12-13 (30)
- `current_flag`: TRUE (4992), FALSE (30)

## gold.dim_account

Dimensão conta, SCD Tipo 1. Linhas: **10 000** · Chave primária: `account_sk`

| Coluna | Tipo | Nulos | % nulos | Distintos | Única | Mínimo | Máximo |
|---|---|---:|---:|---:|:-:|---|---|
| `account_sk` | integer | 0 | 0.0% | 10 000 | sim | 1 | 10000 |
| `account_id` | text | 0 | 0.0% | 10 000 | sim | A000001 | A010000 |
| `account_type` | text | 0 | 0.0% | 2 | não | Corrente | Poupança |
| `opening_date` | date | 0 | 0.0% | 1 543 | não | 2022-01-05 | 2026-12-12 |

Distribuição dos valores:

- `account_type`: Corrente (5051), Poupança (4949)

## gold.dim_transaction_type

Dimensão tipo de movimento. Linhas: **3** · Chave primária: `transaction_type_sk`

| Coluna | Tipo | Nulos | % nulos | Distintos | Única | Mínimo | Máximo |
|---|---|---:|---:|---:|:-:|---|---|
| `transaction_type_sk` | smallint | 0 | 0.0% | 3 | sim | 1 | 3 |
| `transaction_type` | text | 0 | 0.0% | 3 | sim | Depósito | Transferência |

## gold.fact_bank_transaction

Tabela de factos, grão: um movimento numa conta. Linhas: **100 000** · Chave primária: `transaction_id`

| Coluna | Tipo | Nulos | % nulos | Distintos | Única | Mínimo | Máximo |
|---|---|---:|---:|---:|:-:|---|---|
| `transaction_id` | text | 0 | 0.0% | 100 000 | sim | T000001 | T100000 |
| `date_sk` | integer | 0 | 0.0% | 1 543 | não | 20220225 | 20261212 |
| `customer_sk` | integer | 0 | 0.0% | 4 296 | não | 4 | 5000 |
| `agency_sk` | integer | 0 | 0.0% | 15 | não | 1 | 15 |
| `account_sk` | integer | 0 | 0.0% | 10 000 | não | 1 | 10000 |
| `transaction_type_sk` | smallint | 0 | 0.0% | 3 | não | 1 | 3 |
| `amount` | numeric | 0 | 0.0% | 94 479 | não | 10.16 | 9999.93 |

Distribuição dos valores:

- `agency_sk`: 7 (7247), 14 (7028), 15 (6839), 13 (6807), 6 (6781), 10 (6755), 12 (6633), 8 (6625), 5 (6615), 11 (6595), 9 (6546), 1 (6496), 2 (6443), 4 (6360), 3 (6230)
- `transaction_type_sk`: 2 (50294), 1 (32756), 3 (16950)

## Verificações do modelo dimensional

### dim_customer (SCD Tipo 2)

| Verificação | Resultado |
|---|---|
| Versões / clientes | 5 022 versões para 5 002 clientes |
| Versões por cliente | 1 versão(ões): 4 982 clientes, 2 versão(ões): 20 clientes |
| Versões correntes | 4 992 (clientes com versão corrente: 4 992) |
| Clientes sem versão corrente (apagados na origem) | 10 |
| Períodos de validade sobrepostos | 0 |
| current_flag incoerente com valid_to = 9999-12-31 | 0 |

### fact_bank_transaction (integridade e grão)

| Verificação | Resultado |
|---|---|
| Linhas / transaction_id distintos (grão) | 100 000 / 100 000 |
| Soma de amount | 403 144 552.92 € |
| Factos sem correspondência em dim_time (`date_sk`) | 0 |
| Factos sem correspondência em dim_customer (`customer_sk`) | 0 |
| Factos sem correspondência em dim_agency (`agency_sk`) | 0 |
| Factos sem correspondência em dim_account (`account_sk`) | 0 |
| Factos sem correspondência em dim_transaction_type (`transaction_type_sk`) | 0 |
| Factos ligados a uma versão de cliente fora da validade | 0 |
