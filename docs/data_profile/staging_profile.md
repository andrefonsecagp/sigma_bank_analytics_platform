# Perfil dos dados — staging

Gerado por `src/transformations/profile_staging.py` em 2026-12-14 12:34, sobre a staging da última execução do pipeline.

Execução (`_batch_id`): `20261214T113357750299Z`

## stg.stg_agencies

Linhas: **15** · Chave: `agency_id`

| Coluna | Tipo | Nulos | % nulos | Distintos | Única | Mínimo | Máximo |
|---|---|---:|---:|---:|:-:|---|---|
| `agency_id` | integer | 0 | 0.0% | 15 | sim | 1 | 15 |
| `agency_name` | text | 0 | 0.0% | 15 | sim | Aveiro Comercial | Viseu Interior |
| `district` | text | 0 | 0.0% | 15 | sim | Aveiro | Viseu |
| `region` | text | 0 | 0.0% | 3 | não | Centro | Sul |
| `opening_date` | date | 0 | 0.0% | 15 | sim | 2010-01-15 | 2020-02-20 |

Distribuição dos valores:

- `region`: Centro (6), Norte (5), Sul (4)

## stg.stg_customers

Linhas: **4 992** · Chave: `customer_id`

| Coluna | Tipo | Nulos | % nulos | Distintos | Única | Mínimo | Máximo |
|---|---|---:|---:|---:|:-:|---|---|
| `customer_id` | text | 0 | 0.0% | 4 992 | sim | C000001 | C900002 |
| `name` | text | 0 | 0.0% | 4 628 | não | Adriana Almeida | Yasmin-Yara Miranda |
| `birth_date` | date | 0 | 0.0% | 4 613 | não | 1925-12-23 | 2008-12-12 |
| `district` | text | 0 | 0.0% | 18 | não | Aveiro | Viseu |
| `risk_segment` | text | 0 | 0.0% | 3 | não | Alto | Médio |
| `registration_date` | date | 0 | 0.0% | 1 693 | não | 2021-12-12 | 2026-12-12 |

Distribuição dos valores:

- `district`: Setúbal (310), Vila Real (299), Viseu (298), Bragança (288), Viana do Castelo (287), Santarém (286), Castelo Branco (286), Leiria (282), Portalegre (280), Beja (279), Braga (275), Lisboa (274), Aveiro (274), Guarda (264), Porto (263), Faro (259), Coimbra (259), Évora (229)
- `risk_segment`: Baixo (3045), Médio (1453), Alto (494)

## stg.stg_accounts

Linhas: **10 000** · Chave: `account_id`

| Coluna | Tipo | Nulos | % nulos | Distintos | Única | Mínimo | Máximo |
|---|---|---:|---:|---:|:-:|---|---|
| `account_id` | text | 0 | 0.0% | 10 000 | sim | A000001 | A010000 |
| `customer_id` | text | 0 | 0.0% | 4 296 | não | C000004 | C005000 |
| `agency_id` | integer | 0 | 0.0% | 15 | não | 1 | 15 |
| `account_type` | text | 0 | 0.0% | 2 | não | Corrente | Poupança |
| `opening_date` | date | 0 | 0.0% | 1 543 | não | 2022-01-05 | 2026-12-12 |

Distribuição dos valores:

- `agency_id`: 7 (723), 14 (704), 6 (694), 10 (678), 15 (677), 13 (670), 12 (666), 8 (664), 9 (660), 5 (659), 11 (655), 1 (646), 3 (638), 4 (635), 2 (631)
- `account_type`: Corrente (5051), Poupança (4949)

## stg.stg_transactions

Linhas: **100 000** · Chave: `transaction_id`

| Coluna | Tipo | Nulos | % nulos | Distintos | Única | Mínimo | Máximo |
|---|---|---:|---:|---:|:-:|---|---|
| `transaction_id` | text | 0 | 0.0% | 100 000 | sim | T000001 | T100000 |
| `account_id` | text | 0 | 0.0% | 10 000 | não | A000001 | A010000 |
| `transaction_type` | text | 0 | 0.0% | 3 | não | Depósito | Transferência |
| `amount` | numeric | 0 | 0.0% | 94 479 | não | 10.16 | 9999.93 |
| `transaction_date` | date | 0 | 0.0% | 1 543 | não | 2022-02-25 | 2026-12-12 |

Distribuição dos valores:

- `transaction_type`: Depósito (50294), Transferência (32756), Levantamento (16950)
