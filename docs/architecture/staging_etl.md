# Staging, ETL e dimensões partilhadas

Documentação técnica da camada **Staging**, do **pipeline ETL** e das dimensões **Dim_Time**, **Dim_Agency** e **Dim_Customer (SCD Tipo 2)**.

Este documento descreve a implementação, as regras de transformação, as decisões de arquitetura e os procedimentos de execução e validação destes componentes da Sigma Bank Analytics Platform.

---

## 1. O que este componente faz

A componente Staging e ETL assegura a transferência dos dados do sistema operacional do banco para o Data Warehouse, preparando-os para análise através do modelo dimensional.

```text
 Origem (sigma_source)              Data Warehouse (sigma_dw)
 Core Banking System
 ┌───────────────┐                 ┌──────────────────────────────┐
 │ agencies      │  extração       │ stg (substituída em cada     │
 │ customers     │ ──────────────► │ execução)                    │
 │ accounts      │  completa       │ stg_agencies                 │
 │ transactions  │  só leitura     │ stg_customers                │
 └───────────────┘                 │ stg_accounts                 │
                                   │ stg_transactions             │
                                   │          │                   │
                                   │     Validações               │
                                   │          │                   │
                                   │       Merge                  │
                                   │          ▼                   │
                                   │ gold (persistente)           │
                                   │ dim_time                     │
                                   │ dim_agency                   │
                                   │ dim_customer (SCD2)          │
                                   │ dim_account                  │
                                   │ dim_transaction_type         │
                                   │ fact_bank_transaction        │
                                   │ etl.run_log                  │
                                   └──────────────────────────────┘
```

| Camada         | Responsabilidade                                                    | Implementação                                                                   |
| -------------- | ------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Origem         | Sistema operacional, acedido apenas para leitura pelo pipeline      | Base de dados `sigma_source`, com chaves primárias e estrangeiras.              |
| Staging        | Cópia temporária dos dados de origem, sem transformações de negócio | Schema `stg`, com substituição integral das tabelas em cada execução.           |
| Data Warehouse | Armazenamento dimensional persistente e histórico                   | Schema `gold`, com operações de inserção, atualização e tratamento de remoções. |

A componente integra-se com o trabalho de modelação dimensional: as dimensões `Dim_Account` e `Dim_Transaction_Type`, assim como a tabela de factos `Fact_Bank_Transaction`, são carregadas no mesmo pipeline.

---

## 2. Base de dados de origem

Os dados de origem são carregados a partir dos ficheiros CSV disponibilizados pelo gerador de dados sintéticos, localizados em `data/source/`.

| Tabela         | Chave primária   | Chaves estrangeiras                               | Registos iniciais |
| -------------- | ---------------- | ------------------------------------------------- | ----------------: |
| `agencies`     | `agency_id`      | —                                                 |                15 |
| `customers`    | `customer_id`    | —                                                 |             5 000 |
| `accounts`     | `account_id`     | `customer_id` → customers; `agency_id` → agencies |            10 000 |
| `transactions` | `transaction_id` | `account_id` → accounts                           |           100 000 |

Os ficheiros relativos a `loans`, `loan_payments` e `digital_events` são gerados, mas não são carregados nesta implementação, uma vez que não fazem parte do modelo dimensional selecionado.

### 2.1 Inicialização da origem

O módulo `src/ingestion/source_db.py` simula a aplicação operacional do banco, responsável por escrever na base de dados de origem.

Disponibiliza duas operações:

- `init`: cria as estruturas da origem e carrega os dados iniciais a partir dos CSV.
- `apply-snapshot`: aplica um snapshot à origem, comparando os registos existentes com os dados do snapshot.

A aplicação de snapshots permite simular operações CDC (Change Data Capture):

- `INSERT`: registos novos;
- `UPDATE`: registos existentes cujo conteúdo foi alterado;
- `DELETE`: registos que deixaram de existir no snapshot.

Estas operações são executadas numa única transação. Se uma remoção violar uma chave estrangeira, a transação é revertida e a origem mantém o estado anterior.

**O pipeline ETL não escreve diretamente na base de dados de origem.** Utiliza um utilizador de leitura (`etl_reader`), enquanto as alterações à origem são simuladas separadamente pelo módulo de ingestão.

---

## 3. Staging (schema `stg`)

### 3.1 Regras de implementação

A camada Staging funciona como uma área intermédia entre a origem e o Data Warehouse.

As principais regras são:

1. **Cópia dos dados:** mantém as colunas, nomes, tipos e valores da origem, sem aplicar transformações de negócio.
2. **Extração completa:** em cada execução são extraídas as quatro tabelas utilizadas pelo modelo.
3. **Substituição integral:** as tabelas de staging são substituídas em cada execução através de `TRUNCATE` e `COPY`, dentro de uma transação.
4. **Metadados técnicos:** cada registo contém `_batch_id`, que identifica a execução, e `_extracted_at`, que identifica o momento da extração.
5. **Controlo de contagens:** depois da carga, são verificadas as quantidades de registos carregados.
6. **Validação da integridade:** a staging não impõe chaves estrangeiras; as relações entre tabelas são verificadas na fase de validação.

A substituição da staging é transacional. Se ocorrer uma falha durante a carga, a operação é revertida, evitando deixar as tabelas parcialmente carregadas.

### 3.2 Dicionário de dados

| Tabela             | Coluna              | Tipo          | Chave                 | Origem                          |
| ------------------ | ------------------- | ------------- | --------------------- | ------------------------------- |
| `stg_agencies`     | `agency_id`         | integer       | BK                    | `agencies.agency_id`            |
|                    | `agency_name`       | text          |                       | `agencies.agency_name`          |
|                    | `district`          | text          |                       | `agencies.district`             |
|                    | `region`            | text          |                       | `agencies.region`               |
|                    | `opening_date`      | date          |                       | `agencies.opening_date`         |
| `stg_customers`    | `customer_id`       | text          | BK                    | `customers.customer_id`         |
|                    | `name`              | text          |                       | `customers.name`                |
|                    | `birth_date`        | date          |                       | `customers.birth_date`          |
|                    | `district`          | text          |                       | `customers.district`            |
|                    | `risk_segment`      | text          |                       | `customers.risk_segment`        |
|                    | `registration_date` | date          |                       | `customers.registration_date`   |
| `stg_accounts`     | `account_id`        | text          | BK                    | `accounts.account_id`           |
|                    | `customer_id`       | text          | Referência ao cliente | `accounts.customer_id`          |
|                    | `agency_id`         | integer       | Referência à agência  | `accounts.agency_id`            |
|                    | `account_type`      | text          |                       | `accounts.account_type`         |
|                    | `opening_date`      | date          |                       | `accounts.opening_date`         |
| `stg_transactions` | `transaction_id`    | text          | BK                    | `transactions.transaction_id`   |
|                    | `account_id`        | text          | Referência à conta    | `transactions.account_id`       |
|                    | `transaction_type`  | text          |                       | `transactions.transaction_type` |
|                    | `amount`            | numeric(12,2) |                       | `transactions.amount`           |
|                    | `transaction_date`  | date          |                       | `transactions.transaction_date` |
| Todas              | `_batch_id`         | text          |                       | Gerado pelo pipeline            |
| Todas              | `_extracted_at`     | timestamptz   |                       | Gerado pelo pipeline            |

BK significa Business Key, ou seja, a chave natural proveniente do sistema de origem.

O perfil dos dados, incluindo cardinalidade, valores nulos, unicidade, intervalos e distribuições, é produzido pelo módulo `src/transformations/profile_staging.py` e documentado em `docs/data_profile/staging_profile.md`.

---

## 4. Validações da Staging

As validações são implementadas em `src/transformations/validate_staging.py`.

O objetivo é identificar problemas de qualidade e integridade antes de carregar os dados no Data Warehouse.

As validações identificam problemas, mas não corrigem automaticamente os dados. A correção deve ocorrer na origem ou no gerador de dados, preservando a fidelidade da Staging.

| Verificação                                                                   | Tabelas                                      | Severidade |
| ----------------------------------------------------------------------------- | -------------------------------------------- | ---------- |
| Tabela não vazia                                                              | Todas                                        | Crítica    |
| Chave de negócio não nula                                                     | Todas                                        | Crítica    |
| Chave de negócio única                                                        | Todas                                        | Crítica    |
| Colunas obrigatórias não nulas                                                | Todas                                        | Aviso      |
| Movimento associado a uma conta existente                                     | Transactions                                 | Aviso      |
| Conta associada a cliente e agência existentes                                | Accounts                                     | Aviso      |
| Domínios válidos de segmentos, tipos de transação, tipos de conta e distritos | Customers, agencies, accounts e transactions | Aviso      |
| Valor da transação superior a zero                                            | Transactions                                 | Aviso      |
| Datas coerentes entre movimentos, contas e registos de clientes               | Transactions e accounts                      | Aviso      |
| Movimento não posterior à data de referência                                  | Transactions                                 | Aviso      |
| Cliente maior de idade no momento do registo                                  | Customers                                    | Aviso      |

### 4.1 Política de validação

Existem dois níveis de severidade:

- **Crítica:** interrompe o pipeline antes de qualquer alteração no Data Warehouse. Por exemplo, uma tabela vazia poderia provocar a remoção indevida de factos ou o encerramento de versões de clientes.
- **Aviso:** regista o problema em `etl.run_log`, mas permite a continuação do pipeline.

Os resultados das validações são guardados no registo da execução.

Na execução do cenário CDC testado, foram registados avisos relativos a dados de clientes, incluindo registos de clientes com idade inferior a 18 anos no momento do registo. Estes problemas não provocaram falhas críticas e foram sinalizados pelo sistema.

---

## 5. Dimensões partilhadas (schema `gold`)

### 5.1 Dim_Time

A dimensão temporal permite analisar os movimentos bancários ao longo do tempo.

| Característica | Implementação                                                                                          |
| -------------- | ------------------------------------------------------------------------------------------------------ |
| Grão           | Um registo por dia                                                                                     |
| Surrogate Key  | `date_sk`                                                                                              |
| Business Key   | `full_date`                                                                                            |
| Atributos      | `day`, `day_of_week`, `day_name`, `is_weekend`, `month`, `month_name`, `year_month`, `quarter`, `year` |
| Hierarquia     | Dia → Mês → Trimestre → Ano                                                                            |
| Origem         | Gerada a partir do intervalo temporal dos movimentos                                                   |
| Carregamento   | `sql/gold/20_load_dim_time.sql`                                                                        |

A chave substituta `date_sk` utiliza o formato AAAAMMDD. Por exemplo, a data 13 de dezembro de 2026 corresponde a `20261213`.

A dimensão é carregada de forma idempotente, inserindo apenas os dias em falta.

### 5.2 Dim_Agency (SCD Tipo 1)

A dimensão das agências representa as unidades bancárias.

| Característica | Implementação                                       |
| -------------- | --------------------------------------------------- |
| Grão           | Uma agência                                         |
| Surrogate Key  | `agency_sk`                                         |
| Business Key   | `agency_id`                                         |
| Atributos      | `agency_name`, `district`, `region`, `opening_date` |
| Hierarquia     | Agência → Distrito → Região                         |
| Tipo SCD       | Tipo 1                                              |
| Carregamento   | `sql/gold/21_load_dim_agency.sql`                   |

A dimensão utiliza SCD Tipo 1. Quando um atributo é alterado, o valor anterior é substituído pelo novo, sem manter versões históricas.

A carga utiliza `INSERT ... ON CONFLICT DO UPDATE` e a comparação `IS DISTINCT FROM`, evitando atualizações desnecessárias quando os valores não sofreram alterações.

As agências não são removidas da dimensão quando desaparecem da origem, permitindo preservar as referências dos factos históricos.

### 5.3 Dim_Customer (SCD Tipo 2)

A dimensão de clientes utiliza Slowly Changing Dimension Tipo 2 para preservar o histórico das alterações dos atributos relevantes para a análise.

Cada cliente pode ter várias versões na dimensão, sendo cada versão identificada por uma surrogate key diferente.

#### Atributos e estratégia SCD

| Atributo            | Estratégia   | Justificação                                                                               |
| ------------------- | ------------ | ------------------------------------------------------------------------------------------ |
| `customer_id`       | Business Key | Identifica o cliente no sistema de origem.                                                 |
| `district`          | SCD Tipo 2   | Permite analisar os movimentos de acordo com o distrito do cliente na data da transação.   |
| `risk_segment`      | SCD Tipo 2   | Permite analisar os movimentos segundo o segmento de risco existente na data da transação. |
| `name`              | SCD Tipo 1   | Correções do nome substituem o valor existente.                                            |
| `birth_date`        | SCD Tipo 1   | Correções da data de nascimento substituem o valor existente.                              |
| `registration_date` | SCD Tipo 1   | Correções da data de registo substituem o valor existente.                                 |

#### Atributos de controlo histórico

| Coluna         | Significado                                                    |
| -------------- | -------------------------------------------------------------- |
| `customer_sk`  | Surrogate key que identifica uma versão específica do cliente. |
| `valid_from`   | Primeiro dia de validade da versão, inclusive.                 |
| `valid_to`     | Último dia de validade da versão, inclusive.                   |
| `current_flag` | Indica se a versão corresponde à versão corrente do cliente.   |

A versão corrente utiliza a data `9999-12-31` em `valid_to` e apresenta `current_flag = TRUE`.

Os intervalos de validade são fechados e não se sobrepõem. Assim, cada movimento é associado à versão do cliente válida na data da transação, através da condição:

```sql
transaction_date BETWEEN valid_from AND valid_to
```

#### Regras de carregamento SCD Tipo 2

A implementação encontra-se em `sql/gold/22_merge_dim_customer.sql`.

Considerando `A` como a data de referência da execução:

| Situação                                  | Comportamento                                                                                       |
| ----------------------------------------- | --------------------------------------------------------------------------------------------------- |
| Cliente novo                              | É criada uma primeira versão com `valid_from = 1900-01-01`.                                         |
| Alteração de atributo Tipo 1              | O valor é atualizado em todas as versões do cliente.                                                |
| Alteração de `district` ou `risk_segment` | A versão corrente é fechada com `valid_to = A - 1` e é criada uma nova versão com `valid_from = A`. |
| Segunda alteração no mesmo dia            | A versão criada nesse dia é corrigida, mantendo o grão diário do histórico.                         |
| Cliente removido da origem                | A versão corrente é fechada, preservando as versões anteriores e as ligações aos factos.            |
| Cliente que regressa à origem             | É criada uma nova versão corrente com `valid_from = A`.                                             |
| Sem alterações                            | Não é efetuada qualquer escrita.                                                                    |

#### Proteções do merge

O merge da dimensão é cancelado se:

- A tabela `stg.stg_customers` estiver vazia.
- Existirem `customer_id` repetidos na Staging.
- A data de referência for anterior à data da versão corrente mais recente.

A utilização da data de referência da execução como início de validade resulta de uma limitação da origem: não existe um registo temporal da data efetiva em que os atributos do cliente foram alterados.

Num sistema real, seria preferível utilizar um atributo `updated_at` ou um mecanismo de CDC baseado no registo efetivo das alterações.

---

## 6. Pipeline ETL (`src/pipeline.py`)

O pipeline é responsável por coordenar a extração, a carga da Staging, as validações e o carregamento do Data Warehouse.

A execução pode receber uma data de referência através do argumento `--as-of`.

```bash
python -m src.pipeline --as-of 2026-12-13
```

### 6.1 Etapas do pipeline

| Etapa | Operação                                                                | Transação           |
| ----- | ----------------------------------------------------------------------- | ------------------- |
| 1     | Criação dos schemas e das tabelas em falta, através de DDL idempotentes | Própria             |
| 2     | Extração completa da origem e substituição da Staging                   | Uma transação       |
| 3     | Validações técnicas dos dados da Staging                                | Leitura             |
| 4     | Merge das dimensões e da tabela de factos                               | Uma única transação |
| 5     | Registo do resultado da execução em `etl.run_log`                       | Própria             |

A ordem de carregamento do Data Warehouse é:

1. `Dim_Time`
2. `Dim_Agency`
3. `Dim_Customer`
4. `Dim_Account`
5. `Dim_Transaction_Type`
6. `Fact_Bank_Transaction`

A ordem garante que as dimensões são carregadas antes da tabela de factos, permitindo resolver corretamente as surrogate keys.

### 6.2 Idempotência

O pipeline foi desenvolvido para ser idempotente.

Isto significa que, quando é executado novamente sem alterações na origem, não deve introduzir alterações desnecessárias no Data Warehouse.

A implementação utiliza as operações de merge e mecanismos de comparação dos valores existentes para evitar escritas desnecessárias.

No final da transação de carregamento, o pipeline consulta `pg_stat_xact_user_tables`, permitindo obter as contagens de registos inseridos, atualizados e apagados em cada tabela do schema `gold`.

Uma execução repetida sem alterações deve apresentar zero escritas no Data Warehouse.

### 6.3 Data de referência

O argumento `--as-of` representa a data em que o pipeline observa o estado da origem.

É utilizado no carregamento da dimensão `Dim_Customer` para determinar a validade das novas versões SCD Tipo 2.

A possibilidade de definir explicitamente esta data permite reproduzir cenários de alterações históricas.

### 6.4 Registo das execuções

A tabela `etl.run_log` mantém o histórico das execuções do pipeline.

São registados:

- `run_id`: identificador da execução;
- `as_of_date`: data de referência;
- `started_at` e `finished_at`: início e fim;
- `status`: estado da execução (`running`, `success` ou `failed`);
- `staging_rows`: contagem de registos carregados na Staging;
- `validation`: resultados das validações;
- `dw_changes`: alterações realizadas nas tabelas do Data Warehouse;
- `error_message`: informação sobre eventuais erros.

---

## 7. Linhagem dos dados

A tabela seguinte identifica a origem e as transformações utilizadas para construir cada tabela do Data Warehouse.

| Tabela `gold`           | Fonte Staging                       | Transformação                                                          | Ficheiro                                      |
| ----------------------- | ----------------------------------- | ---------------------------------------------------------------------- | --------------------------------------------- |
| `dim_time`              | `stg_transactions.transaction_date` | Geração do calendário                                                  | `sql/gold/20_load_dim_time.sql`               |
| `dim_agency`            | `stg_agencies`                      | SCD Tipo 1                                                             | `sql/gold/21_load_dim_agency.sql`             |
| `dim_customer`          | `stg_customers`                     | SCD Tipo 2                                                             | `sql/gold/22_merge_dim_customer.sql`          |
| `dim_account`           | `stg_accounts`                      | SCD Tipo 1                                                             | `sql/gold/04_load_dim_account.sql`            |
| `dim_transaction_type`  | `stg_transactions.transaction_type` | Identificação dos tipos distintos                                      | `sql/gold/05_load_dim_transaction_type.sql`   |
| `fact_bank_transaction` | `stg_transactions` e `stg_accounts` | Resolução das surrogate keys e associação à versão temporal do cliente | `sql/gold/06_merge_fact_bank_transaction.sql` |

A tabela de factos utiliza as surrogate keys das dimensões para manter as relações do modelo dimensional.

No caso da dimensão de clientes, a associação é feita com base na versão válida na data do movimento, preservando a perspetiva histórica.

---

## 8. Execução e validação

A execução dos componentes do projeto é feita através do Docker Compose definido na raiz do repositório.

O ambiente inclui os seguintes serviços:

- `source-db`: base de dados operacional;
- `dw-db`: base de dados do Data Warehouse;
- `etl`: execução da inicialização da origem, ingestão e pipeline ETL;
- `tools`: execução dos geradores de snapshots e dos módulos de analytics.

O serviço `etl` e o serviço `tools` são executados através de profiles do Docker Compose.

### 8.1 Pré-requisitos

- Docker;
- Docker Compose, incluído no Docker Desktop.

Não é necessária uma instalação local de Python nem das dependências Python do projeto para executar os processos ETL, os geradores de snapshots ou os módulos de analytics.

Todos os comandos seguintes devem ser executados a partir da raiz do repositório.

### 8.2 Construção das imagens

```bash
docker compose --profile etl --profile tools build
```

Este comando constrói as imagens necessárias para os serviços `etl` e `tools`, utilizando o Dockerfile localizado em `docker/etl/Dockerfile`.

### 8.3 Inicialização das bases de dados

```bash
docker compose up -d source-db dw-db
```

Para verificar o estado dos serviços:

```bash
docker compose ps
```

As bases de dados devem apresentar o estado `healthy` antes da execução dos passos seguintes.

### 8.4 Inicialização da origem

```bash
docker compose --profile etl run --rm etl python -m src.ingestion.source_db init
```

Esta operação cria as estruturas da base de dados de origem e carrega os dados iniciais a partir de `data/source/`.

**Nota:** a operação `init` reinicializa os dados das tabelas de origem. Deve ser utilizada apenas quando se pretende carregar novamente o estado inicial.

### 8.5 Execução do pipeline ETL

```bash
docker compose --profile etl run --rm etl python -m src.pipeline --as-of 2026-12-13
```

O pipeline executa a extração da origem, a substituição da Staging, as validações e o merge no Data Warehouse.

A data de referência pode ser alterada de acordo com o cenário que se pretende demonstrar.

### 8.6 Demonstração CDC e SCD Tipo 2

O projeto disponibiliza um cenário reproduzível de alterações na origem através de snapshots.

A geração dos snapshots é realizada pelo serviço `tools`.

**1. Gerar os snapshots**

```bash
docker compose --profile tools run --rm tools python generators/generate_snapshots.py
```

O gerador cria os ficheiros `customers_snapshot_1.csv` e `customers_snapshot_2.csv`.

O segundo snapshot simula:

- 20 clientes alterados;
- 10 clientes removidos, selecionados entre clientes sem contas associadas;
- 2 novos clientes.

**2. Aplicar o snapshot à origem**

```bash
docker compose --profile etl run --rm etl python -m src.ingestion.source_db apply-snapshot --snapshot 2
```

A aplicação do snapshot compara os dados existentes na origem com os dados do snapshot e executa as operações de inserção, atualização e remoção.

**3. Executar novamente o pipeline**

```bash
docker compose --profile etl run --rm etl python -m src.pipeline --as-of 2026-12-13
```

O pipeline identifica as alterações na origem e atualiza o Data Warehouse.

As alterações nos atributos `district` e `risk_segment` originam novas versões dos clientes na dimensão `Dim_Customer`, preservando o histórico anterior.

Os clientes removidos deixam de ter uma versão corrente, mas as versões históricas são preservadas.

**4. Verificar a idempotência**

Executar novamente o pipeline sem aplicar novos snapshots:

```bash
docker compose --profile etl run --rm etl python -m src.pipeline --as-of 2026-12-13
```

Esta execução permite confirmar que, sem novas alterações na origem, o Data Warehouse não recebe escritas desnecessárias.

### 8.7 Geração dos KPIs e visualizações

Os KPIs e os gráficos são gerados pelo módulo `src.analytics.kpis`, através do serviço `tools`.

```bash
docker compose --profile tools run --rm tools python -m src.analytics.kpis
```

Os resultados são disponibilizados nos seguintes ficheiros:

- `docs/analytics/resultados_kpis.md`
- `docs/figures/p1_faixa_etaria.png`
- `docs/figures/p2_segmento_risco.png`
- `docs/figures/p3_evolucao_mensal.png`
- `docs/figures/scd2_como_era_como_e_agora.png`

A visualização `scd2_como_era_como_e_agora.png` permite comparar os resultados históricos com a classificação atual dos clientes, demonstrando o efeito da estratégia SCD Tipo 2.

---

## 9. Decisões de arquitetura

As decisões de arquitetura procuram equilibrar simplicidade, integridade dos dados, preservação histórica e adequação aos volumes utilizados no projeto.

| Decisão                | Alternativas consideradas                        | Escolha e compromisso                                                                                                                                    |
| ---------------------- | ------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Extração               | Incremental ou completa                          | Extração completa, por ser mais simples e permitir identificar remoções através da comparação dos dados. Implica ler todos os registos em cada execução. |
| Staging                | Incremental ou substituída                       | Substituição integral, garantindo que a Staging representa o estado atual da origem.                                                                     |
| Limpeza de dados       | Corrigir na Staging ou validar                   | Apenas validar na Staging. A correção deve ocorrer na origem, evitando alterar silenciosamente os dados recebidos.                                       |
| Transações do DW       | Uma transação por tabela ou uma transação global | Uma única transação para o merge do Data Warehouse, garantindo consistência entre dimensões e factos.                                                    |
| Transferência de dados | `to_sql` do pandas ou `COPY`                     | Utilização de `COPY` do PostgreSQL, reduzindo o custo de carregamento e utilizando os tipos definidos nas tabelas.                                       |
| Histórico de clientes  | SCD Tipo 1 ou Tipo 2                             | SCD Tipo 2 em distrito e segmento de risco, permitindo análises históricas.                                                                              |
| Remoção de clientes    | Apagar a dimensão ou preservar histórico         | Fechar a versão corrente e manter as versões anteriores, preservando as referências dos factos.                                                          |
| Acesso à origem        | Utilizador com permissões de escrita ou leitura  | Utilizador `etl_reader`, limitado a operações de leitura pelo pipeline.                                                                                  |

---

## 10. Componentes de código

Esta secção identifica os principais ficheiros responsáveis pela implementação da Staging, do pipeline e das dimensões partilhadas.

| Ficheiro                                    | Responsabilidade                                                         | Entradas                     | Saídas                                  | Dependências                      |
| ------------------------------------------- | ------------------------------------------------------------------------ | ---------------------------- | --------------------------------------- | --------------------------------- |
| `src/config.py`                             | Configuração das ligações, tabelas e ordem de execução dos ficheiros SQL | Variáveis de ambiente        | Configurações e constantes              | —                                 |
| `src/db.py`                                 | Gestão das ligações à base de dados e execução de SQL                    | URLs e ficheiros SQL         | Ligações e operações SQL                | psycopg2, SQLAlchemy              |
| `src/ingestion/source_db.py`                | Inicialização da origem e aplicação dos snapshots CDC                    | CSV de origem e snapshots    | Tabelas da origem                       | `sql/source/00_create_source.sql` |
| `src/ingestion/extract_load_staging.py`     | Extração completa e carregamento da Staging                              | Base de dados de origem      | Tabelas `stg.*`                         | pandas                            |
| `src/transformations/validate_staging.py`   | Validação técnica dos dados                                              | Tabelas `stg.*`              | Resultados das validações               | —                                 |
| `src/transformations/profile_staging.py`    | Análise estatística e perfil dos dados                                   | Tabelas `stg.*`              | `docs/data_profile/staging_profile.md`  | —                                 |
| `src/pipeline.py`                           | Orquestração do processo ETL e registo das execuções                     | Origem e configuração        | Staging, Data Warehouse e `etl.run_log` | Componentes anteriores e SQL      |
| `sql/source/00_create_source.sql`           | Criação das tabelas da origem e utilizador de leitura                    | —                            | Estrutura da origem                     | PostgreSQL                        |
| `sql/staging/00_create_stg.sql`             | Criação das tabelas de Staging                                           | —                            | Estrutura `stg`                         | PostgreSQL                        |
| `sql/etl/00_create_etl_log.sql`             | Criação do registo de execuções                                          | —                            | `etl.run_log`                           | PostgreSQL                        |
| `sql/gold/10_*.sql`, `11_*.sql`, `12_*.sql` | Criação das dimensões partilhadas                                        | —                            | Estrutura das dimensões                 | PostgreSQL                        |
| `sql/gold/20_*.sql`, `21_*.sql`, `22_*.sql` | Carregamento e merge das dimensões partilhadas                           | Staging e data de referência | Dimensões no schema `gold`              | PostgreSQL                        |

### 10.1 Tratamento de erros

O pipeline inclui mecanismos de tratamento de erros e controlo transacional:

- Se ocorrer uma exceção durante uma transação, é executado rollback.
- As validações críticas interrompem o processo antes do merge no Data Warehouse.
- As proteções existentes nos merges das dimensões e da tabela de factos impedem carregamentos inconsistentes.
- As execuções falhadas são registadas em `etl.run_log`, incluindo a mensagem de erro.
- O processo termina com código de saída 1 quando ocorre uma falha.

---

## 11. Limitações conhecidas

Apesar de cumprir os objetivos definidos para o projeto, existem algumas limitações que devem ser consideradas.

- **Data efetiva das alterações SCD Tipo 2:** a origem não regista a data em que os atributos dos clientes foram efetivamente alterados. O pipeline utiliza a data de referência da execução, pelo que o histórico tem granularidade diária.
- **Extração completa:** a extração utiliza pandas e carrega os dados em memória. É adequada aos volumes do projeto, mas poderá exigir uma estratégia incremental para volumes significativamente superiores.
- **Primeira versão dos clientes:** a primeira versão é criada com `valid_from = 1900-01-01`, permitindo associar movimentos anteriores à primeira carga.
- **CDC baseado em snapshots:** as alterações são simuladas através da comparação de snapshots, não existindo captura contínua de alterações em tempo real.
- **Dados sintéticos:** os dados são gerados artificialmente e podem conter problemas de qualidade identificados pelas validações.
- **Escalabilidade:** a solução foi desenvolvida para os volumes e objetivos académicos do projeto. Num ambiente bancário real seriam necessários mecanismos adicionais de monitorização, segurança, escalabilidade e gestão de alterações.

---

## 12. Conclusão

A implementação da camada Staging e do pipeline ETL permite integrar os dados operacionais do banco num Data Warehouse dimensional, mantendo a separação entre a origem, a preparação dos dados e a camada analítica.

A utilização de extração completa, validações técnicas, transações, mecanismos de merge e controlo de idempotência assegura um processo de carregamento consistente e reproduzível.

A implementação de SCD Tipo 2 na dimensão de clientes permite preservar o histórico dos atributos relevantes para a análise, possibilitando comparar a classificação dos clientes no momento dos movimentos com a sua classificação atual.

A integração com Docker Compose permite executar os componentes sem exigir uma instalação local de Python e respetivas dependências, facilitando a reprodução e demonstração do projeto.
