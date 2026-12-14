# Sigma Bank Analytics Platform

Plataforma de Data Engineering desenvolvida no âmbito da unidade
curricular **Data Architecture & Engineering**. O projeto implementa um
Data Warehouse dimensional para apoiar a análise de movimentos bancários
e responder a questões de negócio através de KPIs e visualizações.

## Objetivo

Construir uma solução reproduzível que integre:

- Dados operacionais sintéticos;
- Uma camada de staging;
- Um Data Warehouse dimensional baseado num star schema;
- Um pipeline ETL com operações de insert, update e delete;
- Histórico de alterações através de Slowly Changing Dimensions (SCD)
  Tipo 2;
- Consultas analíticas, KPIs e gráficos;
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
- **Staging:** cópia dos dados extraídos da origem, substituída em
  cada execução.
- **Gold:** modelo dimensional persistente, com dimensões, factos e
  histórico SCD Tipo 2.
- **ETL:** extrai os dados, valida-os e integra as alterações no Data
  Warehouse através de merge.

Os serviços PostgreSQL, ETL e Tools são definidos no
`docker-compose.yml`. O serviço `etl` executa o pipeline de integração
de dados, enquanto o serviço `tools` disponibiliza os geradores de
snapshots e as ferramentas de análise de KPIs e visualizações.

## Modelo dimensional e histórico

O Data Warehouse utiliza um **star schema** centrado no processo de
negócio de movimentos bancários.

A tabela de factos `gold.fact_bank_transaction` relaciona-se com as
dimensões:

- `gold.dim_time`
- `gold.dim_customer`
- `gold.dim_agency`
- `gold.dim_account`
- `gold.dim_transaction_type`

A dimensão `gold.dim_customer` implementa SCD Tipo 2 para preservar o
histórico de atributos do cliente. As colunas `valid_from`, `valid_to` e
`current_flag` identificam o período de validade e a versão corrente de
cada registo.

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
│       ├── customers.csv               # Dados dos clientes
│       ├── digital_events.csv          # Eventos dos canais digitais
│       ├── loan_payments.csv           # Pagamentos de empréstimos
│       ├── loans.csv                   # Dados dos empréstimos
│       └── transactions.csv            # Transações bancárias
│
├── docker/                            # Configurações Docker adicionais
│   ├── dev/                           # Ambiente de desenvolvimento
│   │   └── docker-compose.yml         # Serviços para desenvolvimento
│   └── etl/                           # Configuração do container ETL
│       └── Dockerfile                 # Imagem Docker do processo ETL
│
├── docker-compose.yml                 # Orquestração dos serviços PostgreSQL, ETL e Tools
│
├── docs/                              # Documentação e resultados do projeto
│   ├── analytics/                     # Documentação e resultados dos KPIs
│   │   ├── kpis.md                    # Definição e descrição dos KPIs
│   │   └── resultados_kpis.md         # Resultados da análise dos KPIs
│   ├── architecture/                  # Documentação da arquitetura
│   │   └── staging_etl.md             # Arquitetura e processo de staging e ETL
│   ├── data_profile/                  # Perfil e qualidade dos dados
│   │   └── staging_profile.md         # Perfil dos dados na camada staging
│   ├── dimensional_model/             # Documentação do modelo dimensional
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
│   │   ├── extract_load_staging.py    # Extrai dados da origem e carrega para staging
│   │   └── source_db.py               # Inicializa e gere a base de dados de origem
│   ├── transformations/               # Perfil e validação dos dados em staging
│   │   ├── profile_staging.py         # Analisa o perfil dos dados em staging
│   │   └── validate_staging.py        # Executa validações de qualidade dos dados
│   ├── config.py                      # Configuração e variáveis de ambiente
│   ├── db.py                          # Ligação e operações com as bases de dados
│   └── pipeline.py                    # Orquestra a execução do pipeline ETL
│
├── tests/                             # Testes do projeto
│   ├── test_cdc_scenario.py           # Testes dos cenários CDC e SCD Tipo 2
│   └── test_kpis.py                   # Testes relacionados com os KPIs
│
├── requirements.txt                   # Dependências Python do projeto
└── README.md                          # Documentação principal do projeto
```

## Pré-requisitos

- Docker
- Docker Compose (incluído no Docker Desktop)

Não é necessário instalar Python nem as dependências do projeto na máquina local. A execução do pipeline ETL, dos geradores de snapshots e do módulo de analytics é feita através dos containers Docker.

A configuração de desenvolvimento encontra-se no `.env.example`. Para criar a configuração local:

```bash
cp .env.example .env
```

Revê os valores de ligação à base de dados caso pretendas executar componentes fora do Docker.

## Instalação e execução

Todos os comandos seguintes devem ser executados a partir da raiz do repositório.

### 1. Iniciar as bases de dados

```bash
docker compose up -d source-db dw-db
```

Aguardar que os dois serviços estejam saudáveis. O estado pode ser consultado com:

```bash
docker compose ps
```

### 2. Inicializar a base de dados de origem

O comando seguinte cria/prepara as estruturas da origem e carrega os CSV existentes em `data/source/`:

```bash
docker compose --profile etl run --rm etl python -m src.ingestion.source_db init
```

**Atenção:** a operação `init` reinicializa os dados das tabelas de origem. Executá-la apenas quando se pretende carregar novamente o estado inicial.

### 3. Executar o pipeline ETL

```bash
docker compose --profile etl run --rm etl python -m src.pipeline --as-of 2026-12-13
```

O pipeline extrai os dados da origem para staging, executa validações e integra as alterações no Data Warehouse.

A data de referência deve ser ajustada quando necessário.

## Demonstração CDC e SCD Tipo 2

O projeto inclui um cenário reproduzível de alterações na origem através de snapshots de clientes.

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

### 3. Executar novamente o pipeline

```bash
docker compose --profile etl run --rm etl python -m src.pipeline --as-of 2026-12-13
```

O merge integra as alterações no Data Warehouse. As alterações aos atributos SCD Tipo 2 fecham a versão anterior e criam uma nova; as remoções são tratadas de acordo com a regra implementada, preservando o histórico dimensional.

Uma execução repetida sem novas alterações deve produzir zero escritas no Data Warehouse.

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

Os resultados são atualizados sempre que o script de KPIs é executado, refletindo os dados atualmente carregados no Data Warehouse.

## Limitações e pressupostos

- Os dados utilizados são sintéticos e destinam-se à demonstração da
  solução.
- Os resultados dos KPIs dependem dos dados atualmente carregados e
  podem mudar após a geração de novos dados ou a aplicação de
  snapshots.
- O cenário CDC descrito é uma simulação baseada em snapshots, não uma
  captura contínua de alterações em tempo real.
- As credenciais presentes nos ficheiros de configuração de exemplo
  destinam-se apenas ao ambiente de desenvolvimento e devem ser
  alteradas num ambiente real.

## Documentação adicional

A documentação complementar, incluindo resultados analíticos, gráficos,
scripts SQL e componentes de implementação, encontra-se nas pastas
`docs/`, `sql/`, `src/` e `generators/`.

## Distribuição do Trabalho

O desenvolvimento da Sigma Bank Analytics Platform foi dividido pelos cinco elementos do grupo, com responsabilidades específicas em cada componente da plataforma.

| Elemento            | Responsabilidades                                                                                                                                        |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Bruna Santos**    | Geração dos dados sintéticos e criação dos cenários CDC através de snapshots.                                                                            |
| **André Figueira**  | Implementação da base de dados de origem, Staging, validações, pipeline ETL e dimensões `Dim_Time`, `Dim_Agency` e `Dim_Customer`, incluindo SCD Tipo 2. |
| **Liliana Vieira**  | Modelação do star schema, implementação da tabela de factos, dimensões `Dim_Account` e `Dim_Transaction_Type`, e consultas SQL base.                     |
| **David Gonçalves** | Desenvolvimento dos KPIs, views SQL, visualizações e interpretação dos resultados.                                                                       |
| **André Fonseca**   | Implementação do Docker Compose, integração dos componentes do projeto e elaboração do README.                                                           |

As diferentes componentes foram desenvolvidas de forma complementar e integradas numa única plataforma analítica, desde a geração e ingestão dos dados até à modelação dimensional e análise dos indicadores de negócio.
