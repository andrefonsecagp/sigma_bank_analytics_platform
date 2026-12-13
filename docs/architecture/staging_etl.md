# Staging, ETL e dimensões partilhadas (Elemento 2)

Documentação técnica da camada de **staging**, do **pipeline ETL** e das dimensões **Dim_Time**, **Dim_Agency** e **Dim_Customer (SCD Tipo 2)**. Responde às secções 4, 6, 8.1, 8.2 e 8.3 do enunciado, na parte que diz respeito a estes componentes.

Branch: `feature/staging-etl`.

---

## 1. O que este componente faz

```
 Origem (sigma_source)            Data warehouse (sigma_dw)
 Core Banking System              ┌──────────────────────────────────────────────┐
 ┌───────────────┐  extração      │ stg  (substituída em cada execução)          │
 │ agencies      │  completa,     │   stg_agencies, stg_customers,               │
 │ customers     │ ─────────────► │   stg_accounts, stg_transactions             │
 │ accounts      │  só leitura    │            │ validações                      │
 │ transactions  │  (etl_reader)  │            ▼ merge (uma transação)           │
 └───────────────┘                │ gold (persistente)                           │
                                  │   dim_time, dim_agency, dim_customer (SCD2)  │
                                  │   dim_account, dim_transaction_type,         │
                                  │   fact_bank_transaction   ← star schema      │
                                  │ etl.run_log (registo das execuções)          │
                                  └──────────────────────────────────────────────┘
```

| Camada | Responsabilidade (enunciado, secção 4) | Implementação |
|---|---|---|
| Origem | Sistema operacional, acedido só para leitura | BD `sigma_source`, com PK e FK. O pipeline usa o utilizador `etl_reader` (só `SELECT`). |
| Staging | Cópia da origem, sem transformações de negócio, substituída em cada execução | Schema `stg`: `TRUNCATE` + `COPY` das 4 tabelas numa transação. |
| Data warehouse | Star schema persistente com histórico | Schema `gold`: merge (inserir/atualizar/remover), nunca reconstruído. |

**Divisão do trabalho:** Dim_Account, Dim_Transaction_Type e Fact_Bank_Transaction são do star schema (`feature/star-schema`). O pipeline deste branch corre esses ficheiros pela ordem certa, dentro da mesma transação.

---

## 2. Origem

Tabelas carregadas a partir dos CSV do gerador de dados (`data/source`):

| Tabela | Chave primária | Chaves estrangeiras | Linhas (dados atuais) |
|---|---|---|---:|
| `agencies` | `agency_id` | — | 15 |
| `customers` | `customer_id` | — | 5 000 |
| `accounts` | `account_id` | `customer_id` → customers, `agency_id` → agencies | 10 000 |
| `transactions` | `transaction_id` | `account_id` → accounts | 100 000 |

`loans`, `loan_payments` e `digital_events` são geradas mas **não são carregadas**: não fazem parte do star schema escolhido (não há drill-across).

O módulo `src/ingestion/source_db.py` faz o papel da **aplicação do banco**, que é quem escreve na origem:
- `init`: cria as tabelas (`sql/source/00_create_source.sql`) e carrega o estado inicial;
- `apply-snapshot --snapshot N`: aplica um cenário CDC. Compara cada `<tabela>_snapshot_N.csv` com a tabela pela chave primária e aplica DELETE, UPDATE e INSERT numa transação. Se o snapshot violar uma FK (por exemplo, apagar um cliente que ainda tem contas), nada é alterado e é mostrado o motivo.

O **pipeline nunca escreve na origem**.

---

## 3. Staging (schema `stg`)

### 3.1 Regras

1. **Cópia 1:1**: mesmas colunas, nomes, tipos e valores da origem. Não há limpeza, derivação nem regras de negócio.
2. **Extração completa** em cada execução, com colunas explícitas (nunca `SELECT *`): uma coluna nova na origem não muda a staging sem aviso.
3. **Substituída em cada execução**: `TRUNCATE` das 4 tabelas e `COPY`, numa só transação. Se algo falhar, a staging fica como estava (nunca meio carregada).
4. **Colunas técnicas de linhagem**: `_batch_id` (execução que carregou a linha) e `_extracted_at` (momento da extração).
5. **Contagem de controlo**: depois da carga, o número de linhas de cada tabela de staging tem de ser igual ao número de linhas extraídas.
6. Sem FKs na staging: a integridade é **verificada** (secção 4), não imposta.

### 3.2 Dicionário de dados

| Tabela | Coluna | Tipo | Chave | Origem |
|---|---|---|---|---|
| `stg_agencies` | `agency_id` | integer | BK | `agencies.agency_id` |
| | `agency_name` | text | | `agencies.agency_name` |
| | `district` | text | | `agencies.district` |
| | `region` | text | | `agencies.region` |
| | `opening_date` | date | | `agencies.opening_date` |
| `stg_customers` | `customer_id` | text | BK | `customers.customer_id` |
| | `name` | text | | `customers.name` |
| | `birth_date` | date | | `customers.birth_date` |
| | `district` | text | | `customers.district` |
| | `risk_segment` | text | | `customers.risk_segment` |
| | `registration_date` | date | | `customers.registration_date` |
| `stg_accounts` | `account_id` | text | BK | `accounts.account_id` |
| | `customer_id` | text | ref. cliente | `accounts.customer_id` |
| | `agency_id` | integer | ref. agência | `accounts.agency_id` |
| | `account_type` | text | | `accounts.account_type` |
| | `opening_date` | date | | `accounts.opening_date` |
| `stg_transactions` | `transaction_id` | text | BK | `transactions.transaction_id` |
| | `account_id` | text | ref. conta | `transactions.account_id` |
| | `transaction_type` | text | | `transactions.transaction_type` |
| | `amount` | numeric(12,2) | | `transactions.amount` |
| | `transaction_date` | date | | `transactions.transaction_date` |
| todas | `_batch_id` | text | | gerado pelo pipeline |
| todas | `_extracted_at` | timestamptz | | gerado pelo pipeline |

O perfil dos dados (cardinalidade, nulos, unicidade, intervalos, distribuições) é gerado automaticamente em [`docs/data_profile/staging_profile.md`](../data_profile/staging_profile.md).

---

## 4. Validações da staging

`src/transformations/validate_staging.py`. As validações **verificam e registam; não corrigem**. Um problema nos dados corrige-se na origem (no gerador), não se esconde na staging.

| Verificação | Tabelas | Severidade |
|---|---|---|
| Tabela não vazia | todas | **crítica** |
| Chave de negócio não nula | todas | **crítica** |
| Chave de negócio única | todas | **crítica** |
| Colunas obrigatórias não nulas | todas | aviso |
| Movimento → conta existente; conta → cliente e agência existentes | transactions, accounts | aviso |
| Domínios: `risk_segment`, `transaction_type`, `account_type`, distritos portugueses | customers, agencies, accounts, transactions | aviso |
| `amount` > 0 | transactions | aviso |
| Movimento não anterior à abertura da conta; conta não anterior ao registo do cliente | transactions, accounts | aviso |
| Movimento não posterior à data de referência | transactions | aviso |
| Cliente maior de idade no registo | customers | aviso |

**Política:**
- **Crítica**: o pipeline pára antes de tocar no data warehouse. Uma tabela vazia faria o merge apagar todos os factos e fechar todos os clientes. Chaves nulas ou repetidas quebrariam o grão.
- **Aviso**: regista em `etl.run_log` e continua. O merge sabe lidar com o caso (por exemplo, um movimento sem conta não é carregado e o merge de factos emite um `WARNING`).

**Resultado com os dados atuais:** 27 de 29 verificações sem problemas.
- 602 clientes com distrito inválido: `BejaPorto` e `BragançaCoimbra` (falta uma vírgula na lista de distritos do gerador). **Corrigir no gerador.**
- 166 clientes registados antes dos 18 anos. **Rever o gerador.**

---

## 5. Dimensões partilhadas (schema `gold`)

### 5.1 Dim_Time

| | |
|---|---|
| Grão | um dia |
| Surrogate key | `date_sk` (AAAAMMDD, ex.: 20261210) |
| Business key | `full_date` |
| Atributos | `day`, `day_of_week` (ISO), `day_name`, `is_weekend`, `month`, `month_name`, `year_month`, `quarter`, `year` |
| Hierarquia | dia → mês → trimestre → ano |
| Origem | gerada (não vem da origem): de 1 de janeiro do ano do movimento mais antigo até 31 de dezembro do ano seguinte ao mais recente |
| Carga | `20_load_dim_time.sql`: insere só os dias em falta |

### 5.2 Dim_Agency (SCD Tipo 1)

| | |
|---|---|
| Grão | uma agência |
| Surrogate key / business key | `agency_sk` / `agency_id` |
| Atributos (todos Tipo 1) | `agency_name`, `district`, `region`, `opening_date` |
| Hierarquia | agência → distrito → região |
| Remoção na origem | a agência mantém-se (os factos antigos precisam dela) |
| Carga | `21_load_dim_agency.sql`: `INSERT … ON CONFLICT DO UPDATE … WHERE IS DISTINCT FROM` (só escreve se algo mudou) |

### 5.3 Dim_Customer (SCD Tipo 2)

Uma linha por **versão** de cliente.

| Atributo | SCD | Justificação |
|---|---|---|
| `customer_id` | — | business key |
| `district` | **Tipo 2** | a P1 analisa por distrito: o movimento deve contar no distrito onde o cliente vivia na data do movimento |
| `risk_segment` | **Tipo 2** | a P2 analisa por segmento: o movimento deve contar no segmento que o cliente tinha nessa data |
| `name`, `birth_date`, `registration_date` | Tipo 1 | só mudam por correção; o valor antigo não tem interesse analítico |

| Coluna de histórico | Significado |
|---|---|
| `customer_sk` | surrogate key de cada versão; é a que fica guardada no facto |
| `valid_from` | primeiro dia de validade (inclusive) |
| `valid_to` | último dia de validade (inclusive); `9999-12-31` na versão corrente |
| `current_flag` | `TRUE` só na versão corrente; um índice único garante no máximo uma por cliente |

Os intervalos são **fechados e não se sobrepõem**. Cada movimento encontra exatamente uma versão com `transaction_date BETWEEN valid_from AND valid_to`, que é a ligação usada pelo merge da tabela de factos.

**Regras do merge** (`22_merge_dim_customer.sql`, A = data de referência da execução):

| Situação na origem | Ação |
|---|---|
| Cliente novo | Versão 1 com `valid_from = 1900-01-01` (cobre todos os movimentos já existentes) |
| Mudou um atributo Tipo 1 | Substitui em **todas** as versões, sem criar versão nova |
| Mudou `district` ou `risk_segment` | Fecha a corrente (`valid_to = A − 1`, `current_flag = FALSE`) e insere nova versão com `valid_from = A` |
| Segunda mudança no mesmo dia | Corrige a versão criada nesse dia (o grão do histórico é o dia) |
| Desapareceu da origem | Mantém as versões (os factos antigos continuam ligados) e fecha a corrente: o cliente deixa de aparecer em "como é agora" |
| Voltou a aparecer | Nova versão corrente com `valid_from = A` |
| Igual | Nada |

**Proteções** (o merge é cancelado sem escrever nada se):
- `stg.stg_customers` estiver vazia;
- houver `customer_id` repetidos na staging;
- a data de referência for anterior à versão corrente mais recente (não se pode "voltar atrás no tempo").

**Porque `valid_from = A` (a data da execução)?** A origem não regista quando um cliente mudou de segmento. A data em que o pipeline deteta a mudança é a melhor aproximação disponível. Num sistema real, usar-se-ia a data da alteração no sistema operacional (uma coluna `updated_at` ou um log de CDC).

---

## 6. Pipeline (`src/pipeline.py`)

```
python -m src.pipeline [--as-of AAAA-MM-DD]
```

| Passo | O quê | Transação |
|---|---|---|
| 1 | Cria schemas e tabelas em falta (DDL idempotentes; nunca apaga) | própria |
| 2 | Extração completa da origem e substituição da staging | própria (staging inteira ou nada) |
| 3 | Validações; falha crítica → pára | só leitura |
| 4 | Merge: Dim_Time → Dim_Agency → Dim_Customer → Dim_Account → Dim_Transaction_Type → Fact_Bank_Transaction | **uma única** (data warehouse inteiro ou nada) |
| 5 | Registo em `etl.run_log` | própria |

**Contagem das escritas:** no fim do passo 4, ainda dentro da transação, o pipeline lê `pg_stat_xact_user_tables`. É o próprio PostgreSQL que conta as linhas inseridas, atualizadas e apagadas em cada tabela `gold` nessa transação. É esta a evidência de que **uma segunda execução sem alterações na origem não escreve nada** (enunciado, 4.1).

**Data de referência (`--as-of`):** a data em que o pipeline "vê" a origem. Serve de `valid_from` às novas versões SCD2 e permite reproduzir a demonstração com datas fixas. Por omissão, é a data do dia.

`etl.run_log` guarda, por execução: `run_id`, data de referência, início, fim, estado (`running` / `success` / `failed`), linhas por tabela de staging, resultado de cada validação, alterações por tabela `gold` e mensagem de erro.

---

## 7. Linhagem: de onde vem cada tabela do data warehouse

| Tabela `gold` | Staging | Transformação | Ficheiro |
|---|---|---|---|
| `dim_time` | `stg_transactions.transaction_date` (só para o intervalo de datas) | gerada dia a dia | `sql/gold/20_load_dim_time.sql` |
| `dim_agency` | `stg_agencies` | SCD Tipo 1 | `sql/gold/21_load_dim_agency.sql` |
| `dim_customer` | `stg_customers` | SCD Tipo 2 (secção 5.3) | `sql/gold/22_merge_dim_customer.sql` |
| `dim_account` | `stg_accounts` | SCD Tipo 1 | `sql/gold/04_load_dim_account.sql` (star schema) |
| `dim_transaction_type` | `stg_transactions.transaction_type` | valores distintos | `sql/gold/05_load_dim_transaction_type.sql` (star schema) |
| `fact_bank_transaction` | `stg_transactions` + `stg_accounts` | lookup das surrogate keys; cliente pela versão válida na data | `sql/gold/06_merge_fact_bank_transaction.sql` (star schema) |

---

## 8. Execução

### 8.1 Local (sem Docker), com PostgreSQL instalado

```bash
pip install -r requirements.txt
cp .env.example .env          # e ajustar; depois: set -a; source .env; set +a
python -m src.ingestion.source_db init               # origem no estado inicial
python -m src.pipeline --as-of 2026-12-08            # carga inicial
python -m src.pipeline --as-of 2026-12-08            # 2.ª execução: 0 escritas
python -m src.transformations.profile_staging        # perfil dos dados
```

### 8.2 Com Docker

`docker/etl/Dockerfile` (imagem do pipeline) e `docker/etl/docker-compose.example.yml` (proposta de serviços `source-db`, `dw-db` e `etl` para o docker-compose final). **Ainda não testados com Docker.**

```bash
docker compose -f docker/etl/docker-compose.example.yml up -d source-db dw-db
docker compose -f docker/etl/docker-compose.example.yml run --rm etl python -m src.ingestion.source_db init
docker compose -f docker/etl/docker-compose.example.yml run --rm etl python -m src.pipeline --as-of 2026-12-08
```

### 8.3 Teste ponta a ponta com cenário CDC

```bash
python -m tests.test_cdc_scenario --reset    # APAGA e recria a origem e o data warehouse
```

Cenário: carga inicial a 2026-12-08, repetição, alterações na origem a 2026-12-10, nova execução e repetição. As alterações são: 3 clientes de Baixo para Alto (um também muda de distrito), 1 movimento novo de cada um, 1 cliente novo com conta e 2 movimentos, 1 correção de nome, 1 correção de valor, 2 movimentos anulados e 1 cliente encerrado com contas e movimentos.

Resultado (dados atuais, 10/12/2026): **todas as 18 verificações passam.**

| Execução | Escritas no data warehouse |
|---|---|
| 1. carga inicial (2026-12-08) | 117 209 (100 000 factos, 5 000 clientes, 10 000 contas, 2 191 dias, 15 agências, 3 tipos) |
| 2. repetição | **0** |
| 3. alterações (2026-12-10) | dim_customer: 4 inseridas, 5 atualizadas · factos: 5 inseridos, 1 atualizado, 59 apagados |
| 4. repetição | **0** |

"Como era" vs "como é agora" (query `sql/analytics/04_…` do star schema), volume de depósitos e transferências:

| Segmento | Como era | Como é agora | Diferença |
|---|---:|---:|---:|
| Alto | 5 810 348,32 € | 6 002 940,50 € | +192 592,18 € |
| Baixo | 272 693 581,83 € | 272 500 989,65 € | −192 592,18 € |
| Médio | 59 768 142,54 € | 59 768 142,54 € | 0,00 € |

Os 192 592,18 € são os movimentos antigos dos 3 clientes que passaram de Baixo para Alto: em "como era" contam em Baixo, em "como é agora" contam em Alto.

---

## 9. Decisões de arquitetura

| Decisão | Alternativas consideradas | Escolha e compromisso |
|---|---|---|
| Extração | incremental (só o que mudou) | **Completa**: mais simples e permite detetar remoções por comparação. Custo: lê tudo em cada execução, aceitável para ~115 mil linhas. |
| Staging | incremental / acumulada | **Substituída**: exigida pelo enunciado; garante que reflete exatamente a origem. |
| Limpeza de dados | corrigir na staging | **Só validar**: a staging tem de ser fiel. A correção é feita no gerador (origem). |
| Transações | uma por tabela | **Uma para todo o data warehouse**: ou entra tudo ou nada; dimensões e factos nunca ficam desalinhados. |
| Transferência de dados | `to_sql` do pandas | **COPY** do PostgreSQL: muito mais rápido e não infere tipos (usa os do DDL). |
| Tipo 2 no cliente | Tipo 1 em tudo | **Tipo 2 em distrito e segmento**: são os atributos de agrupamento das P1 e P2. |
| Remoção de cliente | apagar da dimensão / só marcar | **Fechar a versão corrente e manter**: os factos históricos continuam ligados e o cliente sai do "como é agora". |
| Acesso à origem | utilizador com escrita | **`etl_reader` só com SELECT**: garante "acedido apenas para leitura". |

---

## 10. Código (enunciado, 8.2)

| Ficheiro | Responsabilidade | Entradas | Saídas | Dependências |
|---|---|---|---|---|
| `src/config.py` | URLs (variáveis de ambiente), contrato das tabelas, ordem dos ficheiros SQL | ambiente | constantes | — |
| `src/db.py` | ligações, execução de ficheiros SQL, avisos do PostgreSQL | URLs, ficheiros SQL | ligações | psycopg2, SQLAlchemy |
| `src/ingestion/source_db.py` | criar/carregar a origem; aplicar snapshots CDC | CSV | tabelas da origem | `sql/source/00_create_source.sql` |
| `src/ingestion/extract_load_staging.py` | extração completa e carga da staging | origem | `stg.*` | pandas |
| `src/transformations/validate_staging.py` | validações técnicas | `stg.*` | lista de resultados | — |
| `src/transformations/profile_staging.py` | perfil dos dados | `stg.*` | `docs/data_profile/staging_profile.md` | — |
| `src/pipeline.py` | orquestração e registo | origem | `stg.*`, `gold.*`, `etl.run_log` | todos os acima e `sql/` |
| `sql/source/00_create_source.sql` | tabelas da origem e utilizador `etl_reader` | — | — | — |
| `sql/staging/00_create_stg.sql` | tabelas de staging | — | — | — |
| `sql/etl/00_create_etl_log.sql` | `etl.run_log` | — | — | — |
| `sql/gold/10_…`, `11_…`, `12_…` | DDL de Dim_Time, Dim_Agency, Dim_Customer | — | — | — |
| `sql/gold/20_…`, `21_…`, `22_…` | carga/merge dessas dimensões | `stg.*`, `sigma.as_of` | `gold.dim_*` | — |
| `tests/test_cdc_scenario.py` | teste ponta a ponta do cenário CDC | CSV | relatório OK/FALHA | todos |

**Tratamento de erros:**
- Qualquer exceção faz rollback da transação em curso: a staging e o data warehouse nunca ficam a meio.
- A execução fica registada como `failed` em `etl.run_log`, com a mensagem de erro, e o pipeline sai com código 1.
- As validações críticas param o pipeline antes do merge. As proteções do merge da Dim_Customer e da tabela de factos cancelam a transação inteira.

---

## 11. Limitações conhecidas

- **Data das alterações SCD2**: a origem não tem a data em que o cliente mudou. Usa-se a data da execução, por isso o grão do histórico é o dia.
- **Escala**: a extração completa passa por memória (pandas). Serve para os volumes do projeto, mas não para milhões de linhas por dia: aí seria preciso extração incremental ou CDC por log.
- **Primeira versão desde 1900-01-01**: um cliente novo fica com a versão 1 válida "desde sempre", para cobrir os movimentos anteriores à primeira carga.
- **Docker**: o Dockerfile e a proposta de docker-compose ainda não foram testados com Docker.
- **Dados de origem**: há distritos inválidos e clientes registados com menos de 18 anos (secção 4). Ficam assinalados pelas validações e são corrigidos no gerador.
- **Snapshot CDC atual** (`customers_snapshot_2.csv`): apaga clientes que ainda têm contas, o que a origem recusa por integridade referencial. Também só altera clientes, por isso não mostra inserções e remoções de factos. O cenário de `tests/test_cdc_scenario.py` serve de modelo para o corrigir.
