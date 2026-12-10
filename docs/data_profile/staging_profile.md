# Perfil dos dados — staging

Gerado por `src/transformations/profile_staging.py` em 2026-12-10 19:52, sobre a staging da última execução do pipeline.

Execução (`_batch_id`): `20261210T195205828106Z`

## stg.stg_agencies

Linhas: **15** · Chave: `agency_id`

| Coluna | Tipo | Nulos | % nulos | Distintos | Única | Mínimo | Máximo |
|---|---|---:|---:|---:|:-:|---|---|
| `agency_id` | integer | 0 | 0.0% | 15 | sim | 1 | 15 |
| `agency_name` | text | 0 | 0.0% | 15 | sim | Aveiro Comercial | Évora Alentejo |
| `district` | text | 0 | 0.0% | 15 | sim | Aveiro | Évora |
| `region` | text | 0 | 0.0% | 3 | não | Centro | Sul |
| `opening_date` | date | 0 | 0.0% | 15 | sim | 2010-01-15 | 2020-02-20 |

Distribuição dos valores:

- `region`: Centro (6), Norte (5), Sul (4)

## stg.stg_customers

Linhas: **5 000** · Chave: `customer_id`

| Coluna | Tipo | Nulos | % nulos | Distintos | Única | Mínimo | Máximo |
|---|---|---:|---:|---:|:-:|---|---|
| `customer_id` | text | 0 | 0.0% | 5 000 | sim | C000001 | C005000 |
| `name` | text | 0 | 0.0% | 4 635 | não | Adriana Amaral | Íris-Ângela Pinheiro |
| `birth_date` | date | 0 | 0.0% | 4 638 | não | 1925-12-13 | 2008-12-05 |
| `district` | text | 0 | 0.0% | 16 | não | Aveiro | Évora |
| `risk_segment` | text | 0 | 0.0% | 3 | não | Alto | Médio |
| `registration_date` | date | 0 | 0.0% | 1 694 | não | 2021-12-07 | 2026-12-07 |

Distribuição dos valores:

- `district`: Setúbal (357), Braga (347), Aveiro (343), Évora (335), Lisboa (320), Santarém (311), Faro (308), Vila Real (307), Castelo Branco (307), BragançaCoimbra (306), Viana do Castelo (299), Portalegre (299), BejaPorto (296), Guarda (294), Leiria (291), Viseu (280)
- `risk_segment`: Baixo (3028), Médio (1474), Alto (498)

## stg.stg_accounts

Linhas: **10 000** · Chave: `account_id`

| Coluna | Tipo | Nulos | % nulos | Distintos | Única | Mínimo | Máximo |
|---|---|---:|---:|---:|:-:|---|---|
| `account_id` | text | 0 | 0.0% | 10 000 | sim | A000001 | A010000 |
| `customer_id` | text | 0 | 0.0% | 4 364 | não | C000001 | C004999 |
| `agency_id` | integer | 0 | 0.0% | 15 | não | 1 | 15 |
| `account_type` | text | 0 | 0.0% | 2 | não | Corrente | Poupança |
| `opening_date` | date | 0 | 0.0% | 1 568 | não | 2021-12-19 | 2026-12-07 |

Distribuição dos valores:

- `agency_id`: 8 (700), 14 (693), 12 (691), 1 (681), 9 (681), 3 (680), 15 (669), 11 (666), 7 (665), 13 (665), 5 (665), 10 (664), 6 (644), 2 (626), 4 (610)
- `account_type`: Corrente (5080), Poupança (4920)

## stg.stg_transactions

Linhas: **100 000** · Chave: `transaction_id`

| Coluna | Tipo | Nulos | % nulos | Distintos | Única | Mínimo | Máximo |
|---|---|---:|---:|---:|:-:|---|---|
| `transaction_id` | text | 0 | 0.0% | 100 000 | sim | T000001 | T100000 |
| `account_id` | text | 0 | 0.0% | 10 000 | não | A000001 | A010000 |
| `transaction_type` | text | 0 | 0.0% | 3 | não | Depósito | Transferência |
| `amount` | numeric | 0 | 0.0% | 94 311 | não | 10.30 | 9999.97 |
| `transaction_date` | date | 0 | 0.0% | 1 551 | não | 2022-01-03 | 2026-12-07 |

Distribuição dos valores:

- `transaction_type`: Depósito (50516), Transferência (32617), Levantamento (16867)
