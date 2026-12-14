# Sigma Bank Analytics Platform

Plataforma de Data Engineering desenvolvida no âmbito da unidade curricular **Data Architecture & Engineering**. O projeto implementa um Data Warehouse dimensional para apoiar a análise de movimentos bancários e responder a questões de negócio através de KPIs e visualizações.

## Objetivo

Construir uma solução reproduzível que integre:

- Dados operacionais sintéticos;
- Uma camada de Staging;
- Um Data Warehouse dimensional baseado num star schema;
- Um pipeline ETL com operações de insert, update e delete;
- Histórico de alterações através de Slowly Changing Dimensions (SCD) Tipo 2;
- Consultas analíticas, KPIs e gráficos;
- Análise da qualidade dos dados através de Data Profiling;
- Infraestrutura executada com Docker Compose.

## Arquitetura

A solução segue o fluxo:

```text
Dados de origem
      |
      v
PostgreSQL — Source
      |
      v
Pipeline ETL
      |
      v
Staging — PostgreSQL Data Warehouse
      |
      v
Data Warehouse — Gold
      |
      v
Consultas SQL, KPIs e visualizações
```

- **Source:** base de dados operacional com os dados de origem.
- **Staging:** cópia dos dados extraídos da origem, substituída em cada execução.
- **Gold:** modelo dimensional persistente, com dimensões, factos e histórico SCD Tipo 2.
- **ETL:** extrai os dados, valida-os e integra as alterações no Data Warehouse através de operações de merge.
- **Data Profiling:** analisa a estrutura, distribuição e qualidade dos dados nas camadas Staging e Gold.

Os serviços PostgreSQL, ETL e Tools são definidos no `docker-compose.yml`. O serviço `etl` executa o pipeline de integração de dados, enquanto o serviço `tools` disponibiliza os geradores de snapshots, as ferramentas de Data Profiling e os módulos de análise de KPIs e visualizações.

## Modelo dimensional e histórico

O Data Warehouse utiliza um **star schema** centrado no processo de negócio de movimentos bancários.

A tabela de factos `gold.fact_bank_transaction` relaciona-se com as dimensões:

- `gold.dim_time`
- `gold.dim_customer`
- `gold.dim_agency`
- `gold.dim_account`
- `gold.dim_transaction_type`

A dimensão `gold.dim_customer` implementa SCD Tipo 2 para preservar o histórico de atributos do cliente. As colunas `valid_from`, `valid_to` e `current_flag` identificam o período de validade e a versão corrente de cada registo.

## Tecnologias

- Python
- PostgreSQL
- SQL
- Docker
- Docker Compose
- Pandas e Matplotlib para análise e visualização

## Estrutura do Projeto

```text
sigma_bank_analytics_platform/
│
├── data/                              # Dados utilizados pelo projeto
│   ├── snapshots/                     # Snapshots para demonstrar cenários CDC
│   │   ├── customers_snapshot_1.csv    # Estado inicial dos clientes
│   │   └── customers_snapshot_2.csv    # Snapshot com inserções, alterações e remoções
│   └── source/                         # Datasets sintéticos de origem
│       ├── accounts.csv                # Dados das contas bancárias
│       ├── agencies.csv                # Dados das agências bancárias
│       ├── customers.csv                # Dados dos clientes
│       ├── digital_events.csv           # Eventos dos canais digitais
│       ├── loan_payments.csv            # Pagamentos de empréstimos
│       ├── loans.csv                    # Dados dos empréstimos
│       └── transactions.csv             # Transações bancárias
│
├── docker/                            # Configurações Docker adicionais
│   ├── dev/                           # Ambiente de desenvolvimento
│   │   └── docker-compose.yml         # Serviços para desenvolvimento
│   └── etl/                           # Configuração dos containers ETL e Tools
│       └── Dockerfile                 # Imagem Docker partilhada pelos serviços ETL e Tools
│
├── docker-compose.yml                 # Orquestração dos serviços PostgreSQL, ETL e Tools
│
├── docs/                              # Documentação e resultados do projeto
│   ├── analytics/                     # Documentação e resultados dos KPIs
│   │   ├── kpis.md                    # Definição e descrição dos KPIs
│   │   └── resultados_kpis.md         # Resultados da análise dos KPIs
│   ├── architecture/                  # Documentação da arquitetura
│   │   └── staging_etl.md             # Arquitetura e processo de Staging e ETL
│   ├── data_profile/                  # Perfil e qualidade dos dados
│   │   ├── staging_profile.md         # Perfil dos dados na camada Staging
│   │   └── gold_profile.md            # Perfil dos dados na camada Gold
│   ├── dimensional_model/             # Documentação do modelo dimensional
│   │   ├── er_diagrams.md             # Diagramas do modelo de dados
│   │   └── fact_bank_transaction.md   # Documentação da tabela de factos
│   ├── figures/                       # Visualizações dos KPIs e do histórico SCD Tipo 2
│   │   ├── p1_faixa_etaria.png
│   │   ├── p2_segmento_risco.png
│   │   ├── p3_evolucao_mensal.png
│   │   └── scd2_como_era_como_e_agora.png
│
├── generators/                        # Scripts de geração de dados sintéticos
│   ├── generate_accounts.py           # Gera contas bancárias
│   ├── generate_agencies.py           # Gera agências bancárias
│   ├── generate_all.py                # Executa todos os geradores
│   ├── generate_customers.py          # Gera clientes
│   ├── generate_digital_events.py     # Gera eventos digitais
│   ├── generate_loan_payments.py      # Gera pagamentos de empréstimos
│   ├── generate_loans.py              # Gera empréstimos
│   ├── generate_snapshots.py          # Gera snapshots para cenários CDC
│   └── generate_transactions.py       # Gera transações bancárias
│
├── sql/                               # Scripts SQL de criação, transformação e análise
│   ├── analytics/                     # Consultas analíticas e KPIs
│   ├── etl/                           # Scripts de suporte ao processo ETL
│   ├── gold/                          # Modelo dimensional e operações de carga
│   ├── source/                        # Estrutura da base de dados de origem
│   └── staging/                       # Estrutura da camada Staging
│
├── src/                               # Código-fonte da aplicação
│   ├── analytics/                     # Processamento e visualização de KPIs
│   │   └── kpis.py                    # Gera resultados e gráficos dos KPIs
│   ├── ingestion/                     # Ingestão e carregamento de dados
│   │   ├── extract_load_staging.py    # Extrai dados da origem e carrega para Staging
│   │   └── source_db.py               # Inicializa e gere a base de dados de origem
│   ├── transformations/               # Perfil e validação dos dados
│   │   ├── profile_staging.py         # Analisa o perfil dos dados em Staging
│   │   ├── profile_gold.py            # Analisa o perfil dos dados em Gold
│   │   └── validate_staging.py        # Executa validações de qualidade dos dados
│   ├── config.py                      # Configuração e variáveis de ambiente
│   ├── db.py                          # Ligação e operações com as bases de dados
│   └── pipeline.py                    # Orquestra a execução do pipeline ETL
│
├── tests/                             # Testes do projeto
│   ├── test_cdc_scenario.py           # Testes dos cenários CDC e SCD Tipo 2
│   └── test_kpis.py                   # Testes relacionados com os KPIs
│
├── requirements.txt                   # Dependências Python
└── README.md                          # Documentação principal do projeto
```

## Pré-requisitos

- Docker
- Docker Compose (incluído no Docker Desktop)

Não é necessário instalar Python nem as dependências do projeto na máquina local. A execução do pipeline ETL, dos geradores de snapshots, das ferramentas de Data Profiling e do módulo de analytics é feita através dos containers Docker.

A configuração de desenvolvimento encontra-se no `.env.example`. Para criar a configuração local:

```bash
cp .env.example .env
```

Revê os valores de ligação à base de dados caso pretendas executar componentes fora do Docker.

## Instalação e execução

Todos os comandos seguintes devem ser executados a partir da raiz do repositório.

### 1. Construir as imagens Docker

Antes de executar os componentes ETL e Tools, construir as respetivas imagens Docker:

```bash
docker compose build etl tools
```

Os serviços `etl` e `tools` utilizam o mesmo Dockerfile (`docker/etl/Dockerfile`), sendo construídos como imagens independentes. Esta etapa garante que ambos incluem a versão atualizada do código-fonte e as dependências necessárias à sua execução.

Esta operação deve ser repetida sempre que existirem alterações ao código-fonte ou às dependências incluídas nas imagens.

### 2. Iniciar as bases de dados

```bash
docker compose up -d source-db dw-db
```

Aguardar que os dois serviços estejam saudáveis. O estado pode ser consultado com:

```bash
docker compose ps
```

### 3. Inicializar a base de dados de origem

O comando seguinte cria/prepara as estruturas da origem e carrega os CSV existentes em `data/source/`:

```bash
docker compose --profile etl run --rm etl python -m src.ingestion.source_db init
```

**Atenção:** a operação `init` reinicializa os dados das tabelas de origem. Executá-la apenas quando se pretende carregar novamente o estado inicial.

### 4. Executar o pipeline ETL

```bash
docker compose --profile etl run --rm etl python -m src.pipeline --as-of 2026-12-13
```

O pipeline:

1. Prepara as estruturas necessárias nas camadas Staging, Gold e ETL;
2. Extrai os dados da origem e carrega a Staging;
3. Executa validações de qualidade dos dados;
4. Integra as alterações nas dimensões e na tabela de factos;
5. Regista o resultado da execução.

A data de referência deve ser ajustada quando necessário.

## Data Profiling e qualidade dos dados

O projeto inclui scripts de Data Profiling para analisar a estrutura, distribuição e qualidade dos dados nas camadas Staging e Gold.

### 1. Perfil da Staging

```bash
docker compose --profile tools run --rm tools python -m src.transformations.profile_staging
```

O script analisa as tabelas da Staging e gera o relatório:

- `docs/data_profile/staging_profile.md`

### 2. Perfil da Gold

```bash
docker compose --profile tools run --rm tools python -m src.transformations.profile_gold
```

O script analisa as seis tabelas do modelo dimensional, incluindo:

- Tipos de dados, valores nulos e valores distintos;
- Distribuição dos valores em colunas com baixa cardinalidade;
- Histórico e consistência das versões SCD Tipo 2 da dimensão `dim_customer`;
- Integridade das chaves estrangeiras da tabela de factos;
- Correspondência entre a data dos movimentos e a validade das versões dos clientes.

O resultado é guardado em:

- `docs/data_profile/gold_profile.md`

Os dois scripts devem ser executados novamente depois de alterações aos dados, de modo a manter os perfis atualizados.

## Demonstração CDC e SCD Tipo 2

O projeto inclui um cenário de alterações na origem através de snapshots de clientes, permitindo demonstrar operações de inserção, atualização e remoção, bem como a preservação do histórico através de SCD Tipo 2.

### 1. Gerar os snapshots

A geração dos snapshots é executada através do serviço `tools`:

```bash
docker compose --profile tools run --rm tools python generators/generate_snapshots.py
```

O gerador cria `customers_snapshot_1.csv` e `customers_snapshot_2.csv`.

O segundo snapshot simula:

- 20 clientes alterados;
- 10 clientes removidos, selecionados entre clientes sem contas associadas;
- 2 novos clientes.

### 2. Aplicar o snapshot 2 à origem

```bash
docker compose --profile etl run --rm etl python -m src.ingestion.source_db apply-snapshot --snapshot 2
```

Este comando aplica as alterações do segundo snapshot à base de dados de origem.

### 3. Executar novamente o pipeline

```bash
docker compose --profile etl run --rm etl python -m src.pipeline --as-of 2026-12-13
```

O merge integra as alterações no Data Warehouse. As alterações aos atributos SCD Tipo 2 fecham a versão anterior e criam uma nova; as remoções são tratadas preservando o histórico dimensional.

Uma execução repetida sem novas alterações deve produzir zero escritas no Data Warehouse, demonstrando a idempotência do pipeline.

### 4. Atualizar o Data Profiling

Depois da aplicação do cenário CDC, os perfis das duas camadas devem ser novamente gerados:

```bash
docker compose --profile tools run --rm tools python -m src.transformations.profile_staging
```

```bash
docker compose --profile tools run --rm tools python -m src.transformations.profile_gold
```

Desta forma, os relatórios de qualidade refletem o estado atualizado dos dados.

## KPIs e visualizações

Os KPIs são calculados a partir de views do schema `analytics`. A geração do relatório e dos gráficos é executada através do serviço `tools`:

```bash
docker compose --profile tools run --rm tools python -m src.analytics.kpis
```

Resultados gerados:

- `docs/analytics/resultados_kpis.md`
- `docs/figures/p1_faixa_etaria.png`
- `docs/figures/p2_segmento_risco.png`
- `docs/figures/p3_evolucao_mensal.png`
- `docs/figures/scd2_como_era_como_e_agora.png`

O relatório apresenta o resumo dos indicadores, análises por faixa etária e segmento de risco, evolução temporal e comparação SCD Tipo 2 («como era» vs. «como é agora»).

Os resultados são atualizados sempre que o script de KPIs é executado, refletindo os dados atualmente carregados no Data Warehouse. Por esse motivo, os valores apresentados dependem dos dados de origem e do cenário CDC aplicado.

## Limitações e pressupostos

- Os dados utilizados são sintéticos e destinam-se à demonstração da solução.
- Os resultados dos KPIs dependem dos dados atualmente carregados e podem mudar após a geração de novos dados ou a aplicação de snapshots.
- O cenário CDC descrito é uma simulação baseada em snapshots, não uma captura contínua de alterações em tempo real.
- As credenciais presentes nos ficheiros de configuração de exemplo destinam-se apenas ao ambiente de desenvolvimento e devem ser alteradas num ambiente real.

## Documentação adicional

A documentação complementar, incluindo resultados analíticos, perfis de qualidade dos dados, gráficos, scripts SQL e componentes de implementação, encontra-se nas pastas `docs/`, `sql/`, `src/` e `generators/`.

## Distribuição do Trabalho

O desenvolvimento da Sigma Bank Analytics Platform foi dividido pelos cinco elementos do grupo, com responsabilidades específicas em cada componente da plataforma.

| Elemento | Responsabilidades |
|---|---|
| **Bruna Santos** | Geração dos dados sintéticos e criação dos cenários CDC através de snapshots. |
| **André Figueira** | Implementação da base de dados de origem, Staging, validações, pipeline ETL e dimensões `Dim_Time`, `Dim_Agency` e `Dim_Customer`, incluindo SCD Tipo 2. |
| **Liliana Vieira** | Modelação do star schema, implementação da tabela de factos, dimensões `Dim_Account` e `Dim_Transaction_Type`, e consultas SQL base. |
| **David Gonçalves** | Desenvolvimento dos KPIs, views SQL, visualizações e interpretação dos resultados. |
| **André Fonseca** | Implementação do Docker Compose, integração dos componentes do projeto e elaboração do README. |

As diferentes componentes foram desenvolvidas de forma complementar e integradas numa única plataforma analítica, desde a geração e ingestão dos dados até à modelação dimensional e análise dos indicadores de negócio.
